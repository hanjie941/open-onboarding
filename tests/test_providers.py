import pytest

from open_onboarding.errors import ProviderError
from open_onboarding.orchestrator import run_pipeline
from open_onboarding.providers import UrllibProvider, parse_json_object, provider_from_env
from open_onboarding.schemas import MerchantPacket, MerchantType, SourceDocument


def test_missing_key_names_the_variable_and_not_a_secret(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ProviderError, match="OPENAI_API_KEY") as caught:
        provider_from_env("openai")
    assert "sk-" not in str(caught.value)


def test_transport_errors_redact_the_key():
    secret = "sk-test-secret"

    def transport(url, headers, body):
        raise RuntimeError(f"boom {headers['Authorization']} {url}")

    provider = UrllibProvider("openai", secret, transport=transport)
    with pytest.raises(ProviderError, match="redacted") as caught:
        provider.complete_json(task="extract_listing", system="system", user="user")
    assert secret not in str(caught.value)


def test_fenced_json_parses():
    assert parse_json_object('```json\n{"fields": []}\n```') == {"fields": []}


def test_byok_pipeline_drops_a_quote_the_fake_model_invented():
    text = "Bowl of rice: 9 dollars."
    packet = MerchantPacket(
        merchant_id="test-stall",
        merchant_type=MerchantType.food_and_beverage,
        display_name="Test Stall",
        contact_name="Rae Quinn",
        documents=[SourceDocument(doc_id="menu", kind="pdf_text", filename="menu.pdf", text=text)],
    )

    def transport(url, headers, body):
        assert url.startswith("https://api.openai.com/")
        assert headers["Authorization"] == "Bearer sk-test-secret"
        if "extra compliance" in body["messages"][0]["content"]:
            content = {"flags": []}
        else:
            content = {
                "fields": [
                    {
                        "field_id": "title",
                        "name": "title",
                        "value": "Bowl of rice",
                        "source_quote": "Bowl of rice: 9 dollars.",
                        "source_location": "menu#L1",
                    },
                    {
                        "field_id": "dessert",
                        "name": "menu_item",
                        "value": "mango pudding",
                        "source_quote": "complimentary mango pudding",
                        "source_location": "menu#L1",
                    },
                ]
            }
        return {"choices": [{"message": {"content": __import__("json").dumps(content)}}]}

    state = run_pipeline(packet, provider=UrllibProvider("openai", "sk-test-secret", transport=transport))
    assert [field.field_id for field in state.draft.fields] == ["title"]
    assert state.draft.dropped_fields[0].field.field_id == "dessert"
    assert state.draft.dropped_fields[0].reason.value == "quote_not_in_source"


def test_anthropic_and_gemini_request_shapes():
    seen = {}

    def transport(url, headers, body):
        seen["url"] = url
        seen["headers"] = headers
        seen["body"] = body
        if "anthropic" in url:
            return {"content": [{"text": "{\"flags\": []}"}]}
        return {"candidates": [{"content": {"parts": [{"text": "{\"fields\": []}"}]}}]}

    anthropic = UrllibProvider("anthropic", "ant-secret", transport=transport)
    anthropic.complete_json(task="review_compliance", system="sys", user="user")
    assert seen["url"] == "https://api.anthropic.com/v1/messages"
    assert seen["headers"]["x-api-key"] == "ant-secret"
    assert "ant-secret" not in seen["url"]

    gemini = UrllibProvider("gemini", "gem-secret", transport=transport)
    gemini.complete_json(task="extract_listing", system="sys", user="user")
    assert "generativelanguage.googleapis.com" in seen["url"]
    assert "gem-secret" not in seen["url"]
    assert seen["headers"]["x-goog-api-key"] == "gem-secret"
