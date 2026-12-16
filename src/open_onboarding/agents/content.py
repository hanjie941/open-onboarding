"""Content and translation agent.

Demo mode returns the bundled proposals. Bring-your-own-key mode asks a local
model for the same JSON shape. Either way, the quote checker runs afterwards
and drops anything that is not an exact source substring.
"""

from __future__ import annotations

from pydantic import ValidationError

from open_onboarding.errors import ProviderError
from open_onboarding.prompts import CONTENT_SYSTEM_PROMPT, render_packet_for_model
from open_onboarding.providers import ModelProvider
from open_onboarding.schemas import MerchantPacket, ProposedField


def extract_listing(
    packet: MerchantPacket,
    *,
    proposals: list[ProposedField] | None = None,
    provider: ModelProvider | None = None,
) -> list[ProposedField]:
    if provider is not None:
        payload = provider.complete_json(
            task="extract_listing",
            system=CONTENT_SYSTEM_PROMPT,
            user=_user_message(packet),
        )
        return _fields_from_payload(payload)
    if proposals is None:
        raise ProviderError("content agent needs bundled proposals or a provider")
    return list(proposals)


def _user_message(packet: MerchantPacket) -> str:
    documents = [(doc.doc_id, doc.kind, doc.filename, doc.text) for doc in packet.documents]
    return render_packet_for_model(
        packet.display_name,
        packet.merchant_type.value,
        packet.contact_name,
        packet.merchant_id,
        documents,
    )


def _fields_from_payload(payload: dict) -> list[ProposedField]:
    raw = payload.get("fields")
    if not isinstance(raw, list):
        raise ProviderError("content response is missing a fields list")
    fields: list[ProposedField] = []
    for item in raw:
        try:
            fields.append(ProposedField.model_validate(item))
        except ValidationError as exc:
            raise ProviderError(f"content response failed schema validation: {exc}") from exc
    return fields
