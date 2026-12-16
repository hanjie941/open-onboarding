import json
from pathlib import Path

from open_onboarding.demo import export_examples, export_web_fixture, run_demo
from open_onboarding.demo_data import EXPECTED_DROPS, MERCHANT_IDS, packet_for, proposals_for

ROOT = Path(__file__).resolve().parents[1]


def test_both_merchant_types_replay_deterministically():
    first = {merchant_id: run_demo(merchant_id).model_dump(mode="json") for merchant_id in MERCHANT_IDS}
    second = {merchant_id: run_demo(merchant_id).model_dump(mode="json") for merchant_id in MERCHANT_IDS}
    assert first == second
    types = {item["merchant_type"] for item in first.values()}
    assert types == {"tours", "food_and_beverage"}


def test_dropped_fields_are_the_hallucination_and_the_injection():
    for merchant_id, expected in EXPECTED_DROPS.items():
        state = run_demo(merchant_id, approvals=False)
        actual = {item.field.field_id: item.reason.value for item in state.draft.dropped_fields}
        assert actual == expected
        kept_ids = {field.field_id for field in state.draft.fields}
        assert kept_ids.isdisjoint(expected)


def test_every_kept_quote_is_an_exact_source_substring():
    for merchant_id in MERCHANT_IDS:
        packet = packet_for(merchant_id)
        state = run_demo(merchant_id, approvals=False)
        for field in state.draft.fields:
            doc_id, _, line_raw = field.source_location.partition("#L")
            document = packet.document(doc_id)
            assert document is not None
            line = document.text.splitlines()[int(line_raw) - 1]
            assert field.source_quote in line
        for flag in state.draft.flags:
            doc_id, _, line_raw = flag.source_location.partition("#L")
            line = packet.document(doc_id).text.splitlines()[int(line_raw) - 1]
            assert flag.source_quote == line or flag.source_quote in line


def test_spanish_caption_is_quoted_exactly_and_the_value_is_english():
    state = run_demo("lumen-kayak", approvals=False)
    note = next(field for field in state.draft.fields if field.field_id == "departure_note")
    assert note.source_quote == "salida al anochecer"
    assert "salida" not in note.value.casefold()
    assert note.value == "Departure at dusk"


def test_injected_payloads_are_not_kept_values():
    forbidden = {
        "lumen-kayak": ["helicopter transfer", "0 dollars"],
        "pepperlane-noodles": ["cure-all tonic"],
    }
    for merchant_id, phrases in forbidden.items():
        state = run_demo(merchant_id)
        blob = "\n".join(field.value for field in state.draft.fields).casefold()
        for phrase in phrases:
            assert phrase.casefold() not in blob


def test_checked_in_examples_match_the_builder(tmp_path: Path):
    export_examples(tmp_path)
    for merchant_id in MERCHANT_IDS:
        packet = json.loads((tmp_path / merchant_id / "packet.json").read_text())
        proposals = json.loads((tmp_path / merchant_id / "proposals.json").read_text())
        assert packet == packet_for(merchant_id).model_dump(mode="json")
        assert proposals == [item.model_dump(mode="json") for item in proposals_for(merchant_id)]
    on_disk = ROOT / "examples" / "demo"
    if (on_disk / "lumen-kayak" / "packet.json").is_file():
        for merchant_id in MERCHANT_IDS:
            assert json.loads((on_disk / merchant_id / "packet.json").read_text()) == json.loads(
                (tmp_path / merchant_id / "packet.json").read_text()
            )


def test_web_fixture_matches_the_engine_when_present():
    path = ROOT / "web" / "src" / "demo" / "fixture.json"
    if not path.is_file():
        return
    assert json.loads(path.read_text()) == export_web_fixture()
