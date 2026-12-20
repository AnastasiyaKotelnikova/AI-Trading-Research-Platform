"""O8-F. Descriptive, paired synthetic returns only."""
from copy import deepcopy
from math import fsum, isfinite

from app.research_challenger_plan import review_challenger_plan
from app.research_champion_comparison import compare_fixture, _rank, _number, _keys, _require
from app.research_prospective_protocol import protocol_fingerprint as fp


def compare_three_fixtures(*, design, registration, expected_registration,
                           evidence, expected_evidence, challenger, expected_challenger,
                           fixture_mode=False):
    """Replay both parent checks. Require the same opportunities and execution."""
    _require(fixture_mode is True, "Synthetic fixtures only")
    plan = review_challenger_plan(design=design, registration=registration,
                                  expected_registration=expected_registration,
                                  fixture_mode=True)
    _keys(challenger, "registration candidate_id parent_evidence unit execution signals returns")
    _require(fp(challenger) == expected_challenger, "Challenger anchor mismatch")
    _require(challenger["registration"] == expected_registration
             and challenger["candidate_id"] == plan["candidate_id"]
             and challenger["parent_evidence"] == expected_evidence,
             "Challenger binding mismatch")
    parent = compare_fixture(design=design, evidence=evidence,
                             expected_evidence=expected_evidence, fixture_mode=True)
    _require(parent["design"] == plan["design_report"]
             and challenger["execution"] == evidence["baseline"]["execution"]
             and challenger["unit"] == evidence["unit"], "Convention mismatch")
    days = design["plan"]["schedule"]
    signals, ledger = challenger["signals"], challenger["returns"]
    _require(type(signals) is list and type(ledger) is list
             and len(signals) == len(ledger) == len(days) > 0, "Incomplete schedule")
    values = {arm: [r["net_fraction"] for r in evidence[arm]["returns"]]
              for arm in ("baseline", "champion")}
    values["challenger"] = []
    changed = {"baseline": 0, "champion": 0}
    for i, day in enumerate(days):
        shared = deepcopy(evidence["signals"][i])
        item = signals[i]
        _keys(item, "session scores")
        scores = item["scores"]
        _require(item["session"] == day and type(scores) is list, "Invalid score session")
        index = {}
        for score in scores:
            _keys(score, "security_id probability scored_at")
            sid = score["security_id"]
            _require(type(sid) is str and sid not in index, "Duplicate or invalid ID")
            index[sid] = score
        _require(index.keys() == {r["security_id"] for r in shared["candidates"]},
                 "Different opportunities")
        for candidate in shared["candidates"]:
            candidate.update(index[candidate["security_id"]])
        order = _rank(shared, design["plan"]["opportunities"][i])["champion"]
        row = ledger[i]
        _keys(row, "session order net_fraction")
        _require(row["session"] == day and row["order"] == order, "Ledger mismatch")
        value = _number(row["net_fraction"])
        _require(value > -1, "Invalid daily return")
        values["challenger"].append(value)
        for arm in changed:
            changed[arm] += int(order != parent["orders"][i][arm])
    differences = {}
    for left, right in (("champion", "baseline"), ("challenger", "baseline"),
                        ("challenger", "champion")):
        delta = [float(a) - float(b) for a, b in zip(values[left], values[right])]
        _require(all(map(isfinite, delta)), "Invalid paired differences")
        mean = fsum(x / len(days) for x in delta)
        _require(isfinite(mean), "Invalid mean")
        differences[left + "_minus_" + right] = dict(mean=mean, daily=delta)
    report = dict(status="SYNTHETIC_THREE_ARM_COMPARISON", sessions=len(days),
                  schedule=plan["schedule_fingerprint"], candidate_id=plan["candidate_id"],
                  champion=plan["champion"], plan_report=plan["report_fingerprint"],
                  parent_report=parent["report_fingerprint"], challenger=expected_challenger,
                  return_unit="FRACTION_PER_SESSION", differences=differences,
                  changed_order_sessions=changed, execution_verified=False,
                  economic_acceptance=False, model_selected=None,
                  inference="DESCRIPTIVE_ONLY", training_authorized=False,
                  promotion_authorized=False, replacement_authorized=False,
                  rollback_authorized=False, prediction_authorized=False,
                  collection_authorized=False, execution_authorized=False,
                  observation_clock_started=False, operational_authorization=False)
    report["report_fingerprint"] = fp(report)
    return report
