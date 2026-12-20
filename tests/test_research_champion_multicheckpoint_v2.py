'''O8-D extended synthetic checkpoint acceptance.'''

from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
import json
import unittest

from tests import test_research_champion_policy as prior

from app.research_champion_design import review_design
from app.research_champion_design_v2 import frozen_window_binding
from app.research_champion_policy_v2 import review_policy_v2, fp

P = json.loads(
    (Path(__file__).resolve().parents[1] /
     "docs/O8_D_VALIDATION_POLICY_V2.json")
    .read_text(encoding="utf-8")
)


class TestMultiCheckpointV2(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        prior.Integrated.setUpClass()
        cls.template = deepcopy(prior.Integrated.fixture)

        cls.schedule = list(
            cls.template["design"]["plan"]["schedule"]
        )

        day = date.fromisoformat(cls.schedule[-1])

        while len(cls.schedule) < 480:
            day += timedelta(days=1)

            if day.weekday() < 5:
                cls.schedule.append(day.isoformat())

    def bundle(self, n, effect=.0002):
        b = deepcopy(self.template)

        design = b["design"]
        base = design["baseline"]
        plan = design["plan"]
        packet = b["packet"]
        evidence = b["evidence"]

        days = self.schedule[:n]

        base["evaluation"]["end"] = days[-1]
        base["evaluation"]["extended_sessions"] = n

        plan["baseline"] = fp(base)
        plan["schedule"] = days

        ids = ["ID%02d" % i for i in range(10)]

        for key in (
            "opportunities",
            "champion_opportunities"
        ):
            template = deepcopy(plan[key][0])

            plan[key] = [
                dict(template, session=d,
                     security_ids=ids.copy())
                for d in days
            ]

        design["expected_baseline"] = fp(base)
        design["expected_plan"] = fp(plan)

        design_id = review_design(
            **design, fixture_mode=True
        )["report_fingerprint"]

        packet["design"] = design_id
        evidence["design_report"] = design_id

        b["sessions"] = []
        b["history_bars"] = []
        packet["sessions"] = []
        packet["scores"] = []
        evidence["signals"] = []

        for arm in ("baseline", "champion"):
            evidence[arm]["returns"] = []

        closes = []

        for i, d in enumerate(days):
            b["sessions"].append(dict(
                session=d,
                captured=True,
                reason=None,
                baseline=.1,
                champion=.125
            ))

            clock = dict(
                session=d,
                close_at=d+"T21:00:00Z",
                decision_at=d+"T21:02:00Z"
            )

            packet["sessions"].append(clock)
            candidates = []

            for j, k in enumerate(ids):
                score = dict(
                    security_id=k,
                    probability=j/10,
                    scored_at=d+"T21:01:00Z"
                )

                packet["scores"].append(dict(
                    score, session=d, reason=None
                ))

                candidates.append(dict(
                    score, symbol=k, momentum_20=.1
                ))

                b["history_bars"].append(dict(
                    session=d,
                    security_id=k,
                    bars=252
                ))

                if i < n:
                    closes.append(dict(
                        session=d,
                        security_id=k,
                        reason=None,
                        close=100*1.01**i if j<5 else 100
                    ))

            evidence["signals"].append(dict(
                clock, candidates=candidates
            ))

            for arm in ("baseline", "champion"):
                delta = (
                    effect + (.001 if i%12 < 6 else -.001)
                    if arm == "champion" else 0
                )

                evidence[arm]["returns"].append(dict(
                    session=d,
                    order=sorted(
                        ids, reverse=arm=="champion"
                    ),
                    net_fraction=delta
                ))

        b["outcomes"] = dict(
            packet=fp(packet),
            closes=closes
        )

        return b

    def evaluate(self, bundles, **changes):
        args = dict(
            policy=P,
            schedule=self.schedule,
            expected_schedule=fp(self.schedule),
            bundles=bundles,
            expected_bundles=fp(bundles),
            fixture_mode=True
        )

        return review_policy_v2(
            **dict(args, **changes)
        )

    def sequence(self):
        return [
            self.bundle(n)
            for n in (120, 240, 480)
        ]

    def test_frozen_binding_consistency(self):
        fingerprints = [
            frozen_window_binding(
                bundle=b,
                schedule=self.schedule
            )
            for b in self.sequence()
        ]

        self.assertEqual(len(set(fingerprints)), 1)

    def test_initial_continue(self):
        r = self.evaluate([self.bundle(120)])

        self.assertEqual(
            r["fixture_decision"], "CONTINUE",
            r["reasons"]
        )

    def test_second_checkpoint(self):
        r = self.evaluate([
            self.bundle(120),
            self.bundle(240)
        ])

        self.assertEqual(
            r["fixture_decision"], "CONTINUE",
            r["reasons"]
        )

        self.assertEqual(
            [x["checkpoint"]
             for x in r["checkpoint_history"]],
            [120, 240]
        )

    def test_final_inconclusive(self):
        r = self.evaluate(self.sequence())

        self.assertEqual(
            r["fixture_decision"], "INCONCLUSIVE",
            r["reasons"]
        )

        self.assertEqual(
            [x["checkpoint"]
             for x in r["checkpoint_history"]],
            [120, 240, 480]
        )

    def test_skip_initial_checkpoint(self):
        r = self.evaluate([self.bundle(240)])

        self.assertEqual(
            r["fixture_decision"], "BLOCKED"
        )

    def test_skip_middle_checkpoint(self):
        r = self.evaluate([
            self.bundle(120),
            self.bundle(480)
        ])

        self.assertEqual(
            r["fixture_decision"], "BLOCKED"
        )

    def test_prior_return_substitution(self):
        bundles = self.sequence()[:2]

        bundles[1]["evidence"]["champion"]["returns"][0][
            "net_fraction"
        ] += .0001

        r = self.evaluate(bundles)

        self.assertEqual(
            r["fixture_decision"], "BLOCKED"
        )

    def test_prior_outcome_substitution(self):
        bundles = self.sequence()[:2]

        bundles[1]["outcomes"]["closes"][0]["close"] += 1

        r = self.evaluate(bundles)

        self.assertEqual(
            r["fixture_decision"], "BLOCKED"
        )

    def test_frozen_configuration_change(self):
        first, second = self.sequence()[:2]

        second["design"]["baseline"]["hypothesis"] += " changed"

        self.assertNotEqual(
            frozen_window_binding(
                bundle=first,
                schedule=self.schedule
            ),
            frozen_window_binding(
                bundle=second,
                schedule=self.schedule
            )
        )

        self.assertEqual(
            self.evaluate([first, second])[
                "fixture_decision"
            ],
            "BLOCKED"
        )

    def test_terminal_acceptance(self):
        first = self.bundle(120, effect=.002)
        second = self.bundle(240, effect=.002)

        self.assertEqual(
            self.evaluate([first])["fixture_decision"],
            "ACCEPT"
        )

        self.assertEqual(
            self.evaluate([first, second])[
                "fixture_decision"
            ],
            "BLOCKED"
        )

    def test_terminal_rejection(self):
        first = self.bundle(120, effect=-.001)
        second = self.bundle(240, effect=-.001)

        self.assertEqual(
            self.evaluate([first])["fixture_decision"],
            "REJECT"
        )

        self.assertEqual(
            self.evaluate([first, second])[
                "fixture_decision"
            ],
            "BLOCKED"
        )

    def test_invalid_critical_evidence(self):
        bundles = self.sequence()[:2]

        bundles[1]["gates"]["independent"] = False

        self.assertEqual(
            self.evaluate(bundles)["fixture_decision"],
            "BLOCKED"
        )

    def test_full_sequence_replay(self):
        bundles = self.sequence()

        first = self.evaluate(bundles)
        second = self.evaluate(bundles)

        self.assertEqual(
            first["fixture_decision"],
            "INCONCLUSIVE"
        )

        self.assertEqual(first, second)

    def test_full_sequence_no_authority(self):
        r = self.evaluate(self.sequence())

        self.assertEqual(
            r["fixture_decision"],
            "INCONCLUSIVE"
        )

        for key in (
            "operational_authorization",
            "observation_clock_started",
            "training_authorized",
            "promotion_authorized",
            "execution_authorized",
            "prediction_authorized",
            "dataset_approved",
            "economic_acceptance",
            "statistical_adequacy_verified"
        ):
            self.assertIs(r[key], False, key)

        self.assertIsNone(r["operational_verdict"])
