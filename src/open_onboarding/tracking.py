"""Tracking agent. Chase copy is a template, so it cannot invent an offer."""

from __future__ import annotations

from open_onboarding.policy import WITHDRAWABLE_CODES
from open_onboarding.schemas import (
    EffectiveField,
    FieldDecisionAction,
    FlagResolution,
    FlagSeverity,
    OnboardingState,
    Stage,
    ToolLogEntry,
)


def refresh_effective(state: OnboardingState) -> None:
    if state.draft is None:
        state.effective_fields = []
        return
    ops = {item.field_id: item for item in state.ops_approval.decisions} if state.ops_approval else {}
    merchant = {item.field_id: item for item in state.merchant_approval.decisions} if state.merchant_approval else {}
    rows: list[EffectiveField] = []
    for field in state.draft.fields:
        ops_decision = ops.get(field.field_id)
        merchant_decision = merchant.get(field.field_id)
        value = field.value
        if ops_decision and ops_decision.action == FieldDecisionAction.edit and ops_decision.edited_value:
            value = ops_decision.edited_value
        rejected = bool(
            (ops_decision and ops_decision.action == FieldDecisionAction.reject)
            or (merchant_decision and merchant_decision.action == FieldDecisionAction.reject)
        )
        rows.append(
            EffectiveField(
                field_id=field.field_id,
                name=field.name,
                value=value,
                original_value=field.value,
                source_quote=field.source_quote,
                source_location=field.source_location,
                ops_action=ops_decision.action.value if ops_decision else None,
                merchant_action=merchant_decision.action.value if merchant_decision else None,
                rejected=rejected,
            )
        )
    state.effective_fields = rows


def unresolved_block_flags(state: OnboardingState):
    if state.draft is None:
        return []
    rejected = {row.field_id for row in state.effective_fields if row.rejected}
    resolutions = state.merchant_approval.flag_resolutions if state.merchant_approval else {}
    open_flags = []
    for flag in state.draft.flags:
        if flag.severity != FlagSeverity.block:
            continue
        if flag.field_id and flag.field_id in rejected:
            continue
        if resolutions.get(flag.flag_id) == FlagResolution.withdrawn and flag.code in WITHDRAWABLE_CODES:
            continue
        open_flags.append(flag)
    return open_flags


def render_chase(state: OnboardingState) -> str:
    head = (
        f"Hello {state.contact_name}, this is Lantern Exchange. "
        f"Draft listing for {state.display_name}."
    )
    if state.published:
        return head + " Both approvals are recorded and the listing is published."
    if not state.missing_items and state.stage == Stage.ops_review:
        return (
            head + " Nothing is missing from the packet. It is in the ops queue. "
            "Nothing is published until ops approves every field and you confirm the listing."
        )
    if not state.missing_items and state.stage == Stage.merchant_confirmation:
        return head + " Ops has approved the fields. Please confirm the listing. Nothing is published until you do."
    if not state.missing_items and state.stage == Stage.ready_to_publish:
        return head + " Both approvals are recorded. The listing can be published."
    bullets = "\n".join(f"- {item}" for item in state.missing_items)
    return (
        head + " These items are still open. Nothing is published until they are resolved "
        f"and the required approvals are recorded.\n{bullets}"
    )


def recompute_followup(state: OnboardingState) -> None:
    refresh_effective(state)
    state.missing_items = [flag.message for flag in unresolved_block_flags(state)]
    state.needs_chase = bool(state.missing_items) and not state.published
    state.in_ops_queue = state.stage == Stage.ops_review and not state.published
    state.chase_message = render_chase(state)


def update_tracking(state: OnboardingState) -> None:
    """Move a quote-checked draft into the ops queue and draft the chase note."""

    state.stage = Stage.ops_review
    recompute_followup(state)
    state.tool_log.append(ToolLogEntry(tool="update_tracking", detail=f"{len(state.missing_items)} open items"))
