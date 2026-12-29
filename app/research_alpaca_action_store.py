"""Append-only synthetic action scenarios linked to a verified raw window."""
from copy import deepcopy
import json

from app import research_alpaca_adjustments as adjustments
from app.research_alpaca_window_store import store, digest, _bound

ACTION = "0000_actions"
TABLE = """CREATE TABLE IF NOT EXISTS action_scenarios(
    day TEXT PRIMARY KEY NOT NULL REFERENCES windows(day),
    evidence TEXT NOT NULL, body BLOB NOT NULL, anchor TEXT NOT NULL)"""


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _base(con, head, receipt):
    sources, _ = store._load(con, head)
    binding = receipt["binding"]
    day = binding["day"]
    _require(day in sources and digest(binding) == receipt["binding_fingerprint"]
             and binding["source"] == sources[day], "Base receipt mismatch")
    report = json.loads(con.execute("SELECT report FROM windows WHERE day=?", (day,)).fetchone()[0])
    blobs = dict(con.execute("SELECT name,body FROM originals WHERE day=?", (day,)))
    base = dict(report=report, artifacts=blobs, report_fingerprint=sources[day])
    _require(_bound(base, sources[day], binding["windows"]) == binding, "Base window mismatch")
    return base


def _page(report):
    part = report["reports"][ACTION]
    _require(part["kind"] == "actions" and len(part["page_manifest"]) == 1,
             "One synthetic action page required")
    return part["page_manifest"][0]["artifact_name"]


def _rebuild(base, receipt, payload, body):
    report = payload["report"]
    name = _page(base["report"])
    _require(_page(report) == name and type(body) is bytes, "Action page mismatch")
    _require(report["reports"][ACTION]["events"], "No synthetic event")
    # Only the action response may differ. The stored raw batch is never updated.
    same = deepcopy(report)
    same["reports"][ACTION] = base["report"]["reports"][ACTION]
    same["artifact_sha256"][name] = base["report"]["artifact_sha256"][name]
    _require(digest(same) == base["report_fingerprint"], "Different base acquisition")
    raw = dict(base["artifacts"])
    raw[name] = body
    candidate = dict(report=report, artifacts=raw, report_fingerprint=payload["source"])
    result = adjustments.review(candidate, expected_source=payload["source"],
        expected_windows=receipt["binding"]["windows"], ledger=payload["ledger"],
        expected_ledger=payload["ledger_anchor"], fixture_mode=True)
    anchor = digest(["SYNTHETIC_ACTION_SCENARIO_V1", receipt["binding_fingerprint"],
                     digest(payload), result["report_fingerprint"]])
    return dict(scenario_anchor=anchor, base_source=base["report_fingerprint"],
                action_source=payload["source"], review=result, quarantine="V1_QUARANTINED",
                operational_authorization=False, observation_clock_started=False)


def _read(con, base, receipt, expected_scenario):
    row = con.execute("SELECT evidence,body,anchor FROM action_scenarios WHERE day=?",
                      (receipt["binding"]["day"],)).fetchone()
    _require(row and type(expected_scenario) is str and row[2] == expected_scenario,
             "Missing or mismatched scenario anchor")
    payload = json.loads(row[0])
    _require(store.db._encode(payload) == row[0], "Scenario encoding changed")
    result = _rebuild(base, receipt, payload, row[1])
    _require(result["scenario_anchor"] == expected_scenario, "Scenario replay mismatch")
    return result


def append(path, *, expected_head, receipt, bundle, expected_source, expected_windows,
           ledger, expected_ledger, fixture_mode=False):
    p = store._path(path, fixture_mode)
    receipt, bundle, ledger = deepcopy((receipt, bundle, ledger))
    _require(expected_windows == receipt["binding"]["windows"]
             and bundle["report_fingerprint"] == expected_source, "Source binding mismatch")
    payload = dict(report=bundle["report"], source=expected_source,
                   ledger=ledger, ledger_anchor=expected_ledger)
    day = receipt["binding"]["day"]
    with store.db._connection(p, writable=True) as con:
        base = _base(con, expected_head, receipt)
        name = _page(base["report"])
        raw = bundle["artifacts"]
        _require(set(raw) == set(base["artifacts"]) and all(
            type(v) is bytes and (k == name or v == base["artifacts"][k])
            for k,v in raw.items()), "Unrelated original bytes changed")
        result = _rebuild(base, receipt, payload, raw[name])
        anchor = result["scenario_anchor"]
        con.execute(TABLE)
        exists = con.execute("SELECT 1 FROM action_scenarios WHERE day=?", (day,)).fetchone()
        if not exists:
            con.execute("INSERT INTO action_scenarios VALUES(?,?,?,?)",
                        (day, store.db._encode(payload), raw[name], anchor))
        checked = _read(con, base, receipt, anchor)
        return dict(checked, inserted=not bool(exists))


def replay(path, *, expected_head, receipt, expected_scenario, fixture_mode=False):
    p = store._path(path, fixture_mode)
    with store.db._connection(p) as con:
        base = _base(con, expected_head, receipt)
        _require(con.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                             "AND name='action_scenarios'").fetchone(), "Missing scenario table")
        return _read(con, base, receipt, expected_scenario)
