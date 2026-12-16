"""Deterministic demo replay. No model, no network, no clock reads."""

from __future__ import annotations

import json
from pathlib import Path

from open_onboarding.approvals import apply_merchant_confirmation, apply_ops_review, publish
from open_onboarding.demo_data import FAKE_USERS, MERCHANT_IDS, VIEWERS, packet_for, proposals_for
from open_onboarding.errors import ApprovalError
from open_onboarding.orchestrator import run_pipeline
from open_onboarding.schemas import ApprovalRecord, FieldDecision, FieldDecisionAction, FlagResolution, OnboardingState

LUMEN_DESCRIPTION_EDIT = "Two-hour guided kayak at dusk for 86 dollars per person."


def run_demo(merchant_id: str, *, approvals: bool = True) -> OnboardingState:
    if merchant_id not in MERCHANT_IDS:
        raise KeyError(merchant_id)
    state = run_pipeline(packet_for(merchant_id), proposals=proposals_for(merchant_id))
    if not approvals:
        return state
    apply_ops_review(state, _ops_approval(state))
    apply_merchant_confirmation(state, _merchant_approval(state))
    try:
        publish(state)
    except ApprovalError as exc:
        state.publish_error = str(exc)
    return state


def export_web_fixture() -> dict:
    merchants = []
    for merchant_id in MERCHANT_IDS:
        merchants.append(
            {
                "viewers": VIEWERS[merchant_id],
                "packet": packet_for(merchant_id).model_dump(mode="json"),
                "proposals": [item.model_dump(mode="json") for item in proposals_for(merchant_id)],
                "pipeline": run_demo(merchant_id, approvals=False).model_dump(mode="json"),
                "final": run_demo(merchant_id, approvals=True).model_dump(mode="json"),
            }
        )
    return {
        "marketplace": "Lantern Exchange",
        "fictional": True,
        "note": "Bundled replay for the static walkthrough. It is not a live model run.",
        "users": list(FAKE_USERS),
        "merchants": merchants,
    }


def export_examples(root: Path) -> None:
    for merchant_id in MERCHANT_IDS:
        folder = root / merchant_id
        folder.mkdir(parents=True, exist_ok=True)
        packet = packet_for(merchant_id).model_dump(mode="json")
        proposals = [item.model_dump(mode="json") for item in proposals_for(merchant_id)]
        (folder / "packet.json").write_text(json.dumps(packet, indent=2) + "\n", encoding="utf-8")
        (folder / "proposals.json").write_text(json.dumps(proposals, indent=2) + "\n", encoding="utf-8")


def write_web_fixture(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(export_web_fixture(), indent=2) + "\n", encoding="utf-8")


def _ops_approval(state: OnboardingState) -> ApprovalRecord:
    actor = VIEWERS[state.merchant_id]["ops"]
    at = "2026-12-16T10:00:00Z" if state.merchant_id == "lumen-kayak" else "2026-12-16T12:00:00Z"
    decisions: list[FieldDecision] = []
    for field in state.draft.fields if state.draft else []:
        if state.merchant_id == "lumen-kayak" and field.field_id == "description":
            decisions.append(
                FieldDecision(
                    field_id=field.field_id,
                    action=FieldDecisionAction.edit,
                    edited_value=LUMEN_DESCRIPTION_EDIT,
                    note="Tightened to the brochure sentence.",
                )
            )
        else:
            decisions.append(FieldDecision(field_id=field.field_id, action=FieldDecisionAction.approve))
    return ApprovalRecord(actor_role="ops", actor_id=actor, decisions=decisions, confirmed=True, at=at)


def _merchant_approval(state: OnboardingState) -> ApprovalRecord:
    actor = state.contact_name
    at = "2026-12-16T11:00:00Z" if state.merchant_id == "lumen-kayak" else "2026-12-16T13:00:00Z"
    rejected = {
        item.field_id
        for item in (state.ops_approval.decisions if state.ops_approval else [])
        if item.action == FieldDecisionAction.reject
    }
    decisions = [
        FieldDecision(field_id=field.field_id, action=FieldDecisionAction.approve)
        for field in (state.draft.fields if state.draft else [])
        if field.field_id not in rejected
    ]
    resolutions: dict[str, FlagResolution] = {}
    if state.merchant_id == "lumen-kayak" and state.draft is not None:
        wildlife = [flag for flag in state.draft.flags if flag.code == "prohibited_wildlife"]
        if len(wildlife) != 1:
            raise RuntimeError("the Lumen demo needs exactly one coral flag")
        resolutions[wildlife[0].flag_id] = FlagResolution.withdrawn
    return ApprovalRecord(
        actor_role="merchant",
        actor_id=actor,
        decisions=decisions,
        flag_resolutions=resolutions,
        confirmed=True,
        at=at,
    )
