"""Manual Future-Only O7 review. Synthetic inputs only, no dispatch."""
from app import research_o10_offline as o10
from app import research_o7_workflow_v1 as o7
from app import research_prospective_capture_workflow as acquisition


def _gate(mode):
    if mode is not True:
        raise PermissionError("Synthetic fixtures only")


def prepare_source(*, roster_inputs, responses_by_request, pin, ledger, expected_ledger,
                   fixture_mode=False):
    """Join supplied pages to detached evidence. Only O7 can reconcile the window."""
    _gate(fixture_mode)
    bundle = acquisition.assemble_research_acquisition(
        roster_inputs=roster_inputs, responses_by_request=responses_by_request, fixture_mode=True)
    o10._check(bundle["report_fingerprint"] == pin == ledger["source"]
               and o7.fp(ledger) == expected_ledger, "Source or ledger substitution")
    return dict(bundle=bundle, pin=pin, ledger=ledger, expected_ledger=expected_ledger)


def replay_history(*, inputs, fixture_mode=False):
    """Rebuild the O10 review from anchored O7 evidence, without execution inputs."""
    _gate(fixture_mode)
    o10._fields(inputs, "path expected_head context sources expected_review initial later expected_links proofs")
    o10._check(bool(inputs["expected_head"]) and bool(inputs["expected_review"]), "Missing anchors")
    verified = o7.replay(**inputs, fixture_mode=True)
    report = verified["report"]
    o10._closed(report)
    o10._check(o7.fp(report) == verified["report_fingerprint"]
               and report["head"] == inputs["expected_head"]
               and report["review"] == inputs["expected_review"]
               and report["native_status"] == "V1_QUARANTINED"
               and report["synthetic_only"] is True and report["ranking_credit"] is False
               and report["observation_count"] == 0 and report["q2_closed"] is False,
               "Invalid O7 review")
    manifest = inputs["context"]["result"]["manifest"]
    schedule = manifest["evaluation_sessions"]
    gaps, links, holds = report["gaps"], report["links"], report["holds"]
    dates = set(gaps) | set(links)
    o10._check(dates and not set(gaps).intersection(links)
               and dates == set(schedule[:len(dates)]), "Session inventory")
    history = dict(schema="O10_O7_SYNTHETIC_V1", schedule=o10.digest(schedule),
                   capture_head=report["head"], review=report["review"],
                   replay=verified["report_fingerprint"], holds=holds,
                   disposition=report["disposition"], native_status=report["native_status"],
                   operational_decision="BLOCKED", operational_authorization=False,
                   unattended_authorized=False, scheduling_authorized=False,
                   collection_authorized=False, trading_authorized=False,
                   ranking_credit=False, observation_count=0, records=[])
    head = o10.digest(history)
    held = manifest["warmup_sessions"][-1] in holds
    for day in schedule[:len(dates)]:
        held = held or day in holds
        gap = day in gaps
        record = dict(previous=head, session=day, status="MISSING" if gap else "CAPTURED",
                      missing_reason=gaps.get(day), link=links.get(day), held=held,
                      review_required=held or gap)
        history["records"].append(record)
        head = o10.digest(record)
    return dict(history, head=head)


def backup_fixture(*, inputs, fixture_mode=False):
    history = replay_history(inputs=inputs, fixture_mode=fixture_mode)
    return o10._encode(history), history["head"]


def restore_fixture(*, archive, expected_head, inputs, fixture_mode=False):
    _gate(fixture_mode)
    history = replay_history(inputs=inputs, fixture_mode=True)
    o10._check(type(archive) is bytes and history["head"] == expected_head
               and o10._encode(history) == archive, "O7 restore mismatch")
    return history
