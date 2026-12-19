from dataclasses import replace
from datetime import date, datetime, timedelta, timezone

import pytest

from app.research_universe import (
    SecurityEvidence,
    SessionEvidence,
    evaluate_security,
    build_research_universe,
)


UTC = timezone.utc
HASH = "a" * 64

# Synthetic session sequence.
# Actual exchange calendar integration remains external.
SESSIONS = tuple(
    date(2026, 1, 1) + timedelta(days=i)
    for i in range(50)
)

AS_OF = SESSIONS[-1]

DECISION_AT = datetime(
    AS_OF.year, AS_OF.month, AS_OF.day,
    23, 0, tzinfo=UTC,
)

EXCHANGES = {"NYSE", "NASDAQ"}


def security(**changes):
    baseline = SecurityEvidence(
        security_id="SYNTHETIC-001",
        ticker="TESTA",
        security_type="COMMON_STOCK",
        exchange="NYSE",
        sector="Technology",
        listing_date=SESSIONS[0],
        delisting_date=None,
        membership_date=AS_OF,
        available_at=DECISION_AT,
        source_fingerprint=HASH,
        membership_verified=True,
        identity_verified=True,
        sector_verified=True,
        corporate_actions_verified=True,
    )
    return replace(baseline, **changes)


def observations(**changes):
    return [
        replace(
            SessionEvidence(
                security_id="SYNTHETIC-001",
                session=session,
                available_at=datetime(
                    session.year,
                    session.month,
                    session.day,
                    22, 0, tzinfo=UTC,
                ),
                raw_close=10.0,
                adjusted_close=10.0,
                volume=100_000,
                source_fingerprint=HASH,
            ),
            **changes,
        )
        for session in SESSIONS
    ]


def evaluate(sec=None, rows=None, sessions=SESSIONS):
    return evaluate_security(
        security() if sec is None else sec,
        observations() if rows is None else rows,
        sessions,
        AS_OF,
        DECISION_AT,
        allowed_exchanges=EXCHANGES,
    )


def test_eligible_security():
    result = evaluate()
    assert result.eligible
    assert result.reasons == ()
    assert result.average_dollar_volume == 1_000_000


def test_exact_price_and_liquidity_boundaries():
    result = evaluate(
        rows=observations(
            raw_close=5.0,
            volume=200_000,
        )
    )
    assert result.eligible


def test_price_below_minimum():
    result = evaluate(
        rows=observations(raw_close=4.99)
    )
    assert not result.eligible
    assert "PRICE_BELOW_MINIMUM" in result.reasons


def test_liquidity_below_minimum():
    result = evaluate(
        rows=observations(volume=99_999)
    )
    assert not result.eligible
    assert "LIQUIDITY_BELOW_MINIMUM" in result.reasons


def test_raw_price_used_for_dollar_volume():
    result = evaluate(
        rows=observations(adjusted_close=100.0)
    )
    assert result.average_dollar_volume == 1_000_000


@pytest.mark.parametrize(
    "changes,reason",
    [
        (
            {"security_type": "ETF"},
            "UNSUPPORTED_SECURITY_TYPE",
        ),
        (
            {"security_type": "WARRANT"},
            "UNSUPPORTED_SECURITY_TYPE",
        ),
        (
            {"exchange": "OTC"},
            "EXCHANGE_NOT_ALLOWED",
        ),
        (
            {"test_issue": True},
            "TEST_ISSUE",
        ),
        (
            {"listing_date": AS_OF + timedelta(days=1)},
            "NOT_YET_LISTED",
        ),
        (
            {"delisting_date": AS_OF},
            "DELISTED",
        ),
        (
            {"membership_date": AS_OF - timedelta(days=1)},
            "NONCONTEMPORANEOUS_MEMBERSHIP",
        ),
        (
            {"membership_verified": False},
            "UNVERIFIED_MEMBERSHIP",
        ),
        (
            {"identity_verified": False},
            "UNVERIFIED_IDENTITY",
        ),
        (
            {"sector_verified": False},
            "UNVERIFIED_SECTOR",
        ),
        (
            {"corporate_actions_verified": False},
            "UNVERIFIED_CORPORATE_ACTIONS",
        ),
        (
            {"available_at": DECISION_AT + timedelta(seconds=1)},
            "SECURITY_EVIDENCE_NOT_AVAILABLE",
        ),
        (
            {"source_fingerprint": ""},
            "INVALID_SECURITY_PROVENANCE",
        ),
    ],
)
def test_security_exclusions(changes, reason):
    result = evaluate(sec=security(**changes))
    assert not result.eligible
    assert reason in result.reasons


def test_future_delisting_does_not_exclude():
    result = evaluate(
        sec=security(
            delisting_date=AS_OF + timedelta(days=1)
        )
    )
    assert result.eligible


def test_missing_session():
    rows = observations()
    del rows[10]
    result = evaluate(rows=rows)
    assert not result.eligible
    assert "MISSING_REQUIRED_SESSIONS" in result.reasons


def test_insufficient_warmup():
    result = evaluate(
        rows=observations()[1:],
        sessions=SESSIONS[1:],
    )
    assert not result.eligible
    assert "INSUFFICIENT_WARMUP" in result.reasons


def test_future_observation():
    rows = observations()
    rows.append(
        replace(
            rows[-1],
            session=AS_OF + timedelta(days=1),
        )
    )
    result = evaluate(rows=rows)
    assert not result.eligible
    assert "FUTURE_OBSERVATION" in result.reasons


def test_late_observation():
    rows = observations()
    rows[-1] = replace(
        rows[-1],
        available_at=DECISION_AT + timedelta(seconds=1),
    )
    result = evaluate(rows=rows)
    assert not result.eligible
    assert "OBSERVATION_NOT_AVAILABLE" in result.reasons


def test_duplicate_session():
    rows = observations()
    result = evaluate(rows=rows + [rows[-1]])
    assert not result.eligible
    assert "DUPLICATE_SESSION" in result.reasons


def test_identity_mismatch():
    result = evaluate(
        rows=observations(security_id="OTHER")
    )
    assert not result.eligible
    assert "SECURITY_IDENTITY_MISMATCH" in result.reasons


@pytest.mark.parametrize(
    "changes",
    [
        {"raw_close": float("nan")},
        {"adjusted_close": 0},
        {"volume": -1},
        {"volume": float("inf")},
    ],
)
def test_invalid_numeric_evidence(changes):
    result = evaluate(rows=observations(**changes))
    assert not result.eligible
    assert "INVALID_OBSERVATION" in result.reasons


def test_invalid_observation_provenance():
    result = evaluate(
        rows=observations(source_fingerprint="")
    )
    assert not result.eligible
    assert "INVALID_OBSERVATION_PROVENANCE" in result.reasons


def test_no_permanent_ticker_suffix_blacklist():
    assert evaluate(
        sec=security(ticker="SYNTHW")
    ).eligible


def test_explicit_exchange_policy_required():
    with pytest.raises(ValueError):
        evaluate_security(
            security(),
            observations(),
            SESSIONS,
            AS_OF,
            DECISION_AT,
            allowed_exchanges=set(),
        )


def test_deterministic_universe():
    first = security()

    second = security(
        security_id="SYNTHETIC-002",
        ticker="TESTB",
    )

    mapping = {
        first.security_id: observations(),
        second.security_id: observations(
            security_id=second.security_id
        ),
    }

    def build(items):
        return build_research_universe(
            items,
            mapping,
            SESSIONS,
            AS_OF,
            DECISION_AT,
            allowed_exchanges=EXCHANGES,
        )

    assert build([first, second]) == build([second, first])
    assert all(item.eligible for item in build([first, second]))


def test_duplicate_canonical_identity():
    with pytest.raises(ValueError):
        build_research_universe(
            [security(), security(ticker="TESTB")],
            {},
            SESSIONS,
            AS_OF,
            DECISION_AT,
            allowed_exchanges=EXCHANGES,
        )


def test_ambiguous_ticker_mapping():
    with pytest.raises(ValueError):
        build_research_universe(
            [
                security(),
                security(security_id="SYNTHETIC-002"),
            ],
            {},
            SESSIONS,
            AS_OF,
            DECISION_AT,
            allowed_exchanges=EXCHANGES,
        )


def test_missing_observations_fail_closed():
    result = evaluate(rows=[])
    assert not result.eligible
    assert "MISSING_REQUIRED_SESSIONS" in result.reasons


def test_naive_decision_time_rejected():
    with pytest.raises(ValueError):
        evaluate_security(
            security(),
            observations(),
            SESSIONS,
            AS_OF,
            DECISION_AT.replace(tzinfo=None),
            allowed_exchanges=EXCHANGES,
        )


# These tests exercise the new dated-source contract, not the accepted
# eligibility thresholds above. Reuse the existing prospective scenario.
from tests.test_research_execution_integration import scenario


def _roster_sources(request, close):
    from app import research_evidence_integration as legacy
    from app import research_source_binding as source

    day = request["signal_session"].isoformat()
    securities = sorted(request["securities"], key=lambda s: s.security_id)
    common = dict(
        signal_session=day, observed_at=close.isoformat(),
        received_at=request["decision_at"].isoformat(),
        complete=True, row_count=len(securities),
    )
    roster = dict(
        **common, schema=source.ROSTER_SCHEMA, publisher="Fixture roster desk",
        covered_exchanges=sorted(request["allowed_exchanges"]),
        members=[dict(
            security_id=s.security_id, ticker=s.ticker,
            security_type=s.security_type, exchange=s.exchange,
            listing_date=s.listing_date.isoformat(),
            delisting_date=s.delisting_date.isoformat() if s.delisting_date else None,
            membership_date=day, test_issue=s.test_issue,
        ) for s in securities],
    )
    sectors = dict(
        **common, schema=source.SECTOR_SCHEMA, publisher="Fixture sector desk",
        taxonomy="FIXTURE_SECTOR_V1",
        classifications=[dict(
            security_id=s.security_id, ticker=s.ticker, sector=s.sector,
            sector_as_of=day,
        ) for s in securities],
    )
    return roster, sectors


class TestUniverseSectorProvenance:
    @pytest.fixture
    def dated(self):
        request = dict(
            signal_session=AS_OF, decision_at=DECISION_AT,
            allowed_exchanges=EXCHANGES,
            securities=[security(), security(
                security_id="SYNTHETIC-002", ticker="TESTB", security_type="ETF",
                sector="Financials",
            )],
        )
        close = DECISION_AT - timedelta(hours=1)
        roster, sectors = _roster_sources(request, close)
        return request, close, roster, sectors

    def verify(self, dated, *, fixture_mode=True):
        from app import research_source_binding as api
        from app import research_evidence_integration as legacy

        request, close, roster, sectors = dated
        return api.verify_universe_sector_sources(
            request=request, session_close=close,
            membership_evidence=legacy._encode(roster),
            sector_evidence=legacy._encode(sectors),
            fixture_mode=fixture_mode,
        )

    def test_exact_inventory_including_exclusions(self, dated):
        result = self.verify(dated)
        assert result["security_count"] == 2
        assert result["synthetic_roster_bound"] is True
        assert result["synthetic_classification_bound"] is True
        assert result["operational_roster_completeness_verified"] is False
        assert result["operational_classification_verified"] is False
        assert result["provider_authenticity_verified"] is False

    def test_missing_roster_member(self, dated):
        dated[2]["members"].pop()
        dated[2]["row_count"] = 1
        with pytest.raises(ValueError, match="Roster membership inventory"):
            self.verify(dated)

    def test_missing_sector_classification(self, dated):
        dated[3]["classifications"].pop()
        dated[3]["row_count"] = 1
        with pytest.raises(ValueError, match="Sector classification inventory"):
            self.verify(dated)

    def test_duplicate_roster_member(self, dated):
        dated[2]["members"].append(dated[2]["members"][0])
        dated[2]["row_count"] = 3
        with pytest.raises(ValueError, match="Roster membership inventory"):
            self.verify(dated)

    def test_wrong_ticker(self, dated):
        dated[2]["members"][0]["ticker"] = "OTHER"
        with pytest.raises(ValueError, match="Roster membership inventory"):
            self.verify(dated)

    def test_wrong_sector(self, dated):
        dated[3]["classifications"][0]["sector"] = "Different"
        with pytest.raises(ValueError, match="Sector classification inventory"):
            self.verify(dated)

    def test_stale_sector_snapshot(self, dated):
        dated[3]["signal_session"] = (AS_OF - timedelta(days=1)).isoformat()
        with pytest.raises(ValueError, match="Noncontemporaneous"):
            self.verify(dated)

    def test_late_roster_receipt(self, dated):
        dated[2]["received_at"] = (DECISION_AT + timedelta(seconds=1)).isoformat()
        with pytest.raises(ValueError, match="snapshot chronology"):
            self.verify(dated)

    def test_premature_sector_snapshot(self, dated):
        dated[3]["observed_at"] = (dated[1] - timedelta(seconds=1)).isoformat()
        with pytest.raises(ValueError, match="snapshot chronology"):
            self.verify(dated)

    def test_availability_before_receipt(self, dated):
        dated[0]["securities"][0] = replace(
            dated[0]["securities"][0], available_at=DECISION_AT - timedelta(seconds=1),
        )
        with pytest.raises(ValueError, match="precedes its source receipt"):
            self.verify(dated)

    def test_incomplete_or_nonboolean_completeness(self, dated):
        dated[2]["complete"] = 1
        with pytest.raises(ValueError, match="Incomplete declared"):
            self.verify(dated)

    def test_exchange_coverage(self, dated):
        dated[2]["covered_exchanges"] = ["NYSE"]
        with pytest.raises(ValueError, match="exchange coverage"):
            self.verify(dated)

    def test_unknown_sector(self, dated):
        dated[0]["securities"][0] = replace(
            dated[0]["securities"][0], sector="Unknown",
        )
        dated[3]["classifications"][0]["sector"] = "Unknown"
        with pytest.raises(ValueError, match="Unverified universe or sector"):
            self.verify(dated)

    def test_fixture_gate(self, dated):
        with pytest.raises(PermissionError):
            self.verify(dated, fixture_mode=False)

    def test_mixed_modes_and_changed_taxonomy(self, dated):
        from app.research_adjustment_capture import _roster_contract

        report = {"universe_sector": self.verify(dated)}
        assert _roster_contract([report, report]) is not None
        with pytest.raises(ValueError, match="Mixed roster evidence"):
            _roster_contract([report, {}])
        other = {"universe_sector": dict(report["universe_sector"], taxonomy="OTHER")}
        with pytest.raises(ValueError, match="changed source contract"):
            _roster_contract([report, other])

    @pytest.fixture
    def capture_args(self, scenario, tmp_path):
        from copy import deepcopy
        from dataclasses import asdict
        from hashlib import sha256
        import exchange_calendars as xcals
        from app import research_evidence_integration as legacy
        from app import research_source_binding as source
        from app import research_adjustment_capture as capture
        from app import research_prospective_capture as store

        args, _ = scenario
        snapshot = args["snapshot"]
        request = deepcopy(next(iter(args["signal_requests"].values())))
        day = request["signal_session"]
        calendar = xcals.get_calendar(
            "XNYS", start=(day - timedelta(days=180)).isoformat(),
            end=(day + timedelta(days=30)).isoformat(),
        )
        close = calendar.session_close(day.isoformat()).to_pydatetime()
        request["decision_at"] += timedelta(minutes=30)
        decision = request["decision_at"]
        assert decision >= close

        # No synthetic corporate actions: raw and adjusted observations agree.
        request["securities"] = [
            replace(s, available_at=decision) for s in request["securities"]
        ]
        for sid, rows in request["observations_by_security"].items():
            request["observations_by_security"][sid] = [
                replace(
                    row, adjusted_close=row.raw_close,
                    available_at=max(row.available_at,
                        calendar.session_close(row.session.isoformat()).to_pydatetime()),
                ) for row in rows
            ]

        def row(item):
            fields = asdict(item)
            del fields["source_fingerprint"]
            return fields

        # Retain the previously accepted canonical request field binding.
        source_blob = legacy._encode(dict(
            schema=source.SCHEMA, publisher="Fixture field source",
            signal_session=day, received_at=decision.isoformat(),
            securities=[dict(row(s), sector_as_of=day) for s in request["securities"]],
            bars=[row(b) for sid, rows in sorted(
                request["observations_by_security"].items()
            ) for b in rows],
        ))
        digest = sha256(source_blob).hexdigest()
        request["securities"] = [
            replace(s, source_fingerprint=digest) for s in request["securities"]
        ]
        request["observations_by_security"] = {
            sid: [replace(b, source_fingerprint=digest) for b in rows]
            for sid, rows in request["observations_by_security"].items()
        }
        adjustment = legacy._encode(dict(
            schema=capture.SCHEMA, publisher="Fixture action desk",
            signal_session=day, received_at=decision.isoformat(), actions=[],
            coverage=[dict(
                security_id=sid, start_session=min(b.session for b in rows),
                end_session=day, available_at=decision.isoformat(), complete=True,
            ) for sid, rows in sorted(request["observations_by_security"].items()) if rows],
        ))
        roster, sectors = _roster_sources(request, close)
        anchors = dict(
            path=tmp_path / "roster.synthetic.sqlite3", fixture_mode=True,
            expected_snapshot_fingerprint=snapshot["snapshot_fingerprint"],
        )
        store.initialize_capture_store(snapshot=snapshot, **anchors)
        return dict(
            **anchors, expected_head_fingerprint=None, request=request,
            source_artifacts={digest: source_blob}, adjustment_evidence=adjustment,
            membership_evidence=legacy._encode(roster),
            sector_evidence=legacy._encode(sectors),
        )

    def test_capture_and_strict_anchored_replay(self, capture_args):
        from app import research_adjustment_capture as api

        saved = api.capture_adjustment_session(**capture_args)
        assert saved["synthetic_universe_sector_bound"] is True
        before = capture_args["path"].read_bytes()
        replay = api.replay_adjustment_evidence(
            path=capture_args["path"], fixture_mode=True,
            expected_snapshot_fingerprint=capture_args["expected_snapshot_fingerprint"],
            expected_head_fingerprint=saved["head_fingerprint"],
            require_universe_sector=True,
        )
        assert replay["synthetic_universe_sector_bound"] is True
        assert replay["adjustment_manifest"]["reports"] == [saved["adjustment_report"]]
        assert capture_args["path"].read_bytes() == before
        assert replay["operational_authorization"] is False
        assert replay["observation_clock_started"] is False

    def test_missing_source_atomic_rejection(self, capture_args):
        from app import research_adjustment_capture as api

        before = capture_args["path"].read_bytes()
        capture_args["membership_evidence"] = None
        with pytest.raises(ValueError, match="Original universe and sector source"):
            api.capture_adjustment_session(**capture_args)
        assert capture_args["path"].read_bytes() == before

    def test_legacy_capture_cannot_satisfy_strict_replay(self, capture_args):
        from app import research_adjustment_capture as api

        capture_args.pop("membership_evidence")
        capture_args.pop("sector_evidence")
        saved = api.capture_adjustment_session(**capture_args)
        assert saved["synthetic_universe_sector_bound"] is False
        with pytest.raises(ValueError, match="Bound universe and sector evidence"):
            api.replay_adjustment_evidence(
                path=capture_args["path"], fixture_mode=True,
                expected_snapshot_fingerprint=capture_args["expected_snapshot_fingerprint"],
                expected_head_fingerprint=saved["head_fingerprint"],
                require_universe_sector=True,
            )
