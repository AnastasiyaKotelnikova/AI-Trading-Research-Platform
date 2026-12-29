"""Offline historical listing and SEC classification cross-check."""
from datetime import timezone
from hashlib import sha256
from app import research_acquisition_coverage as coverage
from app import research_universe as universe

digest = coverage.v2.digest


def require(ok, message):
    if not ok:
        raise ValueError(message)


def review(bundle, *, inventory, expected_source, expected_inventory, manifest,
           expected_manifest, documents, fixture_mode=False, **restrictions):
    if fixture_mode is not True:
        raise PermissionError("Synthetic historical review only")
    require(type(manifest) is dict and set(manifest) == {"inventory", "taxonomy", "rows"}
            and manifest["inventory"] == expected_inventory
            and manifest["taxonomy"] == universe.FF12_TAXONOMY
            and type(manifest["rows"]) is list and digest(manifest) == expected_manifest,
            "Manifest binding mismatch")
    parent = coverage.review(bundle, inventory=inventory, expected_source=expected_source,
                             expected_inventory=expected_inventory, fixture_mode=True,
                             **restrictions)
    report = parent["report"]
    roster = bundle["report"]["plan"]["roster"]
    decision = coverage._time(roster["decision_at"])
    listings = {r["symbol"]: r for r in roster["directory_rows"]
                if not r["explicit_source_exclusion"]}
    key = lambda row: (row["symbol"], row["session"])
    entries = coverage._index(inventory["rows"], key)
    rows = manifest["rows"]
    fields = {"session", "symbol", "asset", "exchange", "cik", "received_at", "sha256"}
    require(all(type(r) is dict and set(r) == fields and
                all(type(v) is str and v for v in r.values()) for r in rows),
            "Invalid dated record")
    dated = coverage._index(rows, key)
    require(entries and dated.keys() == entries.keys(), "Dated record inventory mismatch")
    require(type(documents) is dict and set(documents) == {r["sha256"] for r in rows}
            and all(type(b) is bytes and sha256(b).hexdigest() == h
                    for h, b in documents.items()), "SEC document inventory mismatch")
    changes = []
    for (symbol, day), row in sorted(dated.items()):
        entry = entries[symbol, day]
        listing = listings[symbol]
        received = coverage._time(row["received_at"])
        require(received.astimezone(timezone.utc).date().isoformat() == day
                and received <= min(decision, coverage._time(entry["available_at"])),
                "Document not available for session")
        identity = (row["asset"], row["exchange"], row["cik"])
        require(identity == (entry["asset"], entry["exchange"], entry["cik"])
                == (listing["matched_asset_id"], listing["exchange"], listing["matched_issuer_cik"]),
                "Listing identity mismatch")
        result = universe.normalize_sec_ff12_submission(
            source_bytes=documents[row["sha256"]], expected_source_fingerprint=row["sha256"],
            expected_cik=row["cik"], security_id=row["asset"],
            expected_ticker=symbol, expected_exchange=row["exchange"])
        current = listing["classification"] or {}
        require(result["sector"] == entry["sector"] and result["cik"] == row["cik"],
                "Historical classification mismatch")
        if result["sic"] != current.get("sic") or result["sector"] != current.get("sector"):
            changes.append(dict(symbol=symbol, session=day, sic=result["sic"],
                                snapshot_sic=current.get("sic")))
    status = ("DATED_DECLARATIONS_MATCH_ONLY" if not changes and
              report["fixture_status"] == "DECLARATIONS_MATCH_ONLY" else "REVIEW_REQUIRED")
    return coverage.v2._report(status, expected_source, checked_rows=len(rows),
                               coverage_anchor=parent["report_fingerprint"],
                               manifest_anchor=expected_manifest, differences=changes,
                               pending_dates=report["pending_dates"], issues=report["issues"],
                               historical_identity_verified=False,
                               provider_authenticity_verified=False, eligible_symbols=[], ranking=None)
