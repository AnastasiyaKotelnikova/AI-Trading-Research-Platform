"""Fixed offline cycle. No external orders, mutable account inputs or reinvestment."""
from decimal import Decimal as D
from datetime import datetime, timedelta

from app import research_o9_g as g
from app.research_fidelity_execution_costs import sell_assessment
from app.research_paper_ledger import build_paper_ledger
from app.research_trade_execution import Bar, evaluate_session_exit


def _after(at, ticks=1):
    # Logical event ordering only, not an assumed real-world latency.
    return (datetime.fromisoformat(at) + timedelta(microseconds=ticks)).isoformat()


def _bar(symbol, day, n):
    # Fictional daily OHLC. Prices are independent of the scanner history.
    if symbol == "SIMA" and n == 1:
        return Bar(day, 41, 46, 40, 45)
    if symbol == "SIMB" and n in (1, 2):
        return Bar(day, 66.5, 68, 66, 67) if n == 1 else Bar(day, 62, 63, 61, 62)
    if symbol == "SIMC" and 1 <= n <= 10:
        return Bar(day, 27.5 if n == 1 else 28, 29, 27, 28.5 if n == 10 else 28)
    raise ValueError("Missing synthetic bar")


def _exit(bar, entry, n, policy):
    event = evaluate_session_exit(bar, float(entry), n, hold_sessions=policy["holding_sessions"],
                                  stop_pct=policy["stop_pct"], target_pct=policy["target_pct"])
    if event is None:
        return None
    reason = event["outcome"]
    # Preserve exact decimal thresholds after the existing float evaluator picks the exit.
    if reason in ("STOP", "AMBIGUOUS_STOP_FIRST"):
        price = entry * (1 - D(policy["stop_pct"]) / 100)
    elif reason == "TARGET":
        price = entry * (1 + D(policy["target_pct"]) / 100)
    else:
        price = D(str(event["exit_price"]))
    g.require(abs(price - D(str(event["exit_price"]))) < D("1e-10"), "Exit price drift")
    return reason, price


def _net(ledger):
    """Reprice the journal independently. One fill per sell order in this fixture."""
    cash = D(ledger["initial_cash"])
    fees = D(0)
    sold = set()
    rows = []
    for row in ledger["transactions"]:
        is_sale = row["side"] == "SELL"
        g.require(row["side"] in ("BUY", "SELL") and (is_sale or not sold),
                  "No purchases after exits")
        notional = D(row["execution_price"]) * row["quantity"]
        fee = D(0)
        if is_sale:
            g.require(row["order_id"] not in sold and row["position_quantity_after"] == 0,
                      "Expected a single complete sale")
            sold.add(row["order_id"])
            fee = sell_assessment(notional)
        g.require(D(row["commission"]) == 0 and
                  D(row["cash_flow"]) == (notional if is_sale else -notional), "Unexpected journal fee")
        fees += fee
        cash += D(row["cash_flow"]) - fee
        g.require(cash == D(row["cash_after"]) - fees and cash >= 0, "Cash divergence")
        rows.append(dict(order_id=row["order_id"], symbol=row["symbol"], side=row["side"],
                         quantity=row["quantity"], timestamp=row["timestamp"],
                         price=row["execution_price"], assessment=str(fee), net_cash_after=str(cash),
                         net_realized=str(D(row["realized_pnl"]) - fee)))
    realized = D(ledger["realized_pnl"]) - fees
    equity = cash + D(ledger["market_value"])
    g.require(cash == D(ledger["cash"]) - fees and equity == D(ledger["equity"]) - fees and
              equity == D(ledger["initial_cash"]) + realized + D(ledger["unrealized_pnl"]) and
              realized == sum(D(x["net_realized"]) for x in rows), "Net reconciliation failed")
    return dict(cash=str(cash), equity=str(equity), realized_pnl=str(realized),
                unrealized_pnl=ledger["unrealized_pnl"], sell_assessment=str(fees),
                slippage=ledger["slippage_total"], open_positions=ledger["open_position_count"],
                transactions=rows)


def _day(snapshot, close, marks, costs):
    execution = snapshot["execution"]
    for attempt in execution["attempts"]:
        g.require(attempt["status"] == "FILL_APPLIED", "Missing fixture fill")
        fill = g.calculate_fill(attempt["side"], D(attempt["reference_price"]),
                                attempt["filled_quantity"], costs)
        g.require(fill.execution_price == D(attempt["execution_price"]) and
                  fill.cash_flow == D(attempt["cash_flow"]) - fill.sell_side_assessment,
                  "Fidelity execution mismatch")
    ledger = build_paper_ledger(execution_report=execution, initial_cash=snapshot["ledger"]["initial_cash"],
                                marks={s: dict(price=str(v), timestamp=close) for s, v in marks.items()},
                                as_of=close, fixture_mode=True)
    g.require(ledger["transactions"] == snapshot["ledger"]["transactions"], "History drift")
    return _net(ledger)


def cycle(config, evidence, path, *, fixture_mode=False):
    profile = g.offline_profile(fixture_mode=fixture_mode)
    initial, anchor, _ = g.reserve(config, evidence, path, fixture_mode=True)
    journal = g.SyntheticPaperJournal(path, fixture_mode=True)
    gw = g.gateway(journal, profile)
    head, count = anchor["journal_head"], anchor["command_count"]

    def send(key, operation, **args):
        nonlocal head, count
        request = dict(request_id=key, mode=g.MODE, operation=operation, arguments=args)
        receipt = gw.dispatch(request, expected_head=head)["result"]
        count += 1
        state = journal.recover()
        g.require(receipt["status"] == "COMMITTED" and receipt["sequence"] == count
                  and state["command_count"] == count, "Unexpected journal sequence")
        head = state["journal_head"]
        return state["snapshot"]

    return _finish(config, evidence, path, profile, initial, anchor, send,
                   lambda: (head, count))


def _finish(config, evidence, path, profile, initial, anchor, send, checkpoint):
    """Shared deterministic calculations for fresh and resumed fixture runs."""
    policy, fee = config["desk_policy"]
    costs = g.scenario_costs(fee["primary_slippage_bps_per_side"])
    schedule = config["verified_synthetic_calendar"]["schedule"][50:50+policy["holding_sessions"]]
    def execute(oid, symbol, qty, price, at):
        at = _after(at)
        return send("F"+oid, "execute", order_id=oid, symbol=symbol, reference_price=str(price),
                    available_quantity=qty, timestamp=at, observation_id="OBS"+oid,
                    attempt_id="ATT"+oid, fill_id="FILL"+oid, event_id="EV"+oid)

    start = schedule[0]["opens_at"]
    active = {}
    orders = initial["result"]["snapshot"]["order_book"]["orders"]
    g.require([(o["symbol"], o["quantity"], o["status"]) for o in orders] ==
              [("SIMA", 32, "ACCEPTED"), ("SIMB", 20, "ACCEPTED"), ("SIMC", 48, "ACCEPTED")],
              "Unexpected O9-G fixture")
    for order in orders:
        s, oid = order["symbol"], order["order_id"]
        price = D(str(_bar(s, schedule[0]["session"], 1).open))
        g.require(price == D(initial["result"]["snapshot"]["order_metadata"][oid]["entry_ceiling"]),
                  "Entry open mismatch")
        qty = min(order["quantity"], 30) if s == "SIMC" else order["quantity"]
        snapshot = execute(oid, s, qty, price, start)
        if qty < order["quantity"]:
            snapshot = send("CANCEL"+oid, "cancel_order", order_id=oid,
                            timestamp=_after(start, 2), event_id="CAN"+oid)
        active[s] = (price, qty)
    g.require(not snapshot["reservations"] and len(active) == 3, "Unreleased entry reservation")
    entry = _day(snapshot, _after(start, 2), {s: a[0] for s, a in active.items()}, costs)
    history, exits = [], []
    for n, session in enumerate(schedule, 1):
        close = session["closes_at"]
        marks, pending = {}, []
        for s, (price, qty) in active.items():
            bar = _bar(s, session["session"], n)
            event = _exit(bar, price, n, policy)
            if event is None:
                marks[s] = bar.close
                continue
            why, ref = event
            at = session["opens_at"] if why.endswith("_GAP") else close
            pending.append((at, s, qty, why, ref))
        for at, s, qty, why, ref in sorted(pending):
            oid = "H"+s
            send("REQ"+oid, "submit_order", order_id=oid, client_order_id="C"+oid,
                 symbol=s, side="SELL", quantity=qty, order_type="MARKET", approved=True,
                 event_id="NEW"+oid, acceptance_event_id="ACK"+oid, timestamp=at)
            snapshot = execute(oid, s, qty, ref, at)
            exits.append(dict(symbol=s, reason=why, session=n, timestamp=at, reference=str(ref)))
            del active[s]
        cutoff = _after(close)
        net = _day(snapshot, cutoff, marks, costs)
        history.append(dict(session=session["session"], **{k:v for k,v in net.items() if k != "transactions"}))

    head, count = checkpoint()
    reopened = g.SyntheticPaperJournal(path, fixture_mode=True)
    response = g.gateway(reopened, profile).dispatch(
        dict(mode=g.MODE, operation="recover", request_id="HREC", arguments={}), expected_head=head)
    review = g.review_offline_snapshot(profile=profile, expected_policy=anchor["policy"],
                                      expected_head=head, response=response, fixture_mode=True)
    final = response["result"]["snapshot"]
    g.require(not active and not final["reservations"] and review["status"] == "SYNTHETIC_RECONCILED"
              and review["command_count"] == count and review["metrics"]["pending_order_count"] == 0
              and final == snapshot and _day(final, cutoff, {}, costs) == net, "Restart mismatch")
    report = dict(status="SYNTHETIC_CYCLE_RECONCILED", fixture_mode=True, research_only=True,
                  scanner=evidence["scanner"]["input_fingerprint"], entry=entry, daily=history,
                  exits=exits, net=net, gateway_before_sell_assessment=response,
                  journal_head=head, command_count=count, operational_authorization=False,
                  economic_acceptance=False, observation_clock_started=False, broker_connected=False,
                  paper_trading_authorized=False, live_trading_authorized=False)
    report["report_fingerprint"] = g.digest(report)
    return report
