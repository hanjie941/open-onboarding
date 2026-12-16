"""Compliance agent.

The synthetic policy always runs. A bring-your-own-key model may add flags.
Flags whose quotes are not exact source substrings are dropped by the engine,
not by this module.
"""

from __future__ import annotations

from pydantic import ValidationError

from open_onboarding.errors import ProviderError
from open_onboarding.policy import evaluate_policy
from open_onboarding.prompts import COMPLIANCE_SYSTEM_PROMPT, render_packet_for_model
from open_onboarding.providers import ModelProvider
from open_onboarding.schemas import ComplianceFlag, MerchantPacket, ProposedField


def review_compliance(
    packet: MerchantPacket,
    fields: list[ProposedField],
    *,
    provider: ModelProvider | None = None,
) -> list[ComplianceFlag]:
    flags = evaluate_policy(packet, fields)
    if provider is None:
        return flags
    documents = [(doc.doc_id, doc.kind, doc.filename, doc.text) for doc in packet.documents]
    listing = "\n".join(f"- {field.name}: {field.value} [{field.source_location}]" for field in fields)
    user = render_packet_for_model(
        packet.display_name,
        packet.merchant_type.value,
        packet.contact_name,
        packet.merchant_id,
        documents,
    )
    user = f"{user}\n\nKept listing fields:\n{listing or '(none)'}"
    payload = provider.complete_json(task="review_compliance", system=COMPLIANCE_SYSTEM_PROMPT, user=user)
    flags.extend(_flags_from_payload(payload))
    return flags


def _flags_from_payload(payload: dict) -> list[ComplianceFlag]:
    raw = payload.get("flags")
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ProviderError("compliance response flags must be a list")
    flags: list[ComplianceFlag] = []
    for item in raw:
        try:
            flags.append(ComplianceFlag.model_validate(item))
        except ValidationError as exc:
            raise ProviderError(f"compliance response failed schema validation: {exc}") from exc
    return flags
