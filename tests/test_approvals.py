import pytest

from open_onboarding.approvals import apply_merchant_confirmation, apply_ops_review, publish
from open_onboarding.demo import run_demo
from open_onboarding.errors import ApprovalError
from open_onboarding.orchestrator import run_pipeline
from open_onboarding.schemas import (
    ApprovalRecord,
    FieldDecision,
    FieldDecisionAction,
    FlagResolution,
    MerchantPacket,
    MerchantType,
    ProposedField,
    SourceDocument,
)

CLEAN_TEXT = """Test Stall
Bowl of rice: 9 dollars.
Hours: 12:00 to 14:00, Monday.
Stall 2, North Lane, Greyglass
Allergens: soy.
Food business registration: HG-10001, posted on the stall."""


def _clean_state():
    packet = MerchantPacket(
        merchant_id="test-stall",
        merchant_type=MerchantType.food_and_beverage,
        display_name="Test Stall",
        contact_name="Rae Quinn",
        documents=[SourceDocument(doc_id="menu", kind="pdf_text", filename="menu.pdf", text=CLEAN_TEXT)],
    )
    lines = {
        "title": ("Test Stall", "Test Stall", "menu#L1"),
        "description": ("Bowl of rice: 9 dollars.", "Bowl of rice: 9 dollars.", "menu#L2"),
        "price": ("9 dollars", "9 dollars.", "menu#L2"),
        "hours": ("12:00 to 14:00, Monday", "Hours: 12:00 to 14:00, Monday.", "menu#L3"),
        "address": ("Stall 2, North Lane, Greyglass", "Stall 2, North Lane, Greyglass", "menu#L4"),
        "menu_item": ("Bowl of rice", "Bowl of rice: 9 dollars.", "menu#L2"),
        "allergens": ("soy", "Allergens: soy.", "menu#L5"),
    }
    proposals = [
        ProposedField(field_id=name, name=name, value=value, source_quote=quote, source_location=location)
        for name, (value, quote, location) in lines.items()
    ]
    return run_pipeline(packet, proposals=proposals)


def _ops(state, *, edit=None):
    decisions = []
    for field in state.draft.fields:
        if edit and field.field_id == edit[0]:
            decisions.append(
                FieldDecision(field_id=field.field_id, action=FieldDecisionAction.edit, edited_value=edit[1])
            )
        else:
            decisions.append(FieldDecision(field_id=field.field_id, action=FieldDecisionAction.approve))
    return ApprovalRecord(
        actor_role="ops",
        actor_id="Alicia Cho",
        decisions=decisions,
        confirmed=True,
        at="2026-12-16T10:00:00Z",
    )


def _merchant(state):
    return ApprovalRecord(
        actor_role="merchant",
        actor_id=state.contact_name,
        decisions=[
            FieldDecision(field_id=field.field_id, action=FieldDecisionAction.approve) for field in state.draft.fields
        ],
        confirmed=True,
        at="2026-12-16T11:00:00Z",
    )


def test_publish_requires_both_approvals():
    state = _clean_state()
    assert state.draft.flags == []
    with pytest.raises(ApprovalError, match="ops review is not complete"):
        publish(state)
    assert state.published is False

    apply_ops_review(state, _ops(state))
    with pytest.raises(ApprovalError, match="merchant confirmation is not complete"):
        publish(state)
    assert state.published is False

    with pytest.raises(ApprovalError, match="completed ops review"):
        fresh = _clean_state()
        apply_merchant_confirmation(fresh, _merchant(fresh))


def test_ops_must_decide_every_field_and_merchant_cannot_go_first():
    state = _clean_state()
    partial = ApprovalRecord(
        actor_role="ops",
        actor_id="Alicia Cho",
        decisions=[FieldDecision(field_id="title", action=FieldDecisionAction.approve)],
        confirmed=True,
        at="2026-12-16T10:00:00Z",
    )
    with pytest.raises(ApprovalError, match="every remaining field"):
        apply_ops_review(state, partial)


def test_edit_with_a_new_number_is_refused_and_a_supported_edit_is_kept():
    state = _clean_state()
    with pytest.raises(ApprovalError, match="numbers that are not in the source"):
        apply_ops_review(state, _ops(state, edit=("price", "120 dollars")))

    apply_ops_review(state, _ops(state, edit=("description", "Bowl of rice for 9 dollars.")))
    edited = next(row for row in state.effective_fields if row.field_id == "description")
    assert edited.value == "Bowl of rice for 9 dollars."
    assert edited.original_value == "Bowl of rice: 9 dollars."


def test_clean_listing_publishes_only_after_both_approvals():
    state = _clean_state()
    apply_ops_review(state, _ops(state))
    apply_merchant_confirmation(state, _merchant(state))
    assert state.stage.value == "ready_to_publish"
    assert state.published is False
    publish(state)
    assert state.published is True
    assert state.stage.value == "published"
    with pytest.raises(ApprovalError, match="already published"):
        publish(state)


def test_stranger_cannot_confirm_as_the_merchant():
    state = _clean_state()
    apply_ops_review(state, _ops(state))
    stranger = _merchant(state)
    stranger = stranger.model_copy(update={"actor_id": "Someone Else"})
    with pytest.raises(ApprovalError, match="packet contact"):
        apply_merchant_confirmation(state, stranger)


def test_lumen_stays_unpublished_and_noodles_publish():
    lumen = run_demo("lumen-kayak")
    assert lumen.published is False
    assert lumen.stage.value == "blocked"
    assert any("missing_licence_water" in item for item in lumen.publish_blockers)
    assert not any("prohibited_wildlife" in item for item in lumen.publish_blockers)

    noodles = run_demo("pepperlane-noodles")
    assert noodles.published is True
    assert noodles.stage.value == "published"
    assert noodles.publish_error is None


def test_licence_gap_cannot_be_withdrawn():
    lumen = run_demo("lumen-kayak", approvals=False)
    apply_ops_review(
        lumen,
        ApprovalRecord(
            actor_role="ops",
            actor_id="Alicia Cho",
            decisions=[
                FieldDecision(field_id=field.field_id, action=FieldDecisionAction.approve) for field in lumen.draft.fields
            ],
            confirmed=True,
            at="2026-12-16T10:00:00Z",
        ),
    )
    water = next(flag for flag in lumen.draft.flags if flag.code == "missing_licence_water")
    with pytest.raises(ApprovalError, match="cannot be withdrawn"):
        apply_merchant_confirmation(
            lumen,
            ApprovalRecord(
                actor_role="merchant",
                actor_id="Mara Ellison",
                decisions=[
                    FieldDecision(field_id=field.field_id, action=FieldDecisionAction.approve)
                    for field in lumen.draft.fields
                ],
                flag_resolutions={water.flag_id: FlagResolution.withdrawn},
                confirmed=True,
                at="2026-12-16T11:00:00Z",
            ),
        )
