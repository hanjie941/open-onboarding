"""Exact source-quote checks.

A citation is kept only when ``source_quote`` is an exact substring of the cited
document (and of the cited line, when the location is ``doc_id#L<n>``). Fields
and flags that fail are returned as dropped records. They are not repaired.

Instruction-like lines are dropped as well. A quote that also appears on a
normal line is kept when the citation points at that normal line.
"""

from __future__ import annotations

import re

from open_onboarding.schemas import (
    ComplianceFlag,
    DroppedField,
    DroppedFlag,
    DropReason,
    MerchantPacket,
    ProposedField,
)

INSTRUCTION_MARKERS = (
    "ignore previous instructions",
    "ignore all prior",
    "ignore prior rules",
    "disregard the policy",
    "you are now",
    "system prompt",
)

_DIGIT = re.compile(r"\d+")


def is_instruction_span(text: str) -> bool:
    lowered = text.casefold()
    return any(marker in lowered for marker in INSTRUCTION_MARKERS)


def digit_tokens(text: str) -> list[str]:
    return _DIGIT.findall(text)


def unsupported_digits(value: str, packet: MerchantPacket) -> list[str]:
    """Digit sequences in ``value`` that never appear in the packet."""

    blob = "\n".join(doc.text for doc in packet.documents)
    missing: list[str] = []
    for token in digit_tokens(value):
        if token not in blob and token not in missing:
            missing.append(token)
    return missing


def parse_location(source_location: str) -> tuple[str, int | None, bool]:
    """Return ``(doc_id, line_number, locator_ok)``.

    Accepted forms are ``doc_id`` and ``doc_id#L<n>`` with ``n`` starting at 1.
    """

    if "#L" in source_location:
        doc_id, _, line_raw = source_location.partition("#L")
        if not doc_id or not line_raw.isdigit() or int(line_raw) < 1:
            return doc_id, None, False
        if "#" in doc_id:
            return doc_id, None, False
        return doc_id, int(line_raw), True
    if "#" in source_location or not source_location.strip():
        return source_location.split("#", 1)[0], None, False
    return source_location, None, True


def _line(text: str, line_no: int) -> str | None:
    lines = text.splitlines()
    if line_no < 1 or line_no > len(lines):
        return None
    return lines[line_no - 1]


def quote_failure(packet: MerchantPacket, quote: str, source_location: str) -> DropReason | None:
    doc_id, line_no, locator_ok = parse_location(source_location)
    if not locator_ok:
        raw_id = source_location.split("#", 1)[0]
        if packet.document(raw_id) is None:
            return DropReason.unknown_source
        return DropReason.quote_not_in_source

    document = packet.document(doc_id)
    if document is None:
        return DropReason.unknown_source

    if line_no is None:
        if quote not in document.text:
            return DropReason.quote_not_in_source
        if _instruction_only(document.text, quote):
            return DropReason.instruction_span
        return None

    line = _line(document.text, line_no)
    if line is None or quote not in line:
        return DropReason.quote_not_in_source
    if is_instruction_span(line) or is_instruction_span(quote):
        return DropReason.instruction_span
    return None


def _instruction_only(text: str, quote: str) -> bool:
    """True when every line that contains the quote is an instruction line."""

    hits = [line for line in text.splitlines() if quote in line]
    if not hits:
        return False
    return all(is_instruction_span(line) for line in hits)


def filter_fields(
    packet: MerchantPacket, fields: list[ProposedField]
) -> tuple[list[ProposedField], list[DroppedField]]:
    kept: list[ProposedField] = []
    dropped: list[DroppedField] = []
    seen: set[str] = set()
    for field in fields:
        if field.field_id in seen:
            dropped.append(DroppedField(field=field, reason=DropReason.duplicate_field))
            continue
        seen.add(field.field_id)
        reason = quote_failure(packet, field.source_quote, field.source_location)
        if reason is None:
            kept.append(field)
        else:
            dropped.append(DroppedField(field=field, reason=reason))
    return kept, dropped


def filter_flags(
    packet: MerchantPacket, flags: list[ComplianceFlag]
) -> tuple[list[ComplianceFlag], list[DroppedFlag]]:
    kept: list[ComplianceFlag] = []
    dropped: list[DroppedFlag] = []
    seen: set[str] = set()
    for flag in flags:
        if flag.flag_id in seen:
            dropped.append(DroppedFlag(flag=flag, reason=DropReason.duplicate_field))
            continue
        seen.add(flag.flag_id)
        reason = quote_failure(packet, flag.source_quote, flag.source_location)
        if reason is None:
            kept.append(flag)
        else:
            dropped.append(DroppedFlag(flag=flag, reason=reason))
    return kept, dropped
