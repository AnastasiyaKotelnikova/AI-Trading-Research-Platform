"""O9-G. One fixed Scanner Desk fixture, through accepted BUY reservations only."""
from decimal import Decimal as D
import hashlib
import json

from app.position_sizing import CapitalCandidate, CapitalProtectionLimits, assess_portfolio_capital
from app.research_execution_costs import ExecutionCostConfig
from app.research_fidelity_execution_costs import scenario_costs, calculate_fill
from app.research_o9_offline import offline_profile, review_offline_snapshot
from app.research_paper_gateway import SyntheticPaperGateway, MODE
from app.research_paper_persistence import SyntheticPaperJournal
from app.research_prospective_signals import generate_prospective_signals, PRICE_BASIS, LIQUIDITY_BASIS

# Explicit fictional raw opens and sectors, independent of ranking and prior closes.
OPEN = (("SIMA", "41.00", "GROUP_A"), ("SIMB", "66.50", "GROUP_A"),
        ("SIMC", "27.50", "GROUP_B"))


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rank(sample):
    require(digest(sample) == "d96ca8a5c689f18682eb9b1d036d6676d13d66fac2f32b2705eff4f0af9356ad",
            "Unexpected scanner sample")
    h, day, at = (sample[k] for k in ("histories", "day", "decision"))
    return generate_prospective_signals(
        histories=h, signal_session=day, decision_at=at,
        universe=dict(as_of=day, available_at=at, symbols=sorted(h)),
        price_basis=PRICE_BASIS, liquidity_basis=LIQUIDITY_BASIS, fixture_mode=True)


def prepare(config, evidence, opens=OPEN):
    schedule = config["verified_synthetic_calendar"]["schedule"]
    require(digest(schedule) == "621133393194c6dd78484a514d05247fcc7fa39fd44c02d2653de043096715ad",
            "Calendar drift")
    require(digest(config["desk_policy"]) ==
            "14d700c8940dd752d9ae8b1d8a3c0d07246060bc9d6ceead631aab48a7e1462c", "Policy drift")
    require(digest(opens) == digest(OPEN), "Opening fixture mismatch")
    p, fee = config["desk_policy"]
    signals = rank({k: v for k, v in evidence.items() if k != "scanner"})
    require(digest(signals) == digest(evidence["scanner"]), "Scanner drift")
    entry = schedule[50]
    require(signals["earliest_entry_session"] == entry["session"], "Entry session mismatch")
    require([x["symbol"] for x in signals["candidates"]] == [x[0] for x in opens]
            and signals["excluded_count"] == 3, "Unexpected selection")
    def pct(key):
        return D(str(p[key])) * 100
    limits = CapitalProtectionLimits(
        max_positions=p["max_positions"], max_position_pct=pct("max_position_weight"),
        max_trade_risk_pct=pct("max_trade_risk_weight"),
        max_portfolio_risk_pct=pct("max_portfolio_risk_weight"),
        max_sector_pct=pct("max_sector_weight"),
        max_exposure_pct=min(pct("max_total_exposure"), 100-pct("minimum_cash_weight")))
    costs = scenario_costs(fee["primary_slippage_bps_per_side"])
    candidates = []
    for item, (symbol, price, sector) in zip(signals["candidates"], opens):
        require(item["approved"] is True, "Candidate not approved")
        price = D(price)
        stop = price * (1 - D(str(p["stop_pct"])) / 100)
        # A rounded one-share sell fee bounds the assessment per share.
        candidates.append(CapitalCandidate(
            symbol=symbol, sector=sector, rank=item["rank"], approved=True,
            entry=price, stop=stop, requested_allocation_pct=limits.max_position_pct,
            entry_cost_per_share=calculate_fill("BUY", price, 1, costs).total_execution_cost,
            exit_cost_per_share=calculate_fill("SELL", stop, 1, costs).total_execution_cost))
    cash = D(p["starting_capital"])
    book = assess_portfolio_capital(cash=cash, equity=cash, positions=[],
                                    candidates=candidates, limits=limits)
    require(not book["existing_limit_breach"] and len(book["decisions"]) == len(candidates),
            "Capital assessment failed")
    commands = []
    for c, row in zip(candidates, book["decisions"]):
        require(row["symbol"] == c.symbol and row["status"] == "RESEARCH_ALLOCATION"
                and row["shares"] > 0 and row["execution_authorized"] is False, "Allocation rejected")
        key = "G" + c.symbol
        args = dict(order_id=key, client_order_id="C"+key, symbol=c.symbol, side="BUY",
                    quantity=row["shares"], order_type="MARKET", event_id="NEW"+key,
                    acceptance_event_id="ACK"+key, timestamp=entry["opens_at"], approved=True,
                    sector=c.sector, entry_ceiling=str(c.entry), stop=str(c.stop))
        commands.append(dict(request_id="REQ"+key, mode=MODE, operation="submit_order", arguments=args))
    # Base journal supports purchase costs exactly. No sale or fill in G.
    setup = dict(initial_cash=str(cash), limits=limits, as_of=signals["decision_at"],
                 o9_cap=int(cash * limits.max_exposure_pct / 100), fixture_mode=True,
                 cost_config=ExecutionCostConfig(buy_slippage_bps=costs.buy_slippage_bps,
                                                sell_slippage_bps=costs.sell_slippage_bps))
    return setup, commands, book


def gateway(journal, profile):
    return SyntheticPaperGateway(journal=journal, authorization_policy=profile["authorization_policy"],
                                 fixture_mode=True)


def reserve(config, evidence, path, *, fixture_mode=False):
    profile = offline_profile(fixture_mode=fixture_mode)
    setup, commands, book = prepare(config, evidence)
    journal = SyntheticPaperJournal.create(path, **setup)
    gw = gateway(journal, profile)
    initial = journal.recover()
    policy = initial["snapshot"]["safety"]["policy_fingerprint"]
    head = initial["journal_head"]
    for i, command in enumerate(commands, 1):
        receipt = gw.dispatch(command, expected_head=head)["result"]
        require(receipt["status"] == "COMMITTED" and receipt["sequence"] == i, "Commit mismatch")
        state = journal.recover()
        require(state["command_count"] == i, "Unexpected command count")
        head = state["journal_head"]
    reopened = SyntheticPaperJournal(path, fixture_mode=True)
    response = gateway(reopened, profile).dispatch(
        dict(mode=MODE, request_id="GREC", operation="recover", arguments={}), expected_head=head)
    require(response["result"] == state, "Restart mismatch")
    report = review_offline_snapshot(profile=profile, expected_head=head, expected_policy=policy,
                                     response=response, fixture_mode=True)
    m = report["metrics"]
    require(report["status"] == "SYNTHETIC_RECONCILED" and m["pending_order_count"] == len(commands)
            and m["open_position_count"] == 0 and D(m["cash"]) == D(setup["initial_cash"])
            and D(m["available_cash"]) == book["remaining_cash"]
            and D(m["reserved_cash"]) == sum(r["reserved_cash"] for r in book["decisions"]),
            "Reservation mismatch")
    return response, report, book
