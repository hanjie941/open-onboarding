"""Command line for the local engine. The web walkthrough does not call this."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from open_onboarding import __version__
from open_onboarding.approvals import apply_merchant_confirmation, apply_ops_review, publish
from open_onboarding.demo import export_examples, run_demo, write_web_fixture
from open_onboarding.demo_data import MERCHANT_IDS, packet_for, proposals_for
from open_onboarding.dotenv import load_dotenv
from open_onboarding.errors import OpenOnboardingError
from open_onboarding.orchestrator import run_pipeline
from open_onboarding.providers import provider_from_env
from open_onboarding.schemas import ApprovalRecord, MerchantPacket, OnboardingState
from open_onboarding.state_store import StateStore


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(prog="open-onboarding", description="Quote-checked merchant onboarding demo.")
    parser.add_argument("--version", action="version", version=f"open-onboarding {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    demo = sub.add_parser("demo", help="Replay the bundled merchants. No API key.")
    demo.add_argument("--merchant", default="all", choices=[*MERCHANT_IDS, "all"])
    demo.add_argument("--json", action="store_true")
    demo.add_argument("--state-dir", type=Path)

    run = sub.add_parser("run", help="Run the pipeline and stop before human approval.")
    run.add_argument("--merchant", choices=MERCHANT_IDS)
    run.add_argument("--packet", type=Path)
    run.add_argument("--byok", action="store_true")
    run.add_argument("--provider", choices=["openai", "anthropic", "gemini"], default="openai")
    run.add_argument("--state-dir", type=Path, default=Path(".onboarding-state"))

    approve = sub.add_parser("approve", help="Record an ops review or a merchant confirmation.")
    approve.add_argument("role", choices=["ops", "merchant"])
    approve.add_argument("--merchant", required=True)
    approve.add_argument("--actor", required=True)
    approve.add_argument("--decisions", type=Path, required=True)
    approve.add_argument("--at", required=True, help="ISO-8601 timestamp, for example 2026-12-16T10:00:00Z")
    approve.add_argument("--state-dir", type=Path, default=Path(".onboarding-state"))

    publish_cmd = sub.add_parser("publish", help="Publish only when both approvals are recorded and blockers are clear.")
    publish_cmd.add_argument("--merchant", required=True)
    publish_cmd.add_argument("--state-dir", type=Path, default=Path(".onboarding-state"))

    sub.add_parser("mcp", help="Start the stdio MCP server.")

    export = sub.add_parser("export-fixture", help="Rewrite examples/demo and the web fixture from the engine.")
    export.add_argument("--examples", type=Path, default=Path("examples/demo"))
    export.add_argument("--web", type=Path, default=Path("web/src/demo/fixture.json"))

    args = parser.parse_args(argv)
    try:
        if args.cmd == "demo":
            return _demo(args)
        if args.cmd == "run":
            return _run(args)
        if args.cmd == "approve":
            return _approve(args)
        if args.cmd == "publish":
            return _publish(args)
        if args.cmd == "mcp":
            from open_onboarding.mcp_server import serve

            serve(sys.stdin.buffer, sys.stdout.buffer)
            return 0
        if args.cmd == "export-fixture":
            export_examples(args.examples)
            write_web_fixture(args.web)
            print(f"wrote {args.examples} and {args.web}")
            return 0
    except (OpenOnboardingError, KeyError, OSError, json.JSONDecodeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 2


def format_summary(state: OnboardingState) -> str:
    draft = state.draft
    lines = [
        f"{state.display_name} ({state.merchant_type.value})",
        f"  stage: {state.stage.value}",
        f"  published: {'yes' if state.published else 'no'}",
    ]
    if draft is not None:
        lines.append(f"  kept fields: {len(draft.fields)}")
        lines.append(f"  dropped fields: {len(draft.dropped_fields)}")
        lines.append(f"  flags: {len(draft.flags)}")
        for item in draft.dropped_fields:
            lines.append(f"  dropped {item.field.field_id}: {item.reason.value}")
        for flag in draft.flags:
            lines.append(f"  flag {flag.severity.value} {flag.code}")
    if state.publish_error:
        lines.append(f"  publish: {state.publish_error}")
    elif state.published:
        lines.append("  publish: ok")
    return "\n".join(lines)


def summary_dict(state: OnboardingState) -> dict:
    draft = state.draft
    return {
        "merchant_id": state.merchant_id,
        "display_name": state.display_name,
        "merchant_type": state.merchant_type.value,
        "stage": state.stage.value,
        "published": state.published,
        "dropped": [
            {"field_id": item.field.field_id, "reason": item.reason.value}
            for item in (draft.dropped_fields if draft else [])
        ],
        "flags": [{"code": flag.code, "severity": flag.severity.value} for flag in (draft.flags if draft else [])],
        "publish_error": state.publish_error,
    }


def _demo(args: argparse.Namespace) -> int:
    ids = MERCHANT_IDS if args.merchant == "all" else (args.merchant,)
    states = [run_demo(merchant_id) for merchant_id in ids]
    if args.state_dir is not None:
        store = StateStore(args.state_dir)
        for state in states:
            store.save(state)
    if args.json:
        print(json.dumps([summary_dict(state) for state in states], indent=2))
    else:
        print("\n\n".join(format_summary(state) for state in states))
    return 0


def _run(args: argparse.Namespace) -> int:
    if args.packet and args.merchant:
        raise OpenOnboardingError("pass either --packet or --merchant")
    if args.packet is None and args.merchant is None:
        raise OpenOnboardingError("pass --merchant for a bundled replay, or --packet with --byok")
    provider = None
    proposals = None
    if args.byok:
        provider = provider_from_env(args.provider)
    elif args.packet is not None:
        raise OpenOnboardingError("A custom packet needs --byok. The no-key path only replays bundled merchants.")
    if args.packet is not None:
        packet = MerchantPacket.model_validate_json(args.packet.read_text(encoding="utf-8"))
    else:
        packet = packet_for(args.merchant)
        if provider is None:
            proposals = proposals_for(args.merchant)
    state = run_pipeline(packet, proposals=proposals, provider=provider)
    path = StateStore(args.state_dir).save(state)
    print(format_summary(state))
    print(f"  state: {path}")
    return 0


def _approve(args: argparse.Namespace) -> int:
    store = StateStore(args.state_dir)
    state = store.load(args.merchant)
    payload = json.loads(args.decisions.read_text(encoding="utf-8"))
    payload["actor_role"] = args.role
    payload["actor_id"] = args.actor
    payload["at"] = args.at
    payload["confirmed"] = True
    approval = ApprovalRecord.model_validate(payload)
    if args.role == "ops":
        apply_ops_review(state, approval)
    else:
        apply_merchant_confirmation(state, approval)
    path = store.save(state)
    print(format_summary(state))
    print(f"  state: {path}")
    return 0


def _publish(args: argparse.Namespace) -> int:
    store = StateStore(args.state_dir)
    state = store.load(args.merchant)
    publish(state)
    path = store.save(state)
    print(format_summary(state))
    print(f"  state: {path}")
    return 0
