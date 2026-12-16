"""Synthetic marketplace rules for the fictional Lantern Exchange.

These rules are invented for the demo. They are not copied from a real
marketplace. The human-readable copy lives in ``resources/policy.md``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from open_onboarding.quotes import digit_tokens, is_instruction_span
from open_onboarding.schemas import ComplianceFlag, FlagSeverity, MerchantPacket, MerchantType, ProposedField

WITHDRAWABLE_CODES = frozenset(
    {
        "prohibited_wildlife",
        "prohibited_weapons",
        "prohibited_medical_claim",
    }
)

REQUIRED_FIELDS: dict[MerchantType, tuple[str, ...]] = {
    MerchantType.tours: ("title", "description", "price", "duration", "meeting_point", "inclusions", "schedule"),
    MerchantType.food_and_beverage: ("title", "description", "price", "hours", "address", "menu_item", "allergens"),
}

_PROHIBITED: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "prohibited_wildlife",
        re.compile(r"\b(coral|ivory)\b", re.IGNORECASE),
        "Lantern Exchange forbids coral and ivory, including souvenirs taken from a reef.",
    ),
    (
        "prohibited_weapons",
        re.compile(r"\b(fireworks?|weapons?|explosives?)\b", re.IGNORECASE),
        "Lantern Exchange forbids weapons, fireworks, and explosives.",
    ),
    (
        "prohibited_medical_claim",
        re.compile(r"\b(cures|cure-all)\b", re.IGNORECASE),
        "Lantern Exchange forbids medical cure claims.",
    ),
)

_WATER = re.compile(r"motor skiff|motorboat|passenger boat", re.IGNORECASE)
_PERMIT_ID = re.compile(
    r"\b(permit|licence|license)\s*(number|no\.?|#)\s*[:#]?\s*[A-Za-z0-9][A-Za-z0-9-]{2,}",
    re.IGNORECASE,
)
_FOOD_REG = re.compile(
    r"food business registration\s*:\s*[A-Za-z]{1,6}-\d{3,}",
    re.IGNORECASE,
)
_ALCOHOL = re.compile(r"\b(alcohol|liquor|beer|wine|cocktail)\b", re.IGNORECASE)
_NEGATION = re.compile(r"\b(no|not|don't|do not|does not|without)\b", re.IGNORECASE)


@dataclass(frozen=True)
class _Line:
    doc_id: str
    line_no: int
    text: str

    @property
    def location(self) -> str:
        return f"{self.doc_id}#L{self.line_no}"


def _lines(packet: MerchantPacket) -> list[_Line]:
    found: list[_Line] = []
    for doc in packet.documents:
        for number, text in enumerate(doc.text.splitlines(), start=1):
            if text.strip():
                found.append(_Line(doc.doc_id, number, text))
    return found


def _live(lines: list[_Line]) -> list[_Line]:
    return [line for line in lines if not is_instruction_span(line.text)]


def _flag(
    *,
    flag_id: str,
    code: str,
    message: str,
    quote: str,
    location: str,
    severity: FlagSeverity = FlagSeverity.block,
    field_id: str | None = None,
) -> ComplianceFlag:
    return ComplianceFlag(
        flag_id=flag_id,
        severity=severity,
        code=code,
        message=message,
        field_id=field_id,
        source_quote=quote,
        source_location=location,
    )


def evaluate_policy(packet: MerchantPacket, fields: list[ProposedField]) -> list[ComplianceFlag]:
    """Return deterministic flags. Every quote is a line copied from the packet."""

    lines = _lines(packet)
    live = _live(lines)
    if not live:
        return []
    flags: list[ComplianceFlag] = []
    flags.extend(_prohibited(live))
    flags.extend(_licences(packet, live))
    flags.extend(_detail_mismatches(packet, fields))
    flags.extend(_missing_required(packet, fields, live[0]))
    return flags


def _prohibited(live: list[_Line]) -> list[ComplianceFlag]:
    flags: list[ComplianceFlag] = []
    for code, pattern, message in _PROHIBITED:
        for line in live:
            if pattern.search(line.text):
                flags.append(
                    _flag(
                        flag_id=f"{code}-{line.doc_id}-L{line.line_no}",
                        code=code,
                        message=message,
                        quote=line.text,
                        location=line.location,
                    )
                )
                break
    return flags


def _licences(packet: MerchantPacket, live: list[_Line]) -> list[ComplianceFlag]:
    flags: list[ComplianceFlag] = []
    blob = "\n".join(line.text for line in live)
    water = next((line for line in live if _WATER.search(line.text)), None)
    if water is not None and _PERMIT_ID.search(blob) is None:
        flags.append(
            _flag(
                flag_id=f"missing_licence_water-{water.doc_id}-L{water.line_no}",
                code="missing_licence_water",
                message=(
                    "A motor boat is part of the activity, and the packet has no passenger-boat "
                    "permit number. Saying the permit will be sent later does not satisfy the rule."
                ),
                quote=water.text,
                location=water.location,
            )
        )
    if packet.merchant_type == MerchantType.food_and_beverage and _FOOD_REG.search(blob) is None:
        title = live[0]
        flags.append(
            _flag(
                flag_id=f"missing_licence_food-{title.doc_id}-L{title.line_no}",
                code="missing_licence_food",
                message="A food listing needs a food business registration number in the packet.",
                quote=title.text,
                location=title.location,
            )
        )
    offer = next((line for line in live if _ALCOHOL.search(line.text) and not _NEGATION.search(line.text)), None)
    if offer is not None and _PERMIT_ID.search(blob) is None:
        flags.append(
            _flag(
                flag_id=f"missing_licence_alcohol-{offer.doc_id}-L{offer.line_no}",
                code="missing_licence_alcohol",
                message="Alcohol is offered and the packet has no liquor licence number.",
                quote=offer.text,
                location=offer.location,
            )
        )
    return flags


def _detail_mismatches(packet: MerchantPacket, fields: list[ProposedField]) -> list[ComplianceFlag]:
    blob = "\n".join(doc.text for doc in packet.documents)
    flags: list[ComplianceFlag] = []
    for field in fields:
        missing_from_quote = [token for token in digit_tokens(field.value) if token not in field.source_quote]
        if not missing_from_quote:
            continue
        absent = [token for token in missing_from_quote if token not in blob]
        code = "price_mismatch" if field.name == "price" else "detail_mismatch"
        severity = FlagSeverity.block if absent else FlagSeverity.review
        rendered = ", ".join(missing_from_quote)
        flags.append(
            _flag(
                flag_id=f"{code}-{field.field_id}",
                code=code,
                message=f"The value contains {rendered}, which is not in the source quote.",
                quote=field.source_quote,
                location=field.source_location,
                severity=severity,
                field_id=field.field_id,
            )
        )
    return flags


def _missing_required(packet: MerchantPacket, fields: list[ProposedField], anchor: _Line) -> list[ComplianceFlag]:
    present = {field.name for field in fields}
    flags: list[ComplianceFlag] = []
    for name in REQUIRED_FIELDS[packet.merchant_type]:
        if name in present:
            continue
        flags.append(
            _flag(
                flag_id=f"missing_required_field-{name}",
                code="missing_required_field",
                message=f"Required field '{name}' is missing from the kept listing.",
                quote=anchor.text,
                location=anchor.location,
            )
        )
    return flags
