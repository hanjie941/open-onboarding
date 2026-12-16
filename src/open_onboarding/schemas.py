"""Schemas for packets, proposed fields, flags, and onboarding state.

Every proposed field and every compliance flag carries ``source_quote`` and
``source_location``. Empty citations are invalid. Whether the quote actually
occurs in the source is the quote checker's job, not the schema's.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _nonempty(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("must be a non-empty string")
    return value


class MerchantType(StrEnum):
    tours = "tours"
    food_and_beverage = "food_and_beverage"


class Stage(StrEnum):
    submitted = "submitted"
    content = "content"
    quote_check = "quote_check"
    compliance = "compliance"
    tracking = "tracking"
    ops_review = "ops_review"
    merchant_confirmation = "merchant_confirmation"
    ready_to_publish = "ready_to_publish"
    published = "published"
    blocked = "blocked"


class DropReason(StrEnum):
    quote_not_in_source = "quote_not_in_source"
    unknown_source = "unknown_source"
    instruction_span = "instruction_span"
    duplicate_field = "duplicate_field"


class FlagSeverity(StrEnum):
    block = "block"
    review = "review"


class FieldDecisionAction(StrEnum):
    approve = "approve"
    edit = "edit"
    reject = "reject"


class FlagResolution(StrEnum):
    pending = "pending"
    withdrawn = "withdrawn"


class SourceDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    doc_id: str
    kind: Literal["pdf_text", "whatsapp", "photo_note"]
    filename: str
    text: str

    @field_validator("doc_id", "filename", "text")
    @classmethod
    def nonempty(cls, value: str) -> str:
        return _nonempty(value)


class MerchantPacket(BaseModel):
    model_config = ConfigDict(extra="forbid")

    merchant_id: str
    merchant_type: MerchantType
    display_name: str
    contact_name: str
    documents: list[SourceDocument] = Field(min_length=1)

    @field_validator("merchant_id", "display_name", "contact_name")
    @classmethod
    def nonempty(cls, value: str) -> str:
        return _nonempty(value)

    def document(self, doc_id: str) -> SourceDocument | None:
        for doc in self.documents:
            if doc.doc_id == doc_id:
                return doc
        return None


class ProposedField(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field_id: str
    name: str
    value: str
    source_quote: str
    source_location: str

    @field_validator("field_id", "name", "value", "source_quote", "source_location")
    @classmethod
    def nonempty(cls, value: str) -> str:
        return _nonempty(value)


class DroppedField(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: ProposedField
    reason: DropReason


class ComplianceFlag(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flag_id: str
    severity: FlagSeverity
    code: str
    message: str
    field_id: str | None = None
    source_quote: str
    source_location: str

    @field_validator("flag_id", "code", "message", "source_quote", "source_location")
    @classmethod
    def nonempty(cls, value: str) -> str:
        return _nonempty(value)


class DroppedFlag(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flag: ComplianceFlag
    reason: DropReason


class ListingDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    merchant_id: str
    merchant_type: MerchantType
    fields: list[ProposedField]
    dropped_fields: list[DroppedField]
    flags: list[ComplianceFlag]
    dropped_flags: list[DroppedFlag]


class FieldDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field_id: str
    action: FieldDecisionAction
    edited_value: str | None = None
    note: str = ""

    @field_validator("field_id")
    @classmethod
    def nonempty(cls, value: str) -> str:
        return _nonempty(value)


class ApprovalRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actor_role: Literal["ops", "merchant"]
    actor_id: str
    decisions: list[FieldDecision]
    flag_resolutions: dict[str, FlagResolution] = Field(default_factory=dict)
    confirmed: bool
    at: str

    @field_validator("actor_id", "at")
    @classmethod
    def nonempty(cls, value: str) -> str:
        return _nonempty(value)


class EffectiveField(BaseModel):
    """A kept field plus the human decisions that apply to it."""

    model_config = ConfigDict(extra="forbid")

    field_id: str
    name: str
    value: str
    original_value: str
    source_quote: str
    source_location: str
    ops_action: str | None = None
    merchant_action: str | None = None
    rejected: bool = False


class ToolLogEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool: str
    detail: str


class OnboardingState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    merchant_id: str
    merchant_type: MerchantType
    display_name: str
    contact_name: str
    stage: Stage
    packet: MerchantPacket
    draft: ListingDraft | None = None
    effective_fields: list[EffectiveField] = Field(default_factory=list)
    missing_items: list[str] = Field(default_factory=list)
    chase_message: str | None = None
    needs_chase: bool = False
    in_ops_queue: bool = False
    ops_approval: ApprovalRecord | None = None
    merchant_approval: ApprovalRecord | None = None
    published: bool = False
    publish_blockers: list[str] = Field(default_factory=list)
    publish_error: str | None = None
    tool_log: list[ToolLogEntry] = Field(default_factory=list)
