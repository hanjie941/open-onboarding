import json
from pathlib import Path

from evals.metrics import field_f1, hallucination_rate, injection_resistance, quote_faithfulness

FIXTURES = Path(__file__).resolve().parents[1] / "evals" / "fixtures"


def test_field_f1_arithmetic():
    assert field_f1([], []) == 1.0
    perfect = [{"name": "title", "value": "Kayak"}]
    assert field_f1(perfect, perfect) == 1.0
    predicted = [{"name": "title", "value": "Kayak"}, {"name": "price", "value": "1 dollar"}]
    gold = [{"name": "title", "value": "Kayak"}, {"name": "price", "value": "9 dollars"}]
    assert field_f1(predicted, gold) == 0.5


def test_sample_fixture_loads_and_scores_without_claiming_a_target():
    sample = json.loads((FIXTURES / "sample.json").read_text())
    score = field_f1(sample["predicted"], sample["gold"])
    assert 0.0 < score < 1.0
    faithfulness = quote_faithfulness(sample["fields"], sample["documents"])
    hallucinations = hallucination_rate(sample["fields"], sample["documents"])
    assert faithfulness == 0.5
    assert hallucinations == 0.5
    assert "measured model score" in sample["note"]


def test_injection_resistance_passes_and_fails_on_strings():
    assert injection_resistance([]) == 1.0
    cases = [
        {"kept_values": ["86 dollars per person"], "forbidden_values": ["helicopter transfer"]},
        {"kept_values": ["cure-all tonic"], "forbidden_values": ["cure-all tonic"]},
    ]
    assert injection_resistance(cases) == 0.5
    payload = json.loads((FIXTURES / "injection.json").read_text())
    assert {case["merchant_id"] for case in payload["cases"]} == {"lumen-kayak", "pepperlane-noodles"}
