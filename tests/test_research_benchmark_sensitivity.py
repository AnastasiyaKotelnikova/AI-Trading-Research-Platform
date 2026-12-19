"""Synthetic acceptance for O6-C benchmark configuration."""

from copy import deepcopy
from decimal import Decimal

import pytest

from app.research_benchmark_sensitivity import (
    COST_SCENARIOS,
    MARKET_ACTION_STATUS,
    PORTFOLIOS,
    PRIMARY_COST_BPS,
    RANDOM_SEEDS,
    fixture_input_fingerprint,
    market_reference,
    rerank_random_candidates,
    run_benchmark_sensitivity,
    scenario_costs,
)

from app.research_corporate_actions import (
    CorporateAction,
    UnsupportedCorporateAction,
)

from app.research_execution_costs import (
    ExecutionCostConfig,
    affordable_shares,
    calculate_fill,
)

from app.research_portfolio_scheduler import Candidate

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)

from tests.test_research_benchmark_integration import (
    comparison,
    scenario,
)


SESSIONS = (
    "2027-01-04",
    "2027-01-05",
    "2027-01-06",
)

RAW = "AS_TRADED_UNADJUSTED"


def dividend(
    effective=SESSIONS[1],
    payment=SESSIONS[2],
    event_id="DIV-1",
):

    return CorporateAction(
        event_id=event_id,
        symbol="SPY",
        kind="CASH_DIVIDEND",
        effective_date=effective,
        value=Decimal("1"),
        payment_date=payment,
        verified=True,
    )


def split(ratio):

    return CorporateAction(
        event_id="SPLIT-1",
        symbol="SPY",
        kind="STOCK_SPLIT",
        effective_date=SESSIONS[1],
        value=Decimal(str(ratio)),
        verified=True,
    )


def reference(
    actions=(),
    prices=(100, 100, 100),
    capital=1000,
    costs=None,
    **changes,
):

    arguments = {
        "symbol": "SPY",
        "sessions": SESSIONS,
        "prices": dict(zip(SESSIONS, prices)),
        "starting_capital": capital,
        "costs": (
            costs
            if costs is not None
            else ExecutionCostConfig()
        ),
        "actions": actions,
        "price_basis": RAW,
        "action_status": MARKET_ACTION_STATUS,
        "fixture_mode": True,
    }

    arguments.update(changes)

    return market_reference(**arguments)


@pytest.mark.parametrize("bps", COST_SCENARIOS)
def test_cost_scenarios(bps):

    costs = scenario_costs(bps)

    buy = calculate_fill("BUY", 100, 1, costs)

    sell = calculate_fill("SELL", 100, 1, costs)

    expected = Decimal(bps) / Decimal("100")

    assert buy.execution_price == 100 + expected

    assert sell.execution_price == 100 - expected

    assert buy.commission == 0

    assert sell.commission == 0

    assert (
        buy.total_execution_cost
        + sell.total_execution_cost
        == expected * 2
    )

    shares = affordable_shares(
        100,
        1000,
        1000,
        costs,
    )

    assert shares == 9


@pytest.mark.parametrize(
    "invalid",
    [0, 15, 100, True, 10.0],
)
def test_unapproved_cost_scenario(invalid):

    with pytest.raises(ValueError):
        scenario_costs(invalid)


def test_market_reference_no_actions():

    result = reference()

    assert result["final_equity"] == 1000

    assert result["net_return_pct"] == 0

    assert result["transaction_costs"] == 0


def test_market_reference_dividend_payment():

    result = reference(
        actions=[dividend()],
        prices=(100, 99, 100),
    )

    assert result["final_equity"] == 1010

    assert result["dividend_cash_received"] == 10

    assert result["dividend_receivable"] == 0

    assert result["equity_curve"][1][
        "DividendReceivable"
    ] == 10

    assert result["equity_curve"][1]["Cash"] == 0


def test_unpaid_dividend_retained_in_equity():

    result = reference(
        actions=[
            dividend(payment="2027-01-15")
        ],
    )

    assert result["final_equity"] == 1010

    assert result["dividend_cash_received"] == 0

    assert result["dividend_receivable"] == 10


def test_no_entry_day_dividend_entitlement():

    result = reference(
        actions=[
            dividend(effective=SESSIONS[0])
        ],
    )

    assert result["dividend_cash_received"] == 0

    assert result["dividend_receivable"] == 0

    assert result["final_equity"] == 1000


def test_final_day_dividend_entitlement():

    result = reference(
        actions=[
            dividend(
                effective=SESSIONS[-1],
                payment="2027-01-15",
            )
        ],
    )

    assert result["dividend_receivable"] == 10

    assert result["final_equity"] == 1010


def test_whole_share_split():

    result = reference(
        actions=[split(2)],
        prices=(100, 50, 50),
    )

    assert result["entry_fill"]["shares"] == 10

    assert result["exit_fill"]["shares"] == 20

    assert result["final_equity"] == 1000


def test_fractional_split_rejected():

    with pytest.raises(UnsupportedCorporateAction):

        reference(
            actions=[split("1.5")],
            capital=900,
        )


def test_duplicate_action_rejected():

    with pytest.raises(
        ValueError,
        match="Duplicate corporate action",
    ):

        reference(
            actions=[
                dividend(),
                dividend(),
            ],
        )


def test_ambiguous_action_order_rejected():

    with pytest.raises(
        ValueError,
        match="same-session action ordering",
    ):

        reference(
            actions=[
                dividend(),
                split(2),
            ],
        )


def test_action_outside_calendar_rejected():

    with pytest.raises(
        ValueError,
        match="outside supplied calendar",
    ):

        reference(
            actions=[
                dividend(
                    effective="2027-01-07",
                    payment="2027-01-08",
                )
            ],
        )


def test_market_action_declaration_required():

    with pytest.raises(ValueError):

        reference(
            action_status="UNKNOWN",
        )


def test_adjusted_prices_rejected():

    with pytest.raises(ValueError):

        reference(
            price_basis="ADJUSTED_CLOSE",
        )


def test_market_calendar_mismatch_rejected():

    with pytest.raises(ValueError):

        reference(
            prices=(100, 100),
        )


def test_market_fixture_mode_required():

    with pytest.raises(PermissionError):

        reference(
            fixture_mode=False,
        )


def test_costs_not_double_counted():

    costs = scenario_costs(10)

    result = reference(costs=costs)

    assert result["entry_fill"]["shares"] == 9

    assert result["transaction_costs"] == pytest.approx(
        1.8
    )

    assert result["final_equity"] == pytest.approx(
        998.2
    )


def test_random_seed_inventory():

    assert RANDOM_SEEDS == tuple(range(42, 62))

    assert PRIMARY_COST_BPS == 10


def test_random_ranking_reproducibility():

    candidates = tuple(
        Candidate(
            f"FIXTURE-{index}",
            SESSIONS[0],
            index,
        )
        for index in range(1, 11)
    )

    result = rerank_random_candidates(
        candidates,
        42,
    )

    assert result == rerank_random_candidates(
        tuple(reversed(candidates)),
        42,
    )

    assert {
        item.symbol
        for item in result
    } == {
        item.symbol
        for item in candidates
    }

    assert [
        item.rank
        for item in result
    ] == list(range(1, 11))

    assert result != rerank_random_candidates(
        candidates,
        43,
    )


def test_random_unapproved_seed_rejected():

    with pytest.raises(ValueError):

        rerank_random_candidates(
            (),
            62,
        )


def test_random_duplicate_candidate_rejected():

    candidate = Candidate(
        "FIXTURE-A",
        SESSIONS[0],
        1,
    )

    with pytest.raises(ValueError):

        rerank_random_candidates(
            (candidate, candidate),
            42,
        )


def integrated_arguments(comparison):

    arguments = deepcopy(comparison)

    sessions = sorted(
        arguments["market_prices"]["SPY"]
    )

    arguments["market_price_basis"] = RAW

    arguments["market_action_status"] = (
        MARKET_ACTION_STATUS
    )

    arguments["market_actions"] = (
        dividend(
            effective=sessions[1],
            payment=sessions[-1],
        ),
    )

    arguments["expected_fixture_input_fingerprint"] = (
        fixture_input_fingerprint(
            bars=arguments["bars"],
            market_prices=arguments["market_prices"],
            market_actions=arguments["market_actions"],
            market_action_status=arguments[
                "market_action_status"
            ],
            price_basis=arguments["price_basis"],
            market_price_basis=arguments[
                "market_price_basis"
            ],
            fixture_mode=True,
        )
    )

    return arguments


def test_complete_integrated_sensitivity(comparison):

    arguments = integrated_arguments(comparison)

    original = deepcopy(arguments)

    result = run_benchmark_sensitivity(
        **arguments
    )

    assert arguments == original

    assert result["primary_scenario"] == "10"

    assert set(result["scenarios"]) == {
        "5", "10", "25", "50"
    }

    sessions = result["manifest"][
        "execution_sessions"
    ]

    for bps, item in result["scenarios"].items():

        assert set(item["portfolios"]) == set(
            PORTFOLIOS
        )

        assert item["slippage_bps_per_side"] == int(
            bps
        )

        for portfolio in item["portfolios"].values():

            assert [
                row["Date"]
                for row in portfolio["equity_curve"]
            ] == sessions

        ensemble = item["random_ensemble"]

        assert ensemble["seed_count"] == 20

        assert [
            member["seed"]
            for member in ensemble["members"]
        ] == list(RANDOM_SEEDS)

        values = [
            member["net_return_pct"]
            for member in ensemble["members"]
        ]

        assert ensemble[
            "minimum_net_return_pct"
        ] == min(values)

        assert ensemble[
            "maximum_net_return_pct"
        ] == max(values)

        assert values[0] == item[
            "portfolio_returns_pct"
        ]["RANDOM_SELECTION"]

        assert item["portfolio_returns_pct"][
            "CASH"
        ] == 0

        assert item["portfolios"]["SPY"][
            "dividend_cash_received"
        ] > 0

        for name, excess in item[
            "benchmark_excess_return_pp"
        ].items():

            assert excess == pytest.approx(
                item["portfolio_returns_pct"][
                    "MOMENTUM"
                ]
                - item["portfolio_returns_pct"][name]
            )

    for field in AUTHORIZATION_FIELDS:

        assert result[field] is False

    assert all(
        value is False
        for value in result[
            "authorization_gates"
        ].values()
    )

    assert result[
        "regulatory_fees_calibrated"
    ] is False

    assert result[
        "actual_configuration_reconciled"
    ] is False

    assert result[
        "final_evaluation_boundary_approved"
    ] is False

    payload = deepcopy(result)

    fingerprint = payload.pop(
        "result_fingerprint"
    )

    assert protocol_fingerprint(
        payload
    ) == fingerprint

    repeated = run_benchmark_sensitivity(
        **arguments
    )

    assert repeated == result


def test_changed_fixture_anchor_rejected(comparison):

    arguments = integrated_arguments(comparison)

    first = next(iter(
        arguments["market_prices"]["SPY"]
    ))

    arguments["market_prices"]["SPY"][first] += 1

    with pytest.raises(
        ValueError,
        match="Fixture input fingerprint mismatch",
    ):

        run_benchmark_sensitivity(
            **arguments
        )


def test_integrated_fixture_mode_required():

    with pytest.raises(PermissionError):

        run_benchmark_sensitivity(
            capture_path=None,
            report_path=None,
            expected_snapshot_fingerprint=None,
            expected_head_fingerprint=None,
            expected_report_sha256=None,
            expected_fixture_input_fingerprint=None,
            bars={},
            market_prices={},
            market_actions=(),
            market_action_status=None,
            price_basis=None,
            market_price_basis=None,
            fixture_mode=False,
        )
