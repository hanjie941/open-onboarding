# CLAUDE.md

Guidance for Claude Code in this repository. The full workflow lives in [`AGENTS.md`](AGENTS.md). Read it first. Slash commands:

- `/onboard`: replay the bundled merchants, or run one merchant and stop before approval.
- `/review-listing`: record ops review, then merchant confirmation, then try publish. Leave a refusal as a refusal.

Key rules:

- `open-onboarding demo` needs no key. Use it first.
- Ops reviews every field before the merchant confirms. Publish goes through `open-onboarding publish` and can refuse.
- Every field and flag needs an exact `source_quote`. Do not invent one.
- Never print or commit an API key. The web walkthrough must not call a model or an MCP server.
- Merchants, reviewers, and the Lantern Exchange rules are fictional.

Development: `pip install -e ".[dev]" && pytest && ruff check src tests evals`. Web: `cd web && npm ci && npm test && npm run typecheck && npm run build`.
