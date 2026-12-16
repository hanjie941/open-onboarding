from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "web" / "src"
BANNED = (
    "api.openai.com",
    "api.anthropic.com",
    "generativelanguage.googleapis.com",
    "fetch(",
    "XMLHttpRequest",
    "new WebSocket",
)


def test_web_source_does_not_call_a_provider_or_the_network():
    files = [path for path in ROOT.rglob("*") if path.suffix in {".ts", ".tsx", ".css"}]
    assert files, "web/src should exist"
    offenders: list[str] = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        for token in BANNED:
            if token in text:
                offenders.append(f"{path.relative_to(ROOT)} contains {token}")
    assert offenders == []
