"""Fixed orchestration. The model does not choose the next tool.

Order: load packet, content agent, quote check, compliance agent, quote check
again on flags, tracking agent. Human approvals are separate calls.
"""

from __future__ import annotations

from open_onboarding.agents.compliance import review_compliance
from open_onboarding.agents.content import extract_listing
from open_onboarding.errors import ToolError
from open_onboarding.providers import ModelProvider
from open_onboarding.quotes import filter_fields, filter_flags
from open_onboarding.schemas import ListingDraft, MerchantPacket, OnboardingState, ProposedField, Stage, ToolLogEntry
from open_onboarding.tracking import update_tracking


def run_pipeline(
    packet: MerchantPacket,
    *,
    proposals: list[ProposedField] | None = None,
    provider: ModelProvider | None = None,
) -> OnboardingState:
    if provider is None and proposals is None:
        raise ToolError("demo replay needs bundled proposals")
    state = OnboardingState(
        merchant_id=packet.merchant_id,
        merchant_type=packet.merchant_type,
        display_name=packet.display_name,
        contact_name=packet.contact_name,
        stage=Stage.submitted,
        packet=packet,
    )
    state.tool_log.append(ToolLogEntry(tool="load_packet", detail=f"{len(packet.documents)} source files"))

    raw_fields = extract_listing(packet, proposals=proposals, provider=provider)
    state.stage = Stage.content
    state.tool_log.append(ToolLogEntry(tool="extract_listing", detail=f"{len(raw_fields)} proposed fields"))

    kept, dropped = filter_fields(packet, raw_fields)
    state.stage = Stage.quote_check
    state.tool_log.append(ToolLogEntry(tool="check_quotes", detail=f"{len(kept)} kept, {len(dropped)} dropped"))

    raw_flags = review_compliance(packet, kept, provider=provider)
    kept_flags, dropped_flags = filter_flags(packet, raw_flags)
    state.stage = Stage.compliance
    state.tool_log.append(
        ToolLogEntry(
            tool="review_compliance",
            detail=f"{len(kept_flags)} flags, {len(dropped_flags)} flags dropped",
        )
    )
    state.draft = ListingDraft(
        merchant_id=packet.merchant_id,
        merchant_type=packet.merchant_type,
        fields=kept,
        dropped_fields=dropped,
        flags=kept_flags,
        dropped_flags=dropped_flags,
    )
    update_tracking(state)
    return state
