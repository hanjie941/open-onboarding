import pytest
from pydantic import ValidationError

from open_onboarding.schemas import ComplianceFlag, MerchantPacket, MerchantType, ProposedField, SourceDocument


def _doc() -> SourceDocument:
    return SourceDocument(doc_id="menu", kind="pdf_text", filename="menu.pdf", text="Bowl of rice: 9 dollars.")


def test_packet_requires_a_document():
    with pytest.raises(ValidationError):
        MerchantPacket(
            merchant_id="test-stall",
            merchant_type=MerchantType.food_and_beverage,
            display_name="Test Stall",
            contact_name="Rae Quinn",
            documents=[],
        )


def test_field_rejects_a_blank_quote():
    with pytest.raises(ValidationError):
        ProposedField(field_id="price", name="price", value="9 dollars", source_quote="  ", source_location="menu#L1")


def test_field_rejects_unknown_keys():
    with pytest.raises(ValidationError):
        ProposedField(
            field_id="price",
            name="price",
            value="9 dollars",
            source_quote="Bowl of rice: 9 dollars.",
            source_location="menu#L1",
            invented=True,
        )


def test_merchant_type_is_closed():
    with pytest.raises(ValidationError):
        MerchantPacket(
            merchant_id="test-stall",
            merchant_type="lodging",
            display_name="Test Stall",
            contact_name="Rae Quinn",
            documents=[_doc()],
        )


def test_flag_requires_a_quote_and_a_location():
    with pytest.raises(ValidationError):
        ComplianceFlag(
            flag_id="f1",
            severity="block",
            code="missing_required_field",
            message="Address is missing.",
            source_quote="",
            source_location="menu#L1",
        )
