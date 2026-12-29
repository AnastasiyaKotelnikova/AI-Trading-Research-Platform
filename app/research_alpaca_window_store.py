"""Bind independently inspected raw bar windows to the existing fixture store."""
from copy import deepcopy
import json

from app import research_alpaca_history_store as store
from app.research_alpaca_window import inspect_window
from app.research_prospective_protocol import protocol_fingerprint as digest

PAGE_KEYS = ("method", "url", "params", "requested_at", "received_at", "http_status", "body_sha256")


def _bound(bundle, expected_source, expected_windows):
    report = bundle["report"]
    if digest(report) != expected_source or bundle["report_fingerprint"] != expected_source:
        raise ValueError("Wrong acquisition anchor")
    roster = report["plan"]["roster"]
    batches = {k:v for k,v in report["reports"].items() if v["kind"] == "bars"}
    if not batches or type(expected_windows) is not dict or set(expected_windows) != set(batches):
        raise ValueError("Incomplete batch anchors")
    symbols = set()
    count = 0
    for name, batch in sorted(batches.items()):
        pages = batch["page_manifest"]
        manifest = dict(day=roster["signal_session"], decision_at=roster["decision_at"],
                        symbols=batch["symbols"], pages=[{k:p[k] for k in PAGE_KEYS} for p in pages])
        names = [p["artifact_name"] for p in pages]
        if any(k not in bundle["artifacts"] for k in names):
            raise ValueError("Missing original page")
        checked = inspect_window(manifest, [bundle["artifacts"][k] for k in names],
                                 expected_manifest=digest(manifest), fixture_mode=True)
        r = checked["report"]
        if not r["raw_batch_complete"] or not r["raw_rows"]:
            raise ValueError("Incomplete window")
        if checked["report_fingerprint"] != expected_windows[name]:
            raise ValueError("Wrong independent window anchor")
        rows = {s:h["rows"] for s,h in batch["by_symbol"].items()}
        if (symbols.intersection(rows) or digest(rows) != digest(r["raw_rows"])
                or any(h["status"] != "RAW_HISTORY_VALIDATED" for h in batch["by_symbol"].values())):
            raise ValueError("Window and acquisition disagree")
        symbols.update(rows)
        count += sum(map(len, rows.values()))
    if symbols != set(report["plan"]["planned_asset_ids"]):
        raise ValueError("Incomplete planned symbol coverage")
    return dict(day=roster["signal_session"], source=expected_source,
                windows=dict(expected_windows), raw_count=count)


def append(path, bundle, *, expected_source, expected_windows, expected_head, fixture_mode=False):
    """Validate the same bytes as the detached review before any store mutation."""
    store.db._require_fixture(fixture_mode)
    candidate = deepcopy(bundle)
    binding = _bound(candidate, expected_source, expected_windows)
    receipt = digest(binding)
    summary = store.append(path, candidate, expected_source=expected_source,
                           expected_head=expected_head, fixture_mode=True)
    return dict(summary, binding=binding, binding_fingerprint=receipt)


def replay(path, *, expected_head, expected_bindings, fixture_mode=False):
    """Inspect every persisted window and cross-check the index in one read transaction."""
    p = store._path(path, fixture_mode)
    with store.db._connection(p) as con:
        sources, index = store._load(con, expected_head)
        if type(expected_bindings) is not dict or not sources or set(sources) != set(expected_bindings):
            raise ValueError("Expected one external binding per day")
        receipts = {}
        for day, source in sources.items():
            record = expected_bindings[day]
            binding = record["binding"]
            if (digest(binding) != record["binding_fingerprint"] or binding["day"] != day
                    or source != binding["source"]):
                raise ValueError("Wrong external binding")
            report = json.loads(con.execute("SELECT report FROM windows WHERE day=?", (day,)).fetchone()[0])
            originals = dict(con.execute("SELECT name,body FROM originals WHERE day=?", (day,)))
            bundle = dict(report=report, artifacts=originals, report_fingerprint=source)
            rebuilt = _bound(bundle, source, binding["windows"])
            if digest(rebuilt) != record["binding_fingerprint"]:
                raise ValueError("Replayed binding mismatch")
            receipts[day] = digest(rebuilt)
        return dict(store._summary(sources,index,expected_head,0), verified_bindings=receipts)
