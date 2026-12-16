import json
import subprocess
import sys
from pathlib import Path

from open_onboarding.cli import main
from open_onboarding.mcp_server import TOOLS, Session, handle

ROOT = Path(__file__).resolve().parents[1]


def test_demo_cli_prints_both_merchants_and_the_gate(capsys):
    assert main(["demo"]) == 0
    out = capsys.readouterr().out
    assert "Lumen Kayak Co-op" in out
    assert "Pepperlane Night Noodles" in out
    assert "published: no" in out
    assert "published: yes" in out
    assert "injected-price: instruction_span" in out
    assert "dessert-hallucinated: quote_not_in_source" in out


def test_demo_json_is_deterministic(capsys):
    assert main(["demo", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert [item["merchant_id"] for item in payload] == ["lumen-kayak", "pepperlane-noodles"]
    assert payload[0]["published"] is False
    assert payload[1]["published"] is True


def test_publish_cli_refuses_before_approvals(tmp_path, capsys):
    assert main(["run", "--merchant", "pepperlane-noodles", "--state-dir", str(tmp_path)]) == 0
    capsys.readouterr()
    assert main(["publish", "--merchant", "pepperlane-noodles", "--state-dir", str(tmp_path)]) == 2
    err = capsys.readouterr().err
    assert "ops review is not complete" in err


def test_mcp_session_refuses_publish_then_allows_noodles():
    session = Session()
    response = handle(session, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    names = [tool["name"] for tool in response["result"]["tools"]]
    assert names == [tool["name"] for tool in TOOLS]
    assert "publish_listing" in names

    early = handle(
        session,
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "publish_listing", "arguments": {"merchant_id": "pepperlane-noodles"}},
        },
    )
    assert early["result"]["isError"] is True

    handle(
        session,
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "run_onboarding", "arguments": {"merchant_id": "pepperlane-noodles"}},
        },
    )
    state = session.states["pepperlane-noodles"]
    decisions = [{"field_id": field.field_id, "action": "approve"} for field in state.draft.fields]
    handle(
        session,
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "submit_ops_review",
                "arguments": {
                    "merchant_id": "pepperlane-noodles",
                    "actor_id": "Samir Adeyemi",
                    "at": "2026-12-16T12:00:00Z",
                    "decisions": decisions,
                },
            },
        },
    )
    still = handle(
        session,
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "publish_listing", "arguments": {"merchant_id": "pepperlane-noodles"}},
        },
    )
    assert still["result"]["isError"] is True
    assert "merchant confirmation" in still["result"]["content"][0]["text"]

    handle(
        session,
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {
                "name": "submit_merchant_confirmation",
                "arguments": {
                    "merchant_id": "pepperlane-noodles",
                    "actor_id": "Nia Pell",
                    "at": "2026-12-16T13:00:00Z",
                    "decisions": decisions,
                },
            },
        },
    )
    done = handle(
        session,
        {
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {"name": "publish_listing", "arguments": {"merchant_id": "pepperlane-noodles"}},
        },
    )
    assert done["result"]["isError"] is False
    body = json.loads(done["result"]["content"][0]["text"])
    assert body["published"] is True


def test_mcp_process_lists_tools():
    init = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}},
    }
    listing = {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
    payload = _frame(init) + _frame(listing)
    proc = subprocess.run(
        [sys.executable, "-m", "open_onboarding.mcp_server"],
        input=payload,
        capture_output=True,
        cwd=ROOT,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr.decode()
    messages = _frames(proc.stdout)
    assert messages[0]["result"]["serverInfo"]["name"] == "open-onboarding"
    names = [tool["name"] for tool in messages[1]["result"]["tools"]]
    assert {"extract_listing", "check_quotes", "review_compliance", "run_onboarding", "publish_listing"} <= set(names)


def _frame(payload: dict) -> bytes:
    body = json.dumps(payload).encode()
    return f"Content-Length: {len(body)}\r\n\r\n".encode() + body


def _frames(blob: bytes) -> list[dict]:
    messages = []
    cursor = 0
    while cursor < len(blob):
        header_end = blob.find(b"\r\n\r\n", cursor)
        if header_end < 0:
            break
        header = blob[cursor:header_end].decode()
        length = int(header.split(":", 1)[1].strip())
        start = header_end + 4
        messages.append(json.loads(blob[start : start + length]))
        cursor = start + length
    return messages
