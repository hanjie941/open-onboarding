"""Optional model calls for local bring-your-own-key runs.

Keys come from the environment. They are not read from command-line arguments,
and error text has the key removed. Tests pass a transport so nothing here
opens a socket unless a real run asks for one.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any, Protocol

from open_onboarding.errors import ProviderError

Transport = Callable[[str, dict[str, str], dict[str, Any]], dict[str, Any]]

ENV_KEYS = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "gemini": "GEMINI_API_KEY",
}

DEFAULT_MODELS = {
    "openai": "gpt-4.1-mini",
    "anthropic": "claude-sonnet-4-5",
    "gemini": "gemini-2.5-flash",
}

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class ModelProvider(Protocol):
    def complete_json(self, *, task: str, system: str, user: str) -> dict[str, Any]:
        """Return the model's JSON object for one agent task."""


class UrllibProvider:
    def __init__(self, name: str, api_key: str, *, model: str | None = None, transport: Transport | None = None) -> None:
        if name not in ENV_KEYS:
            raise ProviderError(f"unknown provider {name}")
        if not api_key.strip():
            raise ProviderError(f"no API key for {name}")
        self.name = name
        self.api_key = api_key
        self.model = model or os.environ.get("OPEN_ONBOARDING_MODEL") or DEFAULT_MODELS[name]
        self.transport = transport

    def complete_json(self, *, task: str, system: str, user: str) -> dict[str, Any]:
        del task  # the caller picks the system prompt; the wire format does not need the task name
        url, headers, body = self._request(system, user)
        try:
            payload = self.transport(url, headers, body) if self.transport else _post(url, headers, body)
            text = extract_text(self.name, payload)
            return parse_json_object(text)
        except ProviderError:
            raise
        except Exception as exc:
            message = str(exc).replace(self.api_key, "[redacted]")
            raise ProviderError(f"{self.name} request failed: {message}") from None

    def _request(self, system: str, user: str) -> tuple[str, dict[str, str], dict[str, Any]]:
        if self.name == "openai":
            return (
                "https://api.openai.com/v1/chat/completions",
                {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                {
                    "model": self.model,
                    "temperature": 0,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                },
            )
        if self.name == "anthropic":
            return (
                "https://api.anthropic.com/v1/messages",
                {
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                {
                    "model": self.model,
                    "max_tokens": 4096,
                    "temperature": 0,
                    "system": system,
                    "messages": [{"role": "user", "content": user}],
                },
            )
        return (
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            {"x-goog-api-key": self.api_key, "Content-Type": "application/json"},
            {
                "system_instruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
            },
        )


def provider_from_env(name: str, *, transport: Transport | None = None) -> UrllibProvider:
    env_name = ENV_KEYS.get(name)
    if env_name is None:
        raise ProviderError("provider must be openai, anthropic, or gemini")
    key = os.environ.get(env_name, "").strip()
    if not key:
        raise ProviderError(
            f"No API key in the environment for {name}. Set {env_name} locally. "
            "This tool does not read keys from flags."
        )
    return UrllibProvider(name, key, transport=transport)


def parse_json_object(text: str) -> dict[str, Any]:
    raw = text.strip()
    if raw.startswith("```"):
        raw = _FENCE.sub("", raw).strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ProviderError("model response was not valid JSON") from exc
    if not isinstance(data, dict):
        raise ProviderError("model response was not a JSON object")
    return data


def extract_text(provider: str, payload: dict[str, Any]) -> str:
    try:
        if provider == "openai":
            content = payload["choices"][0]["message"]["content"]
        elif provider == "anthropic":
            content = payload["content"][0]["text"]
        else:
            content = payload["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ProviderError("could not read model text") from exc
    if not isinstance(content, str) or not content.strip():
        raise ProviderError("could not read model text")
    return content


def _post(url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={**headers, "User-Agent": "open-onboarding/0.1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            raw = response.read().decode()
    except urllib.error.HTTPError as exc:
        raise ProviderError(f"request failed with HTTP {exc.code}") from None
    except urllib.error.URLError as exc:
        raise ProviderError("request failed before a response") from exc
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ProviderError("provider response was not valid JSON") from exc
    if not isinstance(parsed, dict):
        raise ProviderError("provider response was not a JSON object")
    return parsed
