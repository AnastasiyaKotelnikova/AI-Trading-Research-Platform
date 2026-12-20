from pathlib import Path
from tempfile import TemporaryDirectory
from decimal import Decimal
import sqlite3
import unittest

from app.position_sizing import CapitalProtectionLimits
from app.research_execution_costs import ExecutionCostConfig
from app.research_paper_gateway import SyntheticPaperGateway, MODE, closed_policy
from app.research_paper_persistence import SyntheticPaperJournal
from app.research_paper_orders import _fingerprint
from app.research_o9_offline import offline_profile, review_offline_snapshot


def stamp(minute):
    return f"2027-01-04T14:{minute:02d}:00Z"


class OfflineSafety(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "o9.synthetic.sqlite3"
        self.profile = offline_profile(fixture_mode=True)
        self.j = self.create(self.path, 1000)
        self.connect_fixture()
        self.policy = self.j.recover()["snapshot"]["safety"]["policy_fingerprint"]
        self.head = self.j.recover()["journal_head"]

    def create(self, path, cap):
        limits = CapitalProtectionLimits(max_positions=5, max_position_pct=100,
            max_trade_risk_pct=100, max_portfolio_risk_pct=100,
            max_exposure_pct=100, max_sector_pct=100)
        costs = ExecutionCostConfig(buy_slippage_bps=10, sell_slippage_bps=10,
                                    commission_per_share="0.01")
        return SyntheticPaperJournal.create(path, initial_cash="7000", limits=limits,
            cost_config=costs, as_of=stamp(30), o9_cap=cap, fixture_mode=True)

    def connect_fixture(self):
        self.gateway = SyntheticPaperGateway(journal=self.j,
            authorization_policy=self.profile["authorization_policy"], fixture_mode=True)

    def restart(self):
        self.j = SyntheticPaperJournal(self.path, fixture_mode=True)
        self.connect_fixture()

    def request(self, op, key, args):
        return dict(request_id=key, mode=MODE, operation=op, arguments=args)

    def send(self, op, key, **args):
        result = self.gateway.dispatch(self.request(op,key,args), expected_head=self.head)
        self.head = self.j.recover()["journal_head"]
        return result["result"]

    def buy(self, qty=10, suffix="1"):
        return self.send("submit_order","BUY"+suffix,order_id="O"+suffix,
            client_order_id="C"+suffix, symbol="FIXTURE", side="BUY", quantity=qty,
            order_type="MARKET", event_id="CREATE"+suffix, acceptance_event_id="ACCEPT"+suffix,
            timestamp=stamp(31), approved=True, sector="TECH", entry_ceiling="100", stop="95")

    def fill(self, qty=10):
        return self.send("execute","FILLBUY1",order_id="O1",observation_id="OBS1",
            symbol="FIXTURE",reference_price="100",available_quantity=qty,
            timestamp=stamp(32),attempt_id="ATT1",fill_id="FILL1",event_id="EXEC1")

    def halt(self, minute=31):
        return self.send("halt_new_exposure","HALT",timestamp=stamp(minute),reason="FIXTURE_STOP")

    def report(self, **kw):
        args = dict(profile=self.profile,expected_policy=self.policy,expected_head=self.head,
            response=self.gateway.dispatch(self.request("recover","REC",{}),expected_head=self.head),
            fixture_mode=True)
        return review_offline_snapshot(**dict(args,**kw))

    def test_profile_closed(self):
        self.assertTrue(self.profile["authorization_policy"])
        self.assertTrue(all(v is False for v in self.profile["authorization_policy"].values()))
        self.assertIsNone(self.profile["broker"])

    def test_nonfixture(self):
        with self.assertRaises(PermissionError):
            self.report(fixture_mode=1)

    def test_profile_injection(self):
        with self.assertRaises(PermissionError):
            self.report(profile=dict(self.profile,endpoint="FORBIDDEN"))

    def test_numeric_permission(self):
        with self.assertRaises(PermissionError):
            self.report(profile=dict(self.profile,network_allowed=0))

    def test_missing_head(self):
        with self.assertRaisesRegex(ValueError,"journal head"):
            self.j.apply(command_id="H",command="halt_new_exposure",
                         arguments=dict(timestamp=stamp(31),reason="STOP"))
        self.assertEqual(self.j.recover()["journal_head"],self.head)

    def test_stale_writer(self):
        old = self.head
        self.buy()
        with self.assertRaisesRegex(ValueError,"journal head"):
            self.gateway.dispatch(self.request("cancel_order","C",dict(order_id="O1",
                event_id="CANCEL",timestamp=stamp(33))),expected_head=old)
        self.assertEqual(self.report()["command_count"],1)

    def test_recovery_pin(self):
        old = self.head
        self.buy()
        with self.assertRaises(ValueError):
            self.gateway.dispatch(self.request("recover","REC",{}),expected_head=old)

    def test_duplicate(self):
        self.buy()
        before = self.head
        self.assertEqual(self.buy()["status"],"ALREADY_COMMITTED")
        self.assertEqual(self.head,before)

    def test_cap_replay(self):
        self.buy()
        self.restart()
        self.assertEqual(Decimal(self.report()["capital_cap"]),1000)

    def test_excess(self):
        with self.assertRaisesRegex(ValueError,"HARD_EXPOSURE_LIMIT"):
            self.buy(11)
        self.assertEqual(self.report()["command_count"],0)

    def test_pending_cap(self):
        self.buy(6)
        before = self.head
        with self.assertRaisesRegex(ValueError,"HARD_EXPOSURE_LIMIT"):
            self.send("submit_order","BUY2",order_id="O2",client_order_id="C2",
                      symbol="SECOND",side="BUY",quantity=5,order_type="MARKET",
                      event_id="CREATE2",acceptance_event_id="ACCEPT2",timestamp=stamp(32),
                      approved=True,sector="TECH",entry_ceiling="100",stop="95")
        self.assertEqual(self.j.recover()["journal_head"],before)
        self.assertEqual(self.report()["command_count"],1)

    def test_invalid_cap(self):
        for cap in (False,True,0,-1,1.5):
            with self.subTest(cap=cap), self.assertRaises(ValueError):
                self.create(self.path.with_name("bad.synthetic.sqlite3"),cap)

    def test_restart_stop(self):
        self.halt()
        self.restart()
        self.assertEqual(self.report()["status"],"HALTED")
        with self.assertRaisesRegex(PermissionError,"EMERGENCY_HALT"):
            self.buy()

    def test_pending_fill_stop(self):
        self.buy()
        self.halt()
        self.restart()
        with self.assertRaisesRegex(PermissionError,"EMERGENCY_HALT"):
            self.fill()
        self.assertEqual(self.report()["command_count"],2)

    def test_cancel_during_stop(self):
        self.buy()
        self.halt()
        self.send("cancel_order","CANCEL",order_id="O1",event_id="CAN1",timestamp=stamp(33))
        self.restart()
        report = self.report()
        self.assertEqual(report["status"],"HALTED")
        self.assertEqual(Decimal(report["metrics"]["reserved_cash"]),0)

    def test_stop_schema(self):
        with self.assertRaises(ValueError):
            self.send("halt_new_exposure","BAD",timestamp=stamp(31),reason="STOP",reset=True)

    def test_monitor(self):
        self.buy()
        self.fill(4)
        self.restart()
        data = self.report()["metrics"]
        self.assertEqual(data["open_position_count"],1)
        self.assertGreater(Decimal(data["reserved_cash"]),0)
        self.assertEqual(Decimal(data["cash"]), Decimal(data["reserved_cash"])+Decimal(data["available_cash"]))

    def test_truncated_tail(self):
        self.buy()
        self.halt()
        db = sqlite3.connect(self.path)
        try:
            with db:
                db.execute("DELETE FROM journal WHERE sequence=2")
        finally:
            db.close()
        with self.assertRaisesRegex(ValueError,"recovery head"):
            self.report()

    def test_policy_pin(self):
        with self.assertRaisesRegex(ValueError,"anchor"):
            self.report(expected_policy="0"*64)

    def test_monitor_integrity(self):
        r = self.report()
        self.restart()
        self.assertEqual(r,self.report())
        self.assertEqual(r.pop("report_fingerprint"), _fingerprint(r))

    def test_no_launch(self):
        for state in ("SYNTHETIC_RECONCILED","HALTED"):
            r = self.report()
            self.assertEqual(r["status"],state)
            self.assertEqual(r["operational_decision"],"BLOCKED")
            for k in ("operational_authorization","paper_trading_authorized",
                      "live_trading_authorized","broker_connected","immutable_audit_verified"):
                self.assertIs(r[k],False)
            if state != "HALTED":
                self.halt()

    def test_exit_while_halted(self):
        self.buy()
        self.fill()
        self.halt(33)
        self.restart()
        self.send("submit_order","SELL1",order_id="S1",client_order_id="CS1",
            symbol="FIXTURE",side="SELL",quantity=10,order_type="MARKET",event_id="CREATES1",
            acceptance_event_id="ACCEPTS1",timestamp=stamp(34),approved=True)
        self.send("execute","FILLSELL1",order_id="S1",observation_id="OBSSELL1",
            symbol="FIXTURE",reference_price="110",available_quantity=10,
            timestamp=stamp(35),attempt_id="ATTSELL1",fill_id="FILLSELL1",event_id="EXECSELL1")
        self.restart()
        r = self.report()
        self.assertEqual(r["status"],"HALTED")
        self.assertEqual(r["metrics"]["open_position_count"],0)

    def test_uncapped_compatibility(self):
        old = self.create(self.path.with_name("legacy.synthetic.sqlite3"),None)
        gateway = SyntheticPaperGateway(journal=old,authorization_policy=closed_policy(),fixture_mode=True)
        r = gateway.dispatch(self.request("recover","OLD",{}))
        state = r["result"]
        self.assertIsNone(state["snapshot"]["safety"]["max_exposure_amount"])
        with self.assertRaisesRegex(ValueError,"Bounded fixture"):
            self.report(response=r, expected_head=state["journal_head"],
                        expected_policy=state["snapshot"]["safety"]["policy_fingerprint"])

    def test_no_reset(self):
        self.halt()
        with self.assertRaises(PermissionError):
            self.send("resume","RESET")
        self.assertEqual(self.report()["status"],"HALTED")

    def test_stale_halt_rollback(self):
        old = self.head
        self.halt()
        with self.assertRaisesRegex(ValueError,"journal head"):
            self.gateway.dispatch(self.request("halt_new_exposure","OTHER",
                dict(timestamp=stamp(32),reason="STOP")),expected_head=old)
        self.assertEqual(self.report()["status"],"HALTED")
