"""O7 synthetic roster continuity. Observations do not certify event dates."""
from app import research_evidence_integration as legacy
from app import research_prospective_capture as store
from app import research_source_binding as source
from app.research_prospective_protocol import protocol_fingerprint


def _timeline(requests):
    last, owners, previous_owner = {}, {}, {}
    history, events = [], []
    previous_day = None
    for request in requests:
        day = request["signal_session"]
        if previous_day is not None and day <= previous_day:
            raise ValueError("Nonincreasing roster dates")
        previous_day = day
        stamp = day.isoformat()
        rows = sorted(request["securities"], key=lambda s: s.security_id)
        if (len({s.security_id for s in rows}) != len(rows)
                or len({s.ticker for s in rows}) != len(rows)):
            raise ValueError("Ambiguous roster")
        # A missing session or absent security never releases a ticker.
        for ticker, sid in list(owners.items()):
            end = last[sid].delisting_date
            if end is not None and end <= day:
                del owners[ticker]

        for s in rows:
            sid, end = s.security_id, s.delisting_date
            if (s.identity_verified is not True or s.membership_date != day
                    or s.listing_date > day or (end is not None and end <= s.listing_date)):
                raise ValueError("Invalid dated identity")
            for bar in request["observations_by_security"].get(sid, ()):
                if (bar.security_id != sid or bar.session < s.listing_date
                        or (end is not None and bar.session >= end)):
                    raise ValueError("Bar outside identity interval")
            if sid in last:
                old = last[sid]
                if (old.listing_date, old.security_type, old.test_issue) != (
                        s.listing_date, s.security_type, s.test_issue):
                    raise ValueError("Inconsistent stable identity")
                if old.delisting_date is not None and old.delisting_date != end:
                    raise ValueError("Changed delisting date")
                if old.delisting_date is None and end is not None and end <= old.membership_date:
                    raise ValueError("Retroactive delisting conflict")
                if old.ticker != s.ticker:
                    if end is not None and end <= day:
                        raise ValueError("Ambiguous rename at or after delisting")
                    events.append(dict(kind="TICKER_CHANGE_OBSERVED", session=stamp,
                                       security_id=sid, old=old.ticker, new=s.ticker))
                if old.ticker != s.ticker or (end is not None and end <= day):
                    if owners.get(old.ticker) == sid:
                        del owners[old.ticker]
            if end is not None and (sid not in last or last[sid].delisting_date is None):
                events.append(dict(kind="DELISTING_DECLARED", session=stamp,
                                   security_id=sid, effective=end.isoformat()))
            last[sid] = s

        # Resolve all releases before assignments so input order has no effect.
        for s in rows:
            sid, ticker, end = s.security_id, s.ticker, s.delisting_date
            active = end is None or day < end
            if active:
                if ticker in owners and owners[ticker] != sid:
                    raise ValueError("Ticker assigned without documented release")
                if ticker in previous_owner and previous_owner[ticker] != sid:
                    events.append(dict(kind="TICKER_REUSE_OBSERVED", session=stamp,
                                       ticker=ticker, old=previous_owner[ticker], new=sid))
                owners[ticker] = previous_owner[ticker] = sid
            history.append(dict(session=stamp, security_id=sid, ticker=ticker,
                                exchange=s.exchange, listing_date=s.listing_date.isoformat(),
                                delisting_date=end.isoformat() if end else None,
                                active_listing=active, source_fingerprint=s.source_fingerprint))
    return {"observations": history, "events": events}


def _read(path, anchors):
    verified = source.replay_source_evidence(path=path, **anchors, fixture_mode=True)
    requests = []
    with store._connection(store._path(path)) as db:
        current = store._load(db, **anchors)
        if current["head_fingerprint"] != anchors["expected_head_fingerprint"]:
            raise ValueError("Identity replay head changed")
        for seq, row in enumerate(current["session_records"], 1):
            if row["status"] == "MISSING":
                continue
            data = db.execute("SELECT content FROM artifacts WHERE sequence=? AND name=?",
                              (seq, legacy.REQUEST_ARTIFACT)).fetchone()
            if data is None:
                raise ValueError("Missing roster request")
            requests.append(legacy._decode_request(data[0]))
    return verified, requests


def replay_identity_evidence(*, path, expected_snapshot_fingerprint,
                             expected_head_fingerprint, fixture_mode=False):
    legacy._require_fixture(fixture_mode)
    anchors = dict(expected_snapshot_fingerprint=expected_snapshot_fingerprint,
                   expected_head_fingerprint=expected_head_fingerprint)
    verified, requests = _read(path, anchors)
    if not requests:
        raise ValueError("No observed roster")
    manifest = dict(schema="O7_SYNTHETIC_IDENTITY_V1", **anchors,
                    source_manifest_fingerprint=verified["source_manifest_fingerprint"],
                    missing_sessions=verified["replay_manifest"]["missing_sessions"],
                    **_timeline(requests))
    return {**verified, "identity_manifest": manifest,
            "identity_fingerprint": protocol_fingerprint(manifest),
            "provider_identity_verified": False, "roster_completeness_verified": False}


def capture_identity_session(*, path, request, source_artifacts, corporate_action_status,
                             expected_snapshot_fingerprint, expected_head_fingerprint,
                             fixture_mode=False):
    legacy._require_fixture(fixture_mode)
    anchors = dict(expected_snapshot_fingerprint=expected_snapshot_fingerprint,
                   expected_head_fingerprint=expected_head_fingerprint)
    prior = [] if expected_head_fingerprint is None else _read(path, anchors)[1]
    encoded = legacy._encode_request(request)
    normalized = legacy._decode_request(encoded)
    if legacy._encode_request(normalized) != encoded:
        raise ValueError("Noncanonical identity request")
    _timeline([*prior, normalized])
    # The accepted source path rechecks both anchors before the atomic append.
    return source.capture_source_session(path=path, request=normalized, **anchors,
                                         source_artifacts=source_artifacts,
                                         corporate_action_status=corporate_action_status,
                                         fixture_mode=True)
