"""Offline SQLite rehearsal for original-byte Alpaca-format historical windows."""
import json
from pathlib import Path
import tempfile

from app import research_acquisition_coverage as coverage
from app import research_provider_fixture_v2 as provider
from app import research_prospective_capture as db
from app.research_prospective_protocol import protocol_fingerprint as digest

EMPTY = digest({"scope": "O7_ALPACA_RAW_HISTORY_FIXTURE_V1", "windows": []})
FIELDS = ("raw_open", "raw_high", "raw_low", "raw_close", "volume")


def _path(path, mode):
    db._require_fixture(mode)
    p = db._path(path)
    if (not p.is_relative_to(Path(tempfile.gettempdir()).resolve())
            or not p.name.endswith(".alpaca.synthetic.sqlite3")
            or Path(path).is_symlink() or (p.exists() and p.stat().st_nlink != 1)):
        raise ValueError("Dedicated temporary Alpaca fixture required")
    return p


def create(path, *, fixture_mode=False):
    p = _path(path, fixture_mode)
    with p.open("xb"):
        pass
    try:
        with db._connection(p, writable=True) as con:
            con.execute("CREATE TABLE windows(day TEXT PRIMARY KEY, report TEXT NOT NULL, "
                        "source TEXT UNIQUE NOT NULL, head TEXT NOT NULL)")
            con.execute("CREATE TABLE originals(day TEXT REFERENCES windows(day), "
                        "name TEXT, body BLOB NOT NULL, PRIMARY KEY(day,name))")
            con.execute("CREATE TABLE bars(asset TEXT, session TEXT, symbol TEXT NOT NULL, "
                        "data TEXT NOT NULL, first_day TEXT REFERENCES windows(day), "
                        "PRIMARY KEY(asset,session))")
    except BaseException:
        p.unlink()
        raise
    return EMPTY


def _verify_bundle(bundle, source):
    report = bundle["report"]
    day = report["plan"]["roster"]["signal_session"]
    # Never accept arbitrary provider data behind a caller-supplied fixture flag.
    if day not in provider.DAYS or not any(
            bundle == provider.fixture(day, case, fixture_mode=True)["bundle"]
            for case in ("clean", "flat")):
        raise ValueError("Only canonical fictional provider windows are accepted")
    # No independent daily declarations are fabricated from price pages.
    inventory = {"source": source, "rows": []}
    checked = coverage.review(bundle, expected_source=source, inventory=inventory,
                              expected_inventory=digest(inventory), fixture_mode=True)
    r = checked["report"]
    if (r["issues"] or r["eligible_symbols"] or r["operational_decision"] != "BLOCKED"
            or r["fixture_status"] != "REVIEW_REQUIRED" or r["day"] != day):
        raise ValueError("Invalid coverage or quarantine state")
    ids = {x["symbol"]: x["matched_asset_id"] for x in report["plan"]["roster"]["directory_rows"]}
    bars = {}
    for item in report["reports"].values():
        if item["kind"] != "bars":
            continue
        for symbol, history in item["by_symbol"].items():
            for row in history["rows"]:
                key = (ids[symbol], row["session"])
                if key in bars:
                    raise ValueError("Duplicate historical row")
                bars[key] = (symbol, db._encode([row[k] for k in FIELDS]))
    if len(bars) != r["expected_rows"]:
        raise ValueError("Incomplete window")
    return day, bars, checked["report_fingerprint"]


def _merge(index, rows, day):
    for key, value in rows.items():
        if key in index and index[key][:2] != value:
            raise ValueError("Conflicting historical observation")
        index.setdefault(key, (*value, day))


def _load(con, expected):
    con.execute("PRAGMA trusted_schema=OFF")
    if con.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Unbound evidence")
    head, sources, index = EMPTY, {}, {}
    for day, data, source, stored in con.execute("SELECT day,report,source,head FROM windows ORDER BY day"):
        raw = dict(con.execute("SELECT name,body FROM originals WHERE day=?", (day,)))
        report = json.loads(data)
        if db._encode(report) != data:
            raise ValueError("Noncanonical report")
        bundle = dict(report=report, artifacts=raw, report_fingerprint=source)
        actual, rows, audit = _verify_bundle(bundle, source)
        head = digest([head, day, source, audit])
        if actual != day or stored != head:
            raise ValueError("Window chain mismatch")
        _merge(index, rows, day)
        sources[day] = source
    if type(expected) is not str or head != expected:
        raise ValueError("Unexpected external head")
    actual = {(a,d):(s,v,t) for a,d,s,v,t in con.execute(
        "SELECT asset,session,symbol,data,first_day FROM bars")}
    if actual != index:
        raise ValueError("Historical index mismatch")
    return sources, index


def _summary(sources, index, head, added):
    return dict(head=head, sources=sources, unique_bars=len(index), added=added,
                sessions=len({d for _,d in index}), quarantine="V1_QUARANTINED",
                operational_authorization=False, collection_authorized=False,
                observation_clock_started=False, economic_session_valid=False,
                eligible_symbols=[], research_only=True, fixture_mode=True)


def verify(path, *, expected_head, fixture_mode=False):
    with db._connection(_path(path, fixture_mode)) as con:
        sources, index = _load(con, expected_head)
        return _summary(sources, index, expected_head, 0)


def append(path, bundle, *, expected_source, expected_head, fixture_mode=False):
    p = _path(path, fixture_mode)
    day, rows, audit = _verify_bundle(bundle, expected_source)
    with db._connection(p, writable=True) as con:
        sources, index = _load(con, expected_head)
        if sources.get(day) == expected_source:
            return _summary(sources, index, expected_head, 0)
        if sources and day <= max(sources):
            raise ValueError("Replacement or out-of-order window")
        head = digest([expected_head, day, expected_source, audit])
        con.execute("INSERT INTO windows VALUES(?,?,?,?)",
                    (day, db._encode(bundle["report"]), expected_source, head))
        con.executemany("INSERT INTO originals VALUES(?,?,?)",
                        [(day, name, blob) for name, blob in bundle["artifacts"].items()])
        new = rows.keys() - index.keys()
        _merge(index, rows, day)
        con.executemany("INSERT INTO bars VALUES(?,?,?,?,?)",
                        [(*k, *index[k]) for k in sorted(new)])
        saved, replay = _load(con, head)
        return _summary(saved, replay, head, len(new))
