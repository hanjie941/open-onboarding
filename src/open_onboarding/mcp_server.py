"""Minimal MCP server over stdio.

The framing is Content-Length, which is what Cursor, Claude Code, and Codex
speak. A single JSON line is also accepted so a person can poke the server.
Stdout is reserved for protocol messages.
"""

from __future__ import annotations

import json
import sys
from typing import Any, BinaryIO

from open_onboarding import __version__
from open_onboarding.agents.compliance import review_compliance
from open_onboarding.approvals import apply_merchant_confirmation, apply_ops_review, publish
from open_onboarding.demo_data import MERCHANT_IDS, packet_for, proposals_for
from open_onboarding.errors import OpenOnboardingError
from open_onboarding.orchestrator import run_pipeline
from open_onboarding.quotes import filter_fields, filter_flags
from open_onboarding.schemas import ApprovalRecord, OnboardingState

PROTOCOL_VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18")

TOOLS: list[dict[str, Any]] = [
    {
        "name": "list_merchants",
        "description": "List the bundled fictional merchants. No model call.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_merchant_packet",
        "description": "Return one bundled merchant packet: PDF text, WhatsApp, and photo notes.",
        "inputSchema": {
            "type": "object",
            "properties": {"merchant_id": {"type": "string"}},
            "required": ["merchant_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "extract_listing",
        "description": "Return the bundled content-agent proposals, including quotes that the checker will drop. No model call.",
        "inputSchema": {
            "type": "object",
            "properties": {"merchant_id": {"type": "string"}},
            "required": ["merchant_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "check_quotes",
        "description": "Drop proposals whose source_quote is not an exact substring of the cited source, and record the reason.",
        "inputSchema": {
            "type": "object",
            "properties": {"merchant_id": {"type": "string"}},
            "required": ["merchant_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "review_compliance",
        "description": "Run the synthetic Lantern Exchange policy on quote-checked fields and drop flags with a bad quote.",
        "inputSchema": {
            "type": "object",
            "properties": {"merchant_id": {"type": "string"}},
            "required": ["merchant_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "run_onboarding",
        "description": "Call extract_listing, check_quotes, review_compliance, and update_tracking for a bundled merchant. Stops before human approval. No model call.",
        "inputSchema": {
            "type": "object",
            "properties": {"merchant_id": {"type": "string"}},
            "required": ["merchant_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_onboarding_state",
        "description": "Return the onboarding state stored in this server process.",
        "inputSchema": {
            "type": "object",
            "properties": {"merchant_id": {"type": "string"}},
            "required": ["merchant_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_ops_queue",
        "description": "List merchants in this process whose stage is ops review.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "submit_ops_review",
        "description": "Record per-field ops decisions (approve, edit, reject). Required before merchant confirmation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "merchant_id": {"type": "string"},
                "actor_id": {"type": "string"},
                "at": {"type": "string"},
                "decisions": {"type": "array"},
            },
            "required": ["merchant_id", "actor_id", "decisions"],
            "additionalProperties": False,
        },
    },
    {
        "name": "submit_merchant_confirmation",
        "description": "Record the merchant's confirmation. Refuses if ops has not reviewed the listing.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "merchant_id": {"type": "string"},
                "actor_id": {"type": "string"},
                "at": {"type": "string"},
                "decisions": {"type": "array"},
                "flag_resolutions": {"type": "object"},
            },
            "required": ["merchant_id", "actor_id", "decisions"],
            "additionalProperties": False,
        },
    },
    {
        "name": "publish_listing",
        "description": "Publish the listing. Refuses unless ops and the merchant have both approved and block flags are clear.",
        "inputSchema": {
            "type": "object",
            "properties": {"merchant_id": {"type": "string"}},
            "required": ["merchant_id"],
            "additionalProperties": False,
        },
    },
]


class Session:
    """In-memory states for one MCP process. Nothing is written to disk."""

    def __init__(self) -> None:
        self.states: dict[str, OnboardingState] = {}

    def call(self, name: str, arguments: dict[str, Any] | None) -> Any:
        args = arguments or {}
        if name == "list_merchants":
            return [
                {
                    "merchant_id": merchant_id,
                    "display_name": packet_for(merchant_id).display_name,
                    "merchant_type": packet_for(merchant_id).merchant_type.value,
                    "contact_name": packet_for(merchant_id).contact_name,
                }
                for merchant_id in MERCHANT_IDS
            ]
        if name == "get_merchant_packet":
            return packet_for(_merchant(args)).model_dump(mode="json")
        if name == "extract_listing":
            return [field.model_dump(mode="json") for field in proposals_for(_merchant(args))]
        if name == "check_quotes":
            merchant_id = _merchant(args)
            kept, dropped = filter_fields(packet_for(merchant_id), proposals_for(merchant_id))
            return {
                "kept": [field.model_dump(mode="json") for field in kept],
                "dropped": [item.model_dump(mode="json") for item in dropped],
            }
        if name == "review_compliance":
            merchant_id = _merchant(args)
            packet = packet_for(merchant_id)
            kept, _dropped = filter_fields(packet, proposals_for(merchant_id))
            kept_flags, dropped_flags = filter_flags(packet, review_compliance(packet, kept))
            return {
                "flags": [flag.model_dump(mode="json") for flag in kept_flags],
                "dropped_flags": [item.model_dump(mode="json") for item in dropped_flags],
            }
        if name == "run_onboarding":
            merchant_id = _merchant(args)
            state = run_pipeline(packet_for(merchant_id), proposals=proposals_for(merchant_id))
            self.states[merchant_id] = state
            return state.model_dump(mode="json")
        if name == "get_onboarding_state":
            return self._state(args).model_dump(mode="json")
        if name == "list_ops_queue":
            return [
                {"merchant_id": state.merchant_id, "display_name": state.display_name, "stage": state.stage.value}
                for state in self.states.values()
                if state.in_ops_queue
            ]
        if name == "submit_ops_review":
            state = self._state(args)
            apply_ops_review(state, _approval("ops", args))
            return state.model_dump(mode="json")
        if name == "submit_merchant_confirmation":
            state = self._state(args)
            apply_merchant_confirmation(state, _approval("merchant", args))
            return state.model_dump(mode="json")
        if name == "publish_listing":
            state = self._state(args)
            publish(state)
            return {"merchant_id": state.merchant_id, "published": state.published, "stage": state.stage.value}
        raise OpenOnboardingError(f"unknown tool {name}")

    def _state(self, args: dict[str, Any]) -> OnboardingState:
        merchant_id = _merchant(args)
        state = self.states.get(merchant_id)
        if state is None:
            raise OpenOnboardingError("Run run_onboarding for this merchant first.")
        return state


def serve(stdin: BinaryIO, stdout: BinaryIO) -> None:
    session = Session()
    while True:
        message = read_message(stdin)
        if message is None:
            return
        response = handle(session, message)
        if response is not None:
            write_message(stdout, response)


def handle(session: Session, message: dict[str, Any]) -> dict[str, Any] | None:
    method = message.get("method")
    msg_id = message.get("id")
    params = message.get("params") or {}
    if method == "initialize":
        requested = str(params.get("protocolVersion") or PROTOCOL_VERSIONS[0])
        version = requested if requested in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]
        return _result(
            msg_id,
            {
                "protocolVersion": version,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "open-onboarding", "version": __version__},
            },
        )
    if method in {"notifications/initialized", "initialized"}:
        return None
    if method == "ping":
        return _result(msg_id, {})
    if method == "tools/list":
        return _result(msg_id, {"tools": TOOLS})
    if method == "tools/call":
        name = str(params.get("name") or "")
        arguments = params.get("arguments") or {}
        try:
            payload = session.call(name, arguments)
            return _result(msg_id, {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}], "isError": False})
        except (OpenOnboardingError, KeyError) as exc:
            return _result(msg_id, {"content": [{"type": "text", "text": str(exc)}], "isError": True})
    if msg_id is None:
        return None
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"method not found: {method}"}}


def read_message(stream: BinaryIO) -> dict[str, Any] | None:
    line = stream.readline()
    if line == b"":
        return None
    if line.lower().startswith(b"content-length:"):
        length = int(line.split(b":", 1)[1].strip())
        while True:
            header = stream.readline()
            if header in (b"\r\n", b"\n", b""):
                break
        body = stream.read(length)
        if len(body) != length:
            return None
        return json.loads(body.decode())
    stripped = line.strip()
    if not stripped:
        return read_message(stream)
    return json.loads(stripped.decode())


def write_message(stream: BinaryIO, payload: dict[str, Any]) -> None:
    body = json.dumps(payload).encode()
    stream.write(f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
    stream.flush()


def _result(msg_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def _merchant(args: dict[str, Any]) -> str:
    merchant_id = args.get("merchant_id")
    if not isinstance(merchant_id, str) or not merchant_id:
        raise OpenOnboardingError("merchant_id is required")
    if merchant_id not in MERCHANT_IDS:
        raise OpenOnboardingError(f"unknown merchant {merchant_id}")
    return merchant_id


def _approval(role: str, args: dict[str, Any]) -> ApprovalRecord:
    actor = args.get("actor_id")
    decisions = args.get("decisions")
    if not isinstance(actor, str) or not actor.strip():
        raise OpenOnboardingError("actor_id is required")
    if not isinstance(decisions, list):
        raise OpenOnboardingError("decisions must be a list")
    resolutions = args.get("flag_resolutions") or {}
    if not isinstance(resolutions, dict):
        raise OpenOnboardingError("flag_resolutions must be an object")
    at = args.get("at") or "2026-12-16T09:30:00Z"
    return ApprovalRecord.model_validate(
        {
            "actor_role": role,
            "actor_id": actor,
            "decisions": decisions,
            "flag_resolutions": resolutions,
            "confirmed": True,
            "at": at,
        }
    )


def main() -> int:
    serve(sys.stdin.buffer, sys.stdout.buffer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
