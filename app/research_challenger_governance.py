"""O8-G fixture-only governance routing. Never reads production state."""
from hashlib import sha256
from datetime import datetime, timedelta
from app.research_governance_workflow import assess_governance, EXPECTED_CHAMPION
from app.research_challenger_comparison import compare_three_fixtures
from app.research_prospective_protocol import protocol_fingerprint as fp


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _fields(obj, keys):
    _require(type(obj) is dict and set(obj) == set(keys.split()), "Invalid field inventory")


def _time(value):
    _require(type(value) is str, "Invalid cutoff")
    stamp = datetime.fromisoformat(value)
    _require(stamp.utcoffset() == timedelta(0), "UTC required")
    return stamp


def review_governance_fixture(*, comparison, checkpoint, evidence,
                              expected_evidence, fixture_mode=False):
    """Replay E/F and legacy fixture governance. Consume declared monitoring summaries."""
    _require(fixture_mode is True, "Synthetic fixtures only")
    _fields(comparison, "design registration expected_registration evidence expected_evidence challenger expected_challenger")
    _fields(checkpoint, "registry champion disposition")
    _fields(evidence, "checkpoint comparison health predictive")
    _require(fp(evidence) == expected_evidence, "Evidence anchor mismatch")
    _require(all(type(v) is bytes for v in checkpoint.values()), "Fixture bytes required")
    base = assess_governance(checkpoint["registry"], checkpoint["champion"],
                             checkpoint["disposition"], expected_hashes=evidence["checkpoint"])
    _require(base["status"] == "FIXTURE_GOVERNANCE_ASSESSED"
             and base["fixture_mode"] is True and base["blockers"] == []
             and base["registered_champion"] == EXPECTED_CHAMPION == "model_v33"
             and base["champion_identity_verified"] is True
             and base["research_experiment_closed"] is True
             and base["production_champion_revalidated"] is False
             and all(v is False for k,v in base.items() if k.endswith("_authorized")
                     or k in ("economic_acceptance", "production_approval")), "Checkpoint blocked")
    econ = compare_three_fixtures(**comparison, fixture_mode=True)
    _require(econ["report_fingerprint"] == evidence["comparison"]
             and econ["inference"] == "DESCRIPTIVE_ONLY"
             and econ["model_selected"] is None
             and econ["operational_authorization"] is False, "Comparison mismatch")
    h, p = evidence["health"], evidence["predictive"]
    _fields(h, "status model_id reference_as_of current_as_of health_status evidence_complete recommendation drift_status fixture_mode research_only")
    _fields(p, "status champion_id alternative_id as_of comparison_mode evidence_complete recommendation checks fixture_mode research_only")
    _require(h["status"] == "SYNTHETIC_MODEL_HEALTH_COMPLETE"
             and p["status"] == "SYNTHETIC_MODEL_VERSION_COMPARISON_COMPLETE"
             and all(s["fixture_mode"] is True and s["research_only"] is True
                     and type(s["evidence_complete"]) is bool for s in (h,p)),
             "Invalid summary scope")
    _require(h["model_id"] == p["champion_id"] == EXPECTED_CHAMPION
             and p["alternative_id"] == econ["candidate_id"]
             and p["comparison_mode"] == "CHALLENGER", "Identity or mode mismatch")
    when = _time(h["current_as_of"])
    _require(_time(h["reference_as_of"]) < when == _time(p["as_of"])
             and when.date().isoformat() == comparison["design"]["plan"]["schedule"][-1],
             "Cutoff mismatch")
    state = h["health_status"]
    actions = {"HEALTHY":"CONTINUE_RESEARCH_MONITORING",
               "WARNING":"REVIEW_MODEL_DETERIORATION",
               "CRITICAL":"ESCALATE_FOR_MANUAL_REVIEW",
               "INSUFFICIENT_EVIDENCE":"COLLECT_VALID_EVIDENCE"}
    drift = h["drift_status"]
    allowed = {"HEALTHY":("NORMAL",), "WARNING":("NORMAL","WARNING"),
               "INSUFFICIENT_EVIDENCE":("NORMAL","WARNING","INSUFFICIENT_EVIDENCE"),
               "CRITICAL":("NORMAL","WARNING","INSUFFICIENT_EVIDENCE","CRITICAL")}
    _require(type(state) is str and state in actions and h["recommendation"] == actions[state]
             and drift in allowed[state]
             and (state == "CRITICAL" or h["evidence_complete"] == (state != "INSUFFICIENT_EVIDENCE"))
             and (drift != "INSUFFICIENT_EVIDENCE" or not h["evidence_complete"]),
             "Inconsistent health")
    checks = p["checks"]
    if p["evidence_complete"]:
        _fields(checks, "auc_improvement f1_non_regression accuracy_non_regression brier_non_regression")
        _require(all(type(v) is bool for v in checks.values()), "Invalid predictive checks")
        rec = "MANUAL_CHALLENGER_REVIEW" if all(checks.values()) else "RETAIN_CHAMPION"
    else:
        _fields(checks, "")
        rec = "COLLECT_VALID_EVIDENCE"
    _require(p["recommendation"] == rec, "Inconsistent predictive recommendation")
    if state == "CRITICAL":
        decision = "ESCALATE_FOR_MANUAL_REVIEW"
    elif not h["evidence_complete"] or not p["evidence_complete"]:
        decision = "INSUFFICIENT_EVIDENCE"
    elif state == "WARNING":
        decision = "REVIEW_MODEL_DETERIORATION"
    else:
        decision = rec
    result = dict(status="SYNTHETIC_GOVERNANCE_ONLY", fixture_decision=decision,
                  registered_champion=EXPECTED_CHAMPION, candidate_id=econ["candidate_id"],
                  comparison_report=evidence["comparison"], evidence=expected_evidence,
                  health_status=state, drift_status=drift, predictive_review=rec,
                  evidence_complete=h["evidence_complete"] and p["evidence_complete"],
                  descriptive_means={k:v["mean"] for k,v in econ["differences"].items()},
                  independent_owner_review_required=True, monitoring_provenance_verified=False,
                  formal_decision="DEFERRED", production_champion_revalidated=False,
                  registry_modified=False, model_selected=None, economic_acceptance=False,
                  observation_clock_started=False, production_approval=False)
    for key in ("training", "retraining", "promotion", "replacement", "rollback",
                "prediction", "execution", "collection", "paper_trading", "live_trading",
                "production_pipeline", "operational"):
        result[key + "_authorization" if key == "operational" else key + "_authorized"] = False
    result["report_fingerprint"] = fp(result)
    return result
