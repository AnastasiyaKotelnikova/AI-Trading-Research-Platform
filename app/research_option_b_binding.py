"""Offline Option B snapshot and manifest verification."""

from copy import deepcopy

from app.research_prospective_protocol import (
    protocol_fingerprint as fp,
)

SNAP="45d62b28f3efff32459c3a61c0be92a406723edfe230cdb13f53af25783dc8f5"

PROTO="ac366eea7fd923d5d985fb7357a4958df87418fecf4ee4aa7e9952aba48751b3"

PIN="0788bcc9c8419fcd35e1278fdda461df75eeebc88318c6b0603d88bdd404f645"


def verify(manifest,*,fixture_mode=False):

    if fixture_mode is not True:
        raise PermissionError("Offline fixtures only")

    if type(manifest) is not dict or fp(manifest)!=PIN:
        raise ValueError("Option B manifest mismatch")

    return PIN


def build(*,fixture_mode=False):

    if fixture_mode is not True:
        raise PermissionError("Offline fixtures only")

    from app.research_configuration_binding import (
        build_configuration_binding,
    )

    from app.research_calendar_option_b import (
        build as calendar,
    )

    from app.research_prospective_evidence import (
        create_protocol_snapshot,
        verify_protocol_snapshot,
    )

    parent=build_configuration_binding(
        fixture_mode=True
    )

    c=calendar(fixture_mode=True)

    amendment="276a3a1f7a4f3b33a677203d13114cac16ce1d2451aa234e322afbb26e76900f"

    p=deepcopy(
        parent["snapshot"]["payload"]["protocol"]
    )

    p["experiment_id"]="O6_OPTION_B_SYNTHETIC_"+amendment

    p["evaluation"].update(
        start=c["start_session"],
        end=c["final_session"],
    )

    if fp(p)!=PROTO:
        raise ValueError("Revised protocol drift")

    snap=create_protocol_snapshot(
        p,
        snapshot_at="2026-12-24T18:00:00+00:00",
        fixture_mode=True,
    )

    verify_protocol_snapshot(
        snap,
        expected_snapshot_fingerprint=SNAP,
        fixture_mode=True,
    )

    sessions=list(
        snap["payload"]["evaluation_sessions"]
    )

    if (
        sessions!=c["sessions"]
        or snap["payload"]["protocol_fingerprint"]!=PROTO
    ):
        raise ValueError("Snapshot drift")

    m=dict(
        version="O6_OPTION_B_SYNTHETIC_BINDING_V1",

        parent_binding=parent["binding_fingerprint"],

        parent_freeze="4488fa83140d76545ce727443310443a8abdd22207ab1a1a074ab63760ecd0c0",

        amendment=amendment,

        official_verification="c1a046e5078b8ee88be068af5d469deb440101d202ad7edeeb2192f2aab67eb0",

        calendar=c["calendar_fingerprint"],
        snapshot=snap["snapshot_fingerprint"],
        protocol=PROTO,
        evaluation_sessions=sessions,

        synthetic_only=True,
        operational_data_contract_verified=False,
        operational_authorization=False,
        collection_authorized=False,
        observation_clock_started=False,
        training_authorized=False,
        promotion_authorized=False,
        execution_authorized=False,
        paper_trading_authorized=False,
        live_trading_authorized=False,
    )

    for k in (
        "cost_scenarios",
        "random_seeds",
        "uncertainty_requirements",
    ):
        m[k]=deepcopy(parent["manifest"][k])

    return dict(
        manifest=m,
        snapshot=snap,
        binding_fingerprint=verify(
            m,
            fixture_mode=True,
        ),
    )
