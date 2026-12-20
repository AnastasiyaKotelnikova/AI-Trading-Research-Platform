import pytest

from app.research_action_quarantine import (
    classify_action_quarantine,
)


def classify(events=(), **kwargs):
    options = {
        "batch_symbols": {"B1": ("AAA", "BBB")},
        "coverage_verified": True,
        "fixture_mode": True,
    }
    options.update(kwargs)
    return classify_action_quarantine(events, **options)


def event(**kwargs):
    record = {
        "batch": "B1",
        "event_id": "E1",
        "symbol": "AAA",
        "issue": "UNSUPPORTED_DIVIDEND",
        "identity_verified": True,
        "verified": False,
    }
    record.update(kwargs)
    return record


def test_fixture_guard():
    with pytest.raises(PermissionError):
        classify(fixture_mode=False)


def test_supported_verified_dividend():
    result = classify([event(
        issue=None,
        verified=True,
        kind="CASH_DIVIDEND",
    )])
    assert result.blocked_symbols == ()


def test_supported_verified_split():
    result = classify([event(
        issue=None,
        verified=True,
        kind="STOCK_SPLIT",
    )])
    assert result.blocked_symbols == ()


def test_unsupported_dividend():
    result = classify([event()])
    assert result.blocked_symbols == ("AAA",)
    assert result.blocked_batches == ()


def test_unsupported_category():
    result = classify([event(
        issue="UNSUPPORTED_ACTION_CATEGORY"
    )])
    assert result.blocked_symbols == ("AAA",)


def test_missing_symbol_blocks_batch():
    result = classify([event(symbol=None)])
    assert result.blocked_symbols == ("AAA", "BBB")
    assert result.blocked_batches == ("B1",)


def test_unverified_identity_blocks_batch():
    result = classify([event(identity_verified=False)])
    assert result.blocked_batches == ("B1",)


def test_outside_batch_symbol():
    result = classify([event(symbol="CCC")])
    assert result.blocked_symbols == ("AAA", "BBB")


def test_unresolved_identity_blocks_batch():
    result = classify([event(
        issue="UNRESOLVED_ACTION_SYMBOL"
    )])
    assert result.blocked_batches == ("B1",)


def test_unverified_coverage():
    result = classify(coverage_verified=False)
    assert result.blocked_symbols == ("AAA", "BBB")


def test_empty_response_not_certification():
    result = classify()
    assert result.completeness_certified is False


def test_benchmark_restriction():
    result = classify(
        [event()],
        benchmark_symbols=("AAA",),
    )
    assert result.blocked_benchmarks == ("AAA",)


def test_open_position_restriction():
    result = classify(
        [event()],
        open_positions={
            "P1": ("AAA",),
            "P2": ("BBB",),
        },
    )
    assert result.blocked_portfolios == ("P1",)


def test_evidence_preserved():
    result = classify([event()])
    assert result.evidence == ((
        "B1", "E1", "AAA",
        "UNSUPPORTED_DIVIDEND", "SECURITY"
    ),)


def test_unknown_batch_rejected():
    with pytest.raises(ValueError):
        classify([event(batch="UNKNOWN")])


def test_unverified_candidate_blocked():
    result = classify([event(
        issue=None,
        verified=False,
        kind="CASH_DIVIDEND",
    )])
    assert result.blocked_symbols == ("AAA",)


def test_unsupported_verified_kind_blocked():
    result = classify([event(
        issue=None,
        verified=True,
        kind="MERGER",
    )])
    assert result.blocked_symbols == ("AAA",)


def test_no_operational_authorization():
    result = classify()
    assert result.operational_authorized is False
    assert result.completeness_certified is False


def test_deterministic_result():
    assert classify([event()]) == classify([event()])


def test_verified_dividend_without_verified_identity():
    result = classify([event(
        issue=None,
        verified=True,
        identity_verified=False,
        kind="CASH_DIVIDEND",
    )])
    assert result.blocked_batches == ("B1",)
    assert result.blocked_symbols == ("AAA", "BBB")


def test_verified_split_without_verified_identity():
    result = classify([event(
        issue=None,
        verified=True,
        identity_verified=False,
        kind="STOCK_SPLIT",
    )])
    assert result.blocked_batches == ("B1",)
    assert result.blocked_symbols == ("AAA", "BBB")


def test_missing_identity_verification_blocks_batch():
    record = event(
        issue=None,
        verified=True,
        kind="CASH_DIVIDEND",
    )
    del record["identity_verified"]

    result = classify([record])

    assert result.blocked_batches == ("B1",)
    assert result.operational_authorized is False
