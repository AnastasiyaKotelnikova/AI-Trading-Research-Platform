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

class TestApprovedFF12Classification:
    def test_all_published_groups(self):
        from app.research_universe import classify_sec_sic_ff12
        cases = {
            "2011": "NoDur", "3711": "Durbl", "3712": "Manuf",
            "1311": "Enrgy", "2810": "Chems", "3571": "BusEq",
            "4813": "Telcm", "4911": "Utils", "5411": "Shops",
            "2834": "Hlth", "6021": "Money", "1000": "Other",
        }
        for sic, group in cases.items():
            assert classify_sec_sic_ff12(sic) == group

    def test_boundaries_and_leading_zero(self):
        from app.research_universe import classify_sec_sic_ff12
        for sic, group in [
            ("0100", "NoDur"), (100, "NoDur"), ("100", "NoDur"),
            (3692, "BusEq"), (3693, "Hlth"), (3694, "BusEq"),
            (3713, "Manuf"), (3714, "Durbl"), (3715, "Manuf"),
        ]:
            assert classify_sec_sic_ff12(sic) == group

    def test_invalid_sic_never_becomes_other(self):
        from app.research_universe import classify_sec_sic_ff12
        for value in (None, "", "Unknown", " 3571", "3571 ", 0, True,
                      99, 10000, -1, 3571.0, "３５７１"):
            with pytest.raises(ValueError):
                classify_sec_sic_ff12(value)

    def test_mapping_matches_approved_reference_fingerprint(self):
        from hashlib import sha256
        import json
        from app import research_universe as api
        calculated = sha256(json.dumps(
            api._FF12_RANGES, separators=(",", ":"), ensure_ascii=True,
        ).encode()).hexdigest()
        assert calculated == api.FF12_MAPPING_SHA256
        assert len(api._FF12_RANGES) == 12
        assert api.FF12_TAXONOMY.endswith(calculated)

    def normalize(self, obj=None, **changes):
        from hashlib import sha256
        import json
        from app.research_universe import normalize_sec_ff12_submission
        raw = json.dumps(obj if obj is not None else {
            "cik": "0000000123", "tickers": ["FIXTURE", "SECOND"],
            "exchanges": ["Nasdaq", "NYSE"], "sic": "3571",
        }).encode()
        params = dict(
            source_bytes=raw, expected_source_fingerprint=sha256(raw).hexdigest(),
            expected_cik=123, security_id="ID-001", expected_ticker="FIXTURE",
            expected_exchange="NASDAQ",
        )
        params.update(changes)
        return normalize_sec_ff12_submission(**params)

    def test_source_identity_and_digest(self):
        result = self.normalize()
        assert result["sector"] == "BusEq"
        assert result["cik"] == "0000000123"
        assert result["security_id"] == "ID-001"
        assert result["sic"] == "3571"
        assert len(result["source_fingerprint"]) == 64
        assert result["provider_authenticity_verified"] is False
        assert result["independent_receipt_time_verified"] is False
        assert result["operational_classification_verified"] is False

    def test_wrong_issuer_rejected(self):
        with pytest.raises(ValueError, match="issuer identity"):
            self.normalize(expected_cik=124)

    def test_wrong_ticker_exchange_pair_rejected(self):
        with pytest.raises(ValueError, match="ticker or exchange"):
            self.normalize(expected_ticker="SECOND", expected_exchange="NASDAQ")
        with pytest.raises(ValueError, match="ticker or exchange"):
            self.normalize(expected_ticker="FIXTURE-B")

    def test_missing_or_malformed_classification_rejected(self):
        with pytest.raises(ValueError, match="SEC SIC"):
            self.normalize({
                "cik": 123, "tickers": ["FIXTURE"], "exchanges": ["Nasdaq"],
            })

    def test_invalid_listing_inventory_rejected(self):
        with pytest.raises(ValueError, match="inventory"):
            self.normalize({
                "cik": 123, "tickers": ["FIXTURE", "SECOND"],
                "exchanges": ["Nasdaq"], "sic": "3571",
            })
        with pytest.raises(ValueError, match="Ambiguous"):
            self.normalize({
                "cik": 123, "tickers": ["FIXTURE", "FIXTURE"],
                "exchanges": ["Nasdaq", "Nasdaq"], "sic": "3571",
            })

    def test_source_hash_mismatch_rejected(self):
        with pytest.raises(ValueError, match="fingerprint"):
            self.normalize(expected_source_fingerprint="0" * 64)

    def test_duplicate_json_field_rejected(self):
        from hashlib import sha256
        raw = b'{"cik":123,"sic":"3571","sic":"6021","tickers":["FIXTURE"],"exchanges":["Nasdaq"]}'
        with pytest.raises(ValueError, match="Duplicate SEC JSON"):
            self.normalize(
                source_bytes=raw, expected_source_fingerprint=sha256(raw).hexdigest(),
            )

class TestActualFormatSourceReconciliation:
    def fixture(self):
        import json
        day = date(2027, 1, 4)
        close = datetime(2027, 1, 4, 21, tzinfo=UTC)
        decision = close + timedelta(hours=2)
        nasdaq = (
            "Symbol|Security Name|Market Category|ETF|Test Issue\n"
            "AAA|A Common Stock|Q|N|N\n"
            "BBB|B Common Stock|Q|N|N\n"
            "FUND|Sample Fund|Q|Y|N\n"
            "File Creation Time: 0104202717:01||||\n"
        ).encode()
        other = (
            "ACT Symbol|Security Name|Exchange|ETF|Test Issue\n"
            "CCC|C Common Stock|N|N|N\n"
            "OUT|Other Listing|P|N|N\n"
            "File Creation Time: 0104202717:01||||\n"
        ).encode()

        def asset(symbol, exchange, number):
            return {
                "class": "us_equity", "status": "active",
                "symbol": symbol, "exchange": exchange,
                "id": f"00000000-0000-0000-0000-{number:012d}",
            }

        assets = [
            asset("AAA", "NASDAQ", 1), asset("BBB", "NASDAQ", 2),
            asset("CCC", "NYSE", 3), asset("ASSETONLY", "NYSE", 4),
        ]
        sec = dict(fields=["cik", "name", "ticker", "exchange"], data=[
            [101, "A", "AAA", "Nasdaq"], [303, "C", "CCC", "NYSE"],
            [404, "Extra", "SECONLY", "NYSE"],
        ])
        submissions = {
            "0000000101": {
                "content": json.dumps({
                    "cik": 101, "tickers": ["AAA"], "exchanges": ["Nasdaq"],
                    "sic": "3571",
                }).encode(),
                "received_at": decision,
            },
        }
        return {
            "nasdaq_bytes": nasdaq, "other_bytes": other,
            "alpaca_assets_bytes": json.dumps(assets).encode(),
            "sec_directory_bytes": json.dumps(sec).encode(),
            "source_receipts": {
                key: decision for key in ("nasdaq", "other", "alpaca_assets", "sec_directory")
            },
            "sec_submissions": submissions, "signal_session": day,
            "session_close": close, "decision_at": decision,
        }

    def run_reconciliation(self, args=None):
        from app.research_universe import reconcile_research_sources
        return reconcile_research_sources(**(self.fixture() if args is None else args))

    def find(self, result, symbol):
        return [row for row in result["directory_rows"] if row["symbol"] == symbol]

    def test_actual_format_preserves_every_directory_row(self):
        from app.metadata_builder import parse_research_directory
        args = self.fixture()
        report = parse_research_directory(args["other_bytes"], directory="other")
        assert len(report["rows"]) == 2
        assert report["rows"][1]["source_exchange_code"] == "P"
        assert report["rows"][1]["exchange"] is None
        assert report["declared_generation_date"] == "2027-01-04"
        assert report["declared_generation_timezone_verified"] is False

    def test_match_exclusions_and_unresolved_reconciled(self):
        from hashlib import sha256
        args = self.fixture()
        result = self.run_reconciliation(args)
        assert result["summary"] == {
            "directory_rows": 5, "explicit_source_exclusions": 2,
            "candidate_rows": 3, "exact_three_source_matches": 2,
            "unresolved_identity_candidates": 1, "derived_ff12_classifications": 1,
            "matched_without_classification": 1,
        }
        aaa = self.find(result, "AAA")[0]
        assert aaa["classification"]["sector"] == "BusEq"
        assert aaa["directory_common_stock_name_hint"] is True
        assert aaa["sector_verified"] is False
        assert aaa["security_type_verified"] is False
        assert not any(item["eligible_for_signal"] for item in result["directory_rows"])
        assert self.find(result, "BBB")[0]["reasons"] == ["MISSING_SEC_PAIR"]
        assert "ETF" in self.find(result, "FUND")[0]["reasons"]
        assert "EXCHANGE_NOT_ALLOWED" in self.find(result, "OUT")[0]["reasons"]
        assert result["source_manifest"]["nasdaq"]["source_fingerprint"] == sha256(
            args["nasdaq_bytes"]
        ).hexdigest()
        assert result["source_only_pairs"]["alpaca_active_pairs_without_directory"] == [
            ("ASSETONLY", "NYSE")
        ]
        assert result["source_only_pairs"]["sec_pairs_without_directory"] == [
            ("SECONLY", "NYSE")
        ]
        assert result["operational_authorization"] is False
        assert result["observation_clock_started"] is False

    def test_missing_classification_never_falls_back_to_other(self):
        args = self.fixture()
        args["sec_submissions"] = {}
        result = self.run_reconciliation(args)
        assert result["summary"]["derived_ff12_classifications"] == 0
        assert self.find(result, "AAA")[0]["classification"] is None
        assert "SEC_SUBMISSION_NOT_SUPPLIED" in self.find(result, "AAA")[0]["reasons"]

    def test_bad_submission_preserves_unresolved_row(self):
        import json
        args = self.fixture()
        args["sec_submissions"]["0000000101"]["content"] = json.dumps({
            "cik": 999, "tickers": ["AAA"], "exchanges": ["Nasdaq"], "sic": "3571",
        }).encode()
        result = self.run_reconciliation(args)
        aaa = self.find(result, "AAA")[0]
        assert aaa["classification"] is None
        assert "SEC_SUBMISSION_IDENTITY_OR_SIC_UNRESOLVED" in aaa["reasons"]
        assert aaa["eligible_for_signal"] is False

    def test_duplicate_directory_pair_retained(self):
        args = self.fixture()
        args["sec_submissions"] = {}
        args["nasdaq_bytes"] = args["nasdaq_bytes"].replace(
            b"File Creation Time:", b"AAA|A Common Stock|Q|N|N\nFile Creation Time:",
        )
        result = self.run_reconciliation(args)
        records = self.find(result, "AAA")
        assert len(records) == 2
        assert all("AMBIGUOUS_DIRECTORY_PAIR" in item["reasons"] for item in records)

    def test_ticker_on_both_exchanges_unresolved(self):
        args = self.fixture()
        args["sec_submissions"] = {}
        args["other_bytes"] = args["other_bytes"].replace(
            b"File Creation Time:", b"AAA|A Common Stock|N|N|N\nFile Creation Time:",
        )
        result = self.run_reconciliation(args)
        assert len(self.find(result, "AAA")) == 2
        assert all("AMBIGUOUS_DIRECTORY_TICKER" in r["reasons"] for r in self.find(result, "AAA"))

    def test_duplicate_alpaca_pair_unresolved(self):
        import json
        args = self.fixture()
        args["sec_submissions"] = {}
        assets = json.loads(args["alpaca_assets_bytes"])
        assets.append(dict(assets[0]))
        args["alpaca_assets_bytes"] = json.dumps(assets).encode()
        result = self.run_reconciliation(args)
        assert "UNRESOLVED_ALPACA_PAIR" in self.find(result, "AAA")[0]["reasons"]

    def test_reused_alpaca_security_id_unresolved(self):
        import json
        args = self.fixture()
        args["sec_submissions"] = {}
        assets = json.loads(args["alpaca_assets_bytes"])
        assets[1]["id"] = assets[0]["id"]
        args["alpaca_assets_bytes"] = json.dumps(assets).encode()
        result = self.run_reconciliation(args)
        assert "AMBIGUOUS_ALPACA_SECURITY_ID" in self.find(result, "AAA")[0]["reasons"]

    def test_duplicate_sec_pair_unresolved(self):
        import json
        args = self.fixture()
        args["sec_submissions"] = {}
        source = json.loads(args["sec_directory_bytes"])
        source["data"].append(source["data"][0])
        args["sec_directory_bytes"] = json.dumps(source).encode()
        result = self.run_reconciliation(args)
        assert "UNRESOLVED_SEC_PAIR" in self.find(result, "AAA")[0]["reasons"]

    def test_stale_directory_rejected(self):
        args = self.fixture()
        args["nasdaq_bytes"] = args["nasdaq_bytes"].replace(b"01042027", b"01032027")
        with pytest.raises(ValueError, match="generation date"):
            self.run_reconciliation(args)

    def test_late_or_missing_source_receipt_rejected(self):
        args = self.fixture()
        args["source_receipts"]["sec_directory"] = args["decision_at"] + timedelta(seconds=1)
        with pytest.raises(ValueError, match="receipt outside"):
            self.run_reconciliation(args)
        del args["source_receipts"]["sec_directory"]
        with pytest.raises(ValueError, match="receipt inventory"):
            self.run_reconciliation(args)

    def test_unassociated_submission_rejected(self):
        args = self.fixture()
        args["sec_submissions"]["0000000999"] = args["sec_submissions"]["0000000101"]
        with pytest.raises(ValueError, match="Unexpected SEC submission"):
            self.run_reconciliation(args)

    def test_no_permanent_ticker_suffix_exclusion(self):
        args = self.fixture()
        args["nasdaq_bytes"] = args["nasdaq_bytes"].replace(b"AAA|", b"AAAW|")
        args["alpaca_assets_bytes"] = args["alpaca_assets_bytes"].replace(b'"AAA"', b'"AAAW"')
        args["sec_directory_bytes"] = args["sec_directory_bytes"].replace(b'"AAA"', b'"AAAW"')
        sub = args["sec_submissions"]["0000000101"]
        sub["content"] = sub["content"].replace(b'"AAA"', b'"AAAW"')
        result = self.run_reconciliation(args)
        record = self.find(result, "AAAW")[0]
        assert record["exact_three_source_match"] is True
        assert record["classification"]["sector"] == "BusEq"
        assert record["explicit_source_exclusion"] is False

    def test_invalid_directory_flags_rejected(self):
        args = self.fixture()
        args["nasdaq_bytes"] = args["nasdaq_bytes"].replace(b"|Q|N|N\n", b"|Q|X|N\n", 1)
        with pytest.raises(ValueError, match="ETF or test-issue"):
            self.run_reconciliation(args)
