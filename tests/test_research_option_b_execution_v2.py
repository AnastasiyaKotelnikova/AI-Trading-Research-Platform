"""Isolated orchestration tests. No native store or market access."""
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import patch

from app import research_option_b_execution_v2 as m
from app import research_option_b_history_v2 as history
from app import research_option_b_evidence_v2 as evidence

fp = m.protocol_fingerprint


class ExecutionTests(TestCase):
    def setUp(self):
        def stub(module, name, **kwargs):
            p = patch.object(module, name, **kwargs)
            self.addCleanup(p.stop)
            return p.start()

        def timestamp(day, hour):
            return datetime.fromisoformat(day).replace(hour=hour, tzinfo=timezone.utc)

        dates = [(date(2035, 1, 1) + timedelta(days=i)).isoformat() for i in range(170)]
        warm, sessions = dates[:50], dates[50:]
        self.day = day = sessions[0]
        self.sessions = sessions
        self.parent = dict(evaluation_sessions=sessions, warmup_sessions=warm,
                           synthetic_only=True, calendar='c'*64, snapshot='d'*64,
                           parent_binding='parent', cost_scenarios=list(m.COST_SCENARIOS),
                           random_seeds=list(m.RANDOM_SEEDS), **dict.fromkeys(m.FLAGS, False))
        self.labels = {day: {}}
        observations = {}
        securities = []
        for key, hour in [('A', 20), ('B', 21)]:
            securities.append(NS(security_id=key, ticker=key*3))
            observations[key] = [NS(session=date.fromisoformat(d), security_id=key,
                                    raw_close=10, available_at=timestamp(d, hour))
                                 for d in dates[1:51]]
            self.labels[day][key] = {d: dict(independent=True, holdout=False)
                                     for d in dates[1:51]}
        self.request = dict(signal_session=date.fromisoformat(day), securities=securities,
                            observations_by_security=observations, decision_at=timestamp(day, 22))
        self.records = [dict(payload=dict(session=d, status='MISSING', missing_reason='fixture'))
                        for d in sessions]
        self.records[0]['payload'].update(status='CAPTURED',
            corporate_action_status='FIXTURE_NO_ACTIONS_DECLARED',
            candidates=[dict(symbol='AAA', approved=True, rank=1)])
        head = dict(head_fingerprint='e'*64)
        replay = dict(snapshot={}, records=self.records, signal_requests={day: self.request},
                      supplied_head_anchor_checked=True, supplied_snapshot_anchor_checked=True,
                      replay_manifest=head, replay_fingerprint=fp(head))
        self.args = dict(binding_result=dict(manifest=self.parent, snapshot={}),
            candidate=dict(o7_evaluation=sessions), candidate_pin='1'*64, binding={},
            binding_pin='2'*64, consumers_pin='3'*64, root=None,
            consumers=dict(option_b_candidate_calendar=dict(sessions=sessions,
                           calendar_fingerprint='c'*64)), capture_path=None,
            expected_calendar_fingerprint='c'*64, expected_binding_fingerprint='a'*64,
            expected_fee_configuration_fingerprint=m.FEE, declarations=self.labels,
            expected_history_fingerprint=fp(self.labels), expected_snapshot_fingerprint='d'*64,
            expected_head_fingerprint='e'*64, expected_fixture_input_fingerprint='f'*64,
            bars={}, market_prices={}, market_actions=(), market_action_status=m.ACTION_STATUS,
            price_basis=m.PRICE_BASIS, market_price_basis=m.PRICE_BASIS, fixture_mode=True)
        stub(evidence, 'verify')
        stub(evidence, 'replay_research_evidence', return_value=replay)
        stub(history, 'verify')
        calendar = NS(session_close=lambda d: NS(to_pydatetime=lambda: timestamp(d, 19)),
                      session_open=lambda d: NS(to_pydatetime=lambda: timestamp(d, 12)),
                      next_session=lambda d: sessions[1])
        stub(history, 'xcals', new=NS(get_calendar=lambda _: calendar))
        stub(m, 'verify_fee_configuration', return_value=dict(
             parent_binding_fingerprint='parent', fee_policy='fixture'))
        stub(m, 'fixture_input_fingerprint', return_value='f'*64)
        stub(m, 'load_configuration_records', return_value={
             'O6-A': dict(portfolio=dict(starting_capital=1000))})
        stub(m, 'verify_configuration_records')
        stub(m, '_prepare_benchmarks', return_value=dict(
            random_seed=m.PRIMARY_RANDOM_SEED, common_symbols=['AAA', 'BBB'], sectors={},
            heads={}, chains=dict(LIQUIDITY_RANKING=self.records, RANDOM_SELECTION=self.records)))
        stub(m, '_complete_bar_panel', return_value={})
        stub(m, '_market_prices', return_value=dict(SPY={}, QQQ={}))
        stub(m, '_verify_signal_prices', return_value=0)
        stub(m, 'market_reference', return_value=m._cash_reference(sessions, 1000))
        self.runner = stub(m, 'run_option_b_portfolio', side_effect=self.portfolio)

    def portfolio(self, **kw):
        self.assertTrue(kw['fixture_mode'])
        self.assertIs(kw['binding_result'], self.args['binding_result'])
        self.assertEqual(kw['expected_fee_configuration_fingerprint'], m.FEE)
        self.assertEqual(kw['expected_calendar_fingerprint'], 'c'*64)
        rows = kw['historical_declarations'][self.day]['rows']
        self.assertEqual(len(rows), 50)
        self.assertTrue(all(row['available_at'].endswith('T21:00:00+00:00') for row in rows))
        summary = dict(binding_fingerprint='a'*64, calendar_fingerprint='c'*64,
                       slippage_bps=kw['slippage_bps'], operational_authorization=False,
                       history_fingerprints={self.day: fp(rows)})
        engine = dict(status='COMPLETE', open_positions=[], completed=[], forced_exit_count=0,
                      final_equity=1000, equity_curve=m._cash_reference(self.sessions, 1000)['equity_curve'])
        return dict(summary=summary, summary_fingerprint=fp(summary),
                    execution=dict(execution_complete=True, engine_result=engine,
                                   capture_coverage=dict(interim_coverage_met=False,
                                                         final_coverage_met=False)))

    def test_scenarios(self):
        out = m.run_bound_execution(**self.args)
        self.assertEqual(self.runner.call_count, 88)
        self.assertEqual(set(out['scenarios']), {'5', '10', '25', '50'})
        for scenario in out['scenarios'].values():
            self.assertEqual(set(scenario['equity_curves']), {
                'MOMENTUM', 'LIQUIDITY_RANKING', 'RANDOM_SELECTION', 'CASH', 'SPY', 'QQQ'})
            self.assertEqual(scenario['random_ensemble']['seed_count'], 20)
        for key in ('coverage_requirements_met', 'observation_clock_started',
                    'operational_authorization', 'economic_assessment_complete'):
            self.assertIs(out[key], False)
        self.assertEqual(out['manifest_fingerprint'], fp(out['manifest']))
        self.assertEqual(out.pop('result_fingerprint'), fp(out))

    def reject(self, message):
        with self.assertRaisesRegex(ValueError, message):
            m.run_bound_execution(**self.args)
        self.runner.assert_not_called()

    def test_gate(self):
        self.args['fixture_mode'] = 1
        with self.assertRaises(PermissionError):
            m.run_bound_execution(**self.args)

    def test_calendar(self):
        self.args['expected_calendar_fingerprint'] = '0'*64
        self.reject('configuration mismatch')

    def test_inputs(self):
        self.args['expected_fixture_input_fingerprint'] = '0'*64
        self.reject('input fingerprint')

    def test_head(self):
        self.args['expected_head_fingerprint'] = '0'*64
        self.reject('replay mismatch')

    def test_incomplete_inventory(self):
        self.records.pop()
        self.reject('inventory required')

    def test_actions(self):
        self.records[0]['payload']['corporate_action_status'] = 'FIXTURE_ACTIONS_RECORDED'
        self.reject('corporate-action declaration')

    def test_unknown_symbol(self):
        self.records[0]['payload']['candidates'][0]['symbol'] = 'ZZZ'
        self.reject('without reviewed history')

    def test_duplicate_ticker(self):
        self.request['securities'][1].ticker = 'AAA'
        self.reject('Ambiguous security')

    def test_second_security_holdout(self):
        self.labels[self.day]['B'][self.day]['holdout'] = True
        self.args['expected_history_fingerprint'] = fp(self.labels)
        self.reject('Ineligible declaration')

    def test_late_second_security(self):
        self.request['observations_by_security']['B'][-1].available_at += timedelta(hours=2)
        self.reject('Invalid availability')

    def test_unauthorized(self):
        self.parent['operational_authorization'] = True
        self.reject('configuration mismatch')

    def test_unliquidated(self):
        def incomplete(**kw):
            output = self.portfolio(**kw)
            output['execution']['engine_result']['open_positions'] = ['AAA']
            return output
        self.runner.side_effect = incomplete
        with self.assertRaisesRegex(ValueError, 'Unliquidated'):
            m.run_bound_execution(**self.args)
