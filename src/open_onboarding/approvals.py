"""Human approvals. Ops reviews every field first. The merchant confirms second.

Publish is a separate call. It refuses unless both approvals are recorded and
no block flag is still open. Ops cannot waive a block flag. The merchant can
withdraw a prohibited offer. A missing licence or a missing field stays open
until a new packet supplies it.
"""

from __future__ import annotations

from open_onboarding.errors import ApprovalError
from open_onboarding.policy import WITHDRAWABLE_CODES
from open_onboarding.quotes import unsupported_digits
from open_onboarding.schemas import (
    ApprovalRecord,
    FieldDecision,
    FieldDecisionAction,
    FlagResolution,
    OnboardingState,
    Stage,
    ToolLogEntry,
)
from open_onboarding.tracking import recompute_followup, unresolved_block_flags


def collect_blockers(state: OnboardingState) -> list[str]:
    if state.draft is None:
        return ["no draft"]
    blockers: list[str] = []
    if state.ops_approval is None or not state.ops_approval.confirmed:
        blockers.append("ops review is not complete")
    if state.merchant_approval is None or not state.merchant_approval.confirmed:
        blockers.append("merchant confirmation is not complete")
    if state.ops_approval and state.ops_approval.confirmed:
        decided = {item.field_id: item for item in state.ops_approval.decisions}
        for field in state.draft.fields:
            decision = decided.get(field.field_id)
            if decision is None:
                blockers.append(f"field {field.field_id} has no ops decision")
            elif decision.action == FieldDecisionAction.reject:
                continue
            elif decision.action not in (FieldDecisionAction.approve, FieldDecisionAction.edit):
                blockers.append(f"field {field.field_id} lacks ops approval")
    for flag in unresolved_block_flags(state):
        blockers.append(f"unresolved {flag.code}: {flag.message}")
    return blockers


def apply_ops_review(state: OnboardingState, approval: ApprovalRecord) -> OnboardingState:
    if state.published:
        raise ApprovalError("listing is already published")
    if state.draft is None:
        raise ApprovalError("no draft to review")
    if state.stage != Stage.ops_review:
        raise ApprovalError("ops review is only available while the listing is in the ops queue")
    if state.ops_approval is not None:
        raise ApprovalError("ops review is already recorded")
    if approval.actor_role != "ops":
        raise ApprovalError("ops review must use actor_role ops")
    if not approval.confirmed:
        raise ApprovalError("ops review must be confirmed")
    if approval.flag_resolutions:
        raise ApprovalError("ops cannot waive flags")
    _require_decisions(
        approval.decisions,
        {field.field_id for field in state.draft.fields},
        allow_edit=True,
        packet_digits=True,
        state=state,
    )
    state.ops_approval = approval
    state.stage = Stage.merchant_confirmation
    recompute_followup(state)
    state.tool_log.append(ToolLogEntry(tool="submit_ops_review", detail=f"{approval.actor_id} reviewed every field"))
    return state


def apply_merchant_confirmation(state: OnboardingState, approval: ApprovalRecord) -> OnboardingState:
    if state.published:
        raise ApprovalError("listing is already published")
    if state.draft is None or state.ops_approval is None:
        raise ApprovalError("merchant confirmation requires a completed ops review")
    if state.stage != Stage.merchant_confirmation:
        raise ApprovalError("merchant confirmation is only available after ops review")
    if state.merchant_approval is not None:
        raise ApprovalError("merchant confirmation is already recorded")
    if approval.actor_role != "merchant":
        raise ApprovalError("merchant confirmation must use actor_role merchant")
    if not approval.confirmed:
        raise ApprovalError("merchant confirmation must be confirmed")
    if approval.actor_id != state.contact_name:
        raise ApprovalError("merchant actor must be the packet contact")
    rejected_by_ops = {
        item.field_id for item in state.ops_approval.decisions if item.action == FieldDecisionAction.reject
    }
    expected = {field.field_id for field in state.draft.fields if field.field_id not in rejected_by_ops}
    _require_decisions(
        approval.decisions,
        expected,
        allow_edit=False,
        packet_digits=False,
        state=state,
    )
    _require_resolutions(state, approval)
    state.merchant_approval = approval
    recompute_followup(state)
    blockers = collect_blockers(state)
    state.publish_blockers = blockers
    state.stage = Stage.blocked if blockers else Stage.ready_to_publish
    recompute_followup(state)
    state.tool_log.append(
        ToolLogEntry(tool="submit_merchant_confirmation", detail=f"{approval.actor_id} confirmed the listing")
    )
    return state


def publish(state: OnboardingState) -> OnboardingState:
    if state.published:
        raise ApprovalError("listing is already published")
    blockers = collect_blockers(state)
    state.publish_blockers = blockers
    if blockers:
        if state.merchant_approval and state.merchant_approval.confirmed:
            state.stage = Stage.blocked
        state.published = False
        detail = "; ".join(blockers)
        state.publish_error = f"publish refused: {detail}"
        state.tool_log.append(ToolLogEntry(tool="publish_listing", detail=f"refused: {detail}"))
        raise ApprovalError(state.publish_error)
    state.published = True
    state.stage = Stage.published
    state.publish_error = None
    state.publish_blockers = []
    recompute_followup(state)
    state.tool_log.append(ToolLogEntry(tool="publish_listing", detail="published"))
    return state


def _require_decisions(
    decisions: list[FieldDecision],
    expected: set[str],
    *,
    allow_edit: bool,
    packet_digits: bool,
    state: OnboardingState,
) -> None:
    seen: set[str] = set()
    for decision in decisions:
        if decision.field_id in seen:
            raise ApprovalError("duplicate field decision")
        seen.add(decision.field_id)
        if decision.field_id not in expected:
            raise ApprovalError(f"unexpected field decision for {decision.field_id}")
        if decision.action == FieldDecisionAction.edit:
            if not allow_edit:
                raise ApprovalError("merchant confirmation cannot edit fields")
            if not decision.edited_value or not decision.edited_value.strip():
                raise ApprovalError("edit requires edited_value")
            if packet_digits:
                bad = unsupported_digits(decision.edited_value, state.packet)
                if bad:
                    rendered = ", ".join(bad)
                    raise ApprovalError(f"edited value introduces numbers that are not in the source: {rendered}")
        elif decision.edited_value:
            raise ApprovalError(f"{decision.action.value} does not take an edited value")
    if seen != expected:
        missing = ", ".join(sorted(expected - seen)) or "none"
        raise ApprovalError(f"every remaining field needs a decision; missing {missing}")


def _require_resolutions(state: OnboardingState, approval: ApprovalRecord) -> None:
    if state.draft is None:
        return
    known = {flag.flag_id: flag for flag in state.draft.flags}
    for flag_id, resolution in approval.flag_resolutions.items():
        flag = known.get(flag_id)
        if flag is None:
            raise ApprovalError(f"unknown flag {flag_id}")
        if resolution == FlagResolution.withdrawn and flag.code not in WITHDRAWABLE_CODES:
            raise ApprovalError(f"{flag.code} cannot be withdrawn")
