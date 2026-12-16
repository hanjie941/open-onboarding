# AGENTS.md

Instructions for AI coding agents (Cursor, Claude Code, Codex, and other agentic CLIs) working in this repository, either using open-onboarding or developing it.

## Using the engine

The no-key path is the default. It replays two fictional merchants and does not call a model.

```bash
pip install -e ".[dev]"
open-onboarding demo
open-onboarding demo --json
```

Lumen Kayak Co-op stays unpublished. Pepperlane Night Noodles publishes only after the scripted ops review and merchant confirmation. That outcome is the product, not a failure.

### Inspect one merchant

```bash
open-onboarding run --merchant lumen-kayak --state-dir .onboarding-state
```

State lands in `.onboarding-state/<merchant-id>.json`. That directory is gitignored. Read the file. Do not invent quotes, prices, or licence numbers that are not in it.

### Approvals

Ops first, merchant second, publish last. Use the CLI. Do not edit `published` in the JSON.

1. Build a decisions file that contains every kept field. Each item is `{"field_id", "action"}` with `action` of `approve`, `edit`, or `reject`. An edit also needs `edited_value`. Flag resolutions are only for the merchant, and only a prohibited offer can be `withdrawn`.
2. `open-onboarding approve ops --merchant <id> --actor "<ops name>" --decisions decisions.json --at 2026-12-16T10:00:00Z --state-dir .onboarding-state`
3. `open-onboarding approve merchant --merchant <id> --actor "<contact name>" --decisions decisions.json --at 2026-12-16T11:00:00Z --state-dir .onboarding-state`
4. `open-onboarding publish --merchant <id> --state-dir .onboarding-state`

The merchant actor has to be the contact on the packet. If publish prints a refusal, report the blockers. Do not work around them.

### Bring your own key

Only when the user asks for a live model, and only on their machine.

```bash
export OPENAI_API_KEY="..."    # or ANTHROPIC_API_KEY, or GEMINI_API_KEY
open-onboarding run --merchant lumen-kayak --byok --provider openai
```

Never pass a key as a flag. Never print it, log it, or commit it. `.env` is gitignored. A custom packet requires `--byok`; do not pretend the no-key path can score it.

### MCP

`open-onboarding mcp` is a stdio server. It replays the bundled merchants and enforces the same publish gate. It does not call a model. Tool names are in the README. If `publish_listing` returns an error, that is the gate working.

## Developing

- Python 3.11+. Package in `src/open_onboarding`, tests in `tests/`. `pip install -e ".[dev]"`, then `pytest` and `ruff check src tests evals`. Tests must not hit the network. Provider tests pass a fake transport.
- After changing bundled packets or proposals, run `open-onboarding export-fixture` so `examples/demo/` and `web/src/demo/fixture.json` stay in step. The fixture test fails if they drift.
- Web app in `web/` (Next.js App Router, TypeScript, Tailwind): `cd web && npm ci && npm test && npm run typecheck && npm run build`.
- The website is a replay. Do not add `fetch` to a provider, an API route, or a live MCP client. `connect-src` stays `'self'`.
- Do not add real marketplace policies, real merchant data, or real people's names. Lantern Exchange is fictional.
- Do not write an eval score into the README. `evals/` is a skeleton. Targets are goals.

## Demo cast

| Name | Role |
| --- | --- |
| Alicia Cho | Marketplace ops, reviews Lumen Kayak |
| Samir Adeyemi | Marketplace ops, reviews Pepperlane |
| Mara Ellison | Merchant, Lumen Kayak Co-op |
| Nia Pell | Merchant, Pepperlane Night Noodles |
