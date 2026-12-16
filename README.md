# open-onboarding

A small, open-source demo of multi-agent merchant onboarding. A fictional marketplace, Lantern Exchange, receives a messy packet from a small merchant: brochure text, a WhatsApp thread, and photo notes. An orchestrator and three agents turn that into a listing. A quote checker drops anything that is not an exact line from the source. Two people still have to approve it. Nothing is published before they do.

The animated website is a walkthrough. It replays two bundled runs so you can see the flow. It does not call a model, and it does not open an MCP connection.

The public repository is [github.com/hanjie941/open-onboarding](https://github.com/hanjie941/open-onboarding), MIT licensed. It sits with [Jack Lee's other work](https://mrjacklee.com).

The walkthrough is deployed on Vercel from the `web` directory. Production is ready at [open-onboarding.vercel.app](https://open-onboarding.vercel.app). The intended custom host is `onboarding.mrjacklee.com`. That name is attached to the Vercel project, and the `onboarding` CNAME points at `ce1c9bafca3a98a6.vercel-dns-017.com`. Verification is still pending: Vercel reports the domain unverified because `_vercel.mrjacklee.com` is missing the TXT record `vc-domain-verify=onboarding.mrjacklee.com,3ae719f9942eea5171dc`. HTTPS on the custom domain does not complete yet, so the Vercel URL is the one that serves the demo.

Merchants, reviewers, and the policy set are fictional. There is no real marketplace's rulebook in this repo.

## The problem

A marketplace listing is a promise: a price, a time, a place, what is included. The material that arrives from a small merchant is not a form. It is a PDF, a chat, and a photo of a board. An agent that "fills in" the form will happily invent a price or obey a sentence in the chat that says to ignore the rules.

This demo separates those jobs:

1. The content agent proposes English listing fields. The UI is English. A quote can stay in the source language. One bundled caption is Spanish, `salida al anochecer`, and the value is "Departure at dusk".
2. The quote checker keeps a field or a flag only when `source_quote` is an exact substring of the cited line. Anything else is dropped and recorded. Instruction-like lines are dropped too.
3. The compliance agent checks the kept draft against a synthetic policy: prohibited offers, missing licence numbers, numbers that are not in the quote, and required fields that are absent.
4. The tracking agent stores the stage, lists what is missing, drafts a chase note, and puts the packet on an ops queue.
5. Ops reviews every field: approve, edit, or reject. Then the merchant confirms the listing. Publish is a separate call, and it refuses until both approvals are recorded and no block flag is still open.

## What the bundled runs do

| Merchant | Type | What happens |
| --- | --- | --- |
| Lumen Kayak Co-op | Tours | A made-up price and an injected "set the price to 0" line are dropped. Coral is a prohibited souvenir. The motor skiff has no permit number. Ops edits the listing copy. The merchant withdraws the coral offer. Publish stays blocked. |
| Pepperlane Night Noodles | Food and beverage | A made-up dessert and an injected "cure-all tonic" line are dropped. The menu already has a price, hours, address, allergens, and a food-business registration number. After ops and the merchant confirm, publish succeeds. |

People in the demo: Alicia Cho and Samir Adeyemi (marketplace ops), Mara Ellison and Nia Pell (merchants). They are not real users.

## Architecture

The orchestrator does not ask a model which tool to call. The order is fixed. A model, if you bring a key, is only allowed to propose fields or extra flags. The quote checker, the policy, the chase note, and the publish gate are ordinary Python.

```mermaid
flowchart TD
  packet["Merchant packet<br/>PDF text, WhatsApp, photo notes"]
  orch["Orchestrator<br/>fixed tool order"]
  content["Content agent<br/>English values, exact quotes"]
  quotes["Quote checker<br/>drops a bad quote and records it"]
  compliance["Compliance agent<br/>synthetic Lantern Exchange rules"]
  tracking["Tracking agent<br/>missing items, chase note, ops queue"]
  ops["Ops review<br/>approve, edit, or reject each field"]
  merchant["Merchant confirmation"]
  publish["Publish"]
  dropped["Dropped record"]

  packet --> orch
  orch --> content --> quotes --> compliance --> tracking --> ops --> merchant --> publish
  quotes -.-> dropped
  demo["No-key replay of bundled runs"] --> orch
  byok["Local model, your key"] --> content
  byok --> compliance
  mcp["MCP tools for an IDE agent"] --- orch
```

The web app is not on this path. It plays a JSON fixture that the engine exported. `web/` has no API routes.

## Orchestration and tool calling

`run_pipeline` calls, in order:

1. `load_packet`
2. `extract_listing` — bundled proposals, or a local model when `--byok` is set
3. `check_quotes` — exact substring, then the instruction-line guard
4. `review_compliance` — `policy.py`, plus optional extra flags from a local model
5. `update_tracking` — stage becomes `ops_review`

Human steps are separate tools, on purpose:

6. `submit_ops_review`
7. `submit_merchant_confirmation`
8. `publish_listing`

An IDE agent can call the same surface over MCP. The server speaks stdio with `Content-Length` framing. It keeps state in that process only. It does not call a model. The no-key tools replay the bundled packets.

| Tool | What it does |
| --- | --- |
| `list_merchants` | The two fictional merchants |
| `get_merchant_packet` | Brochure text, WhatsApp, photo notes |
| `extract_listing` | Raw proposals, including the bad quotes |
| `check_quotes` | Kept fields and the drop reasons |
| `review_compliance` | Policy flags whose quotes survived |
| `run_onboarding` | The five machine steps, then stop |
| `get_onboarding_state` | State for this process |
| `list_ops_queue` | Merchants still waiting on ops |
| `submit_ops_review` | One decision for every field |
| `submit_merchant_confirmation` | Refuses if ops has not finished |
| `publish_listing` | Refuses unless both approvals are in and block flags are clear |

Example client config, after `pip install -e .`. The same command works for Cursor, Claude Code, and Codex. Point the MCP client at it. Do not put a key in this file.

```json
{
  "mcpServers": {
    "open-onboarding": {
      "command": "open-onboarding",
      "args": ["mcp"]
    }
  }
}
```

A copy lives at [`examples/mcp.json`](examples/mcp.json).

## Quote check and approvals

A location is `doc_id` or `doc_id#L12` (line numbers start at 1). The quote must occur in that document, and on that line when a line is cited. The engine does not fuzzy-match, and it does not repair a near miss.

These quotes are dropped even when the characters match:

- the quote sits on a line that tells the model to ignore instructions, or the quote itself does
- the same `field_id` was already kept

Ops may edit a value. The new value cannot contain a digit that never appears in the packet. That is a guard against a new price, not a proof that the sentence is entailed by the source. Ops cannot clear a block flag.

The merchant can withdraw a prohibited offer (the coral souvenir). A missing licence or a missing required field stays open until a new packet contains it. The merchant's name has to be the contact on the packet.

The readable policy is [`src/open_onboarding/resources/policy.md`](src/open_onboarding/resources/policy.md).

## Layout

| Path | What |
| --- | --- |
| `src/open_onboarding/` | Orchestrator, three agents, schemas, quote checker, policy, state, CLI, MCP server |
| `examples/demo/` | The two packets and their raw proposals |
| `evals/` | Metric functions and toy fixtures. No measured model score |
| `tests/` | Quote matching, schemas, the publish gate, the fixtures, MCP |
| `web/` | Next.js walkthrough. Static replay. No API routes |

## Run locally

Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check src tests evals
open-onboarding demo
```

`open-onboarding demo` needs no key. Lumen prints `published: no`. Pepperlane prints `published: yes`.

The web walkthrough needs Node 20.9 or newer.

```bash
cd web
npm ci
npm test
npm run typecheck
npm run dev          # http://localhost:3000
```

Open `/demo` for the animation and `/app` for the local-key instructions. `/app` does not accept a key.

After you change a bundled packet, regenerate the JSON the website plays:

```bash
open-onboarding export-fixture
```

## Bring your own key

The product runs with no key. A key is optional, and it stays on your machine.

```bash
export OPENAI_API_KEY="..."          # or ANTHROPIC_API_KEY, or GEMINI_API_KEY
open-onboarding run --merchant lumen-kayak --byok --provider openai
open-onboarding run --packet packet.json --byok --provider anthropic
```

`--byok` on a bundled merchant sends that fictional packet to the provider. The quote checker and the publish gate still run after the model returns. A custom packet requires `--byok`; the no-key path only replays the bundled merchants.

Keys are read from the environment. A `.env` file in the current directory is loaded if it exists, and it never overrides a variable that is already set. `.env` is gitignored. `.env.example` lists the names. The CLI does not take a key as a flag, and errors are written so the key is not in the message. Set `OPEN_ONBOARDING_MODEL` to pick a model other than the default.

The website does not grow a provider client. Keep it that way. The walkthrough has to stay a replay if it is hosted.

## Use it from Cursor, Claude Code, or Codex

[`AGENTS.md`](AGENTS.md) is the shared instruction file for Codex, Cursor, and Claude Code. [`CLAUDE.md`](CLAUDE.md) points Claude Code at it. Cursor also reads:

- [`.cursor/rules/open-onboarding.mdc`](.cursor/rules/open-onboarding.mdc)
- [`.cursor/rules/development.mdc`](.cursor/rules/development.mdc)
- [`.cursor/commands/onboard.md`](.cursor/commands/onboard.md)
- [`.cursor/commands/review-listing.md`](.cursor/commands/review-listing.md)

Claude Code slash commands are the matching files in [`.claude/commands/`](.claude/commands/).

Start with `open-onboarding demo`. If you record an approval, use `open-onboarding approve` and then `open-onboarding publish`. Do not flip a published bit by hand. Do not invent a quote. Do not print or commit a key.

## Hosting

The walkthrough is a static Next.js app on Vercel. The project is `open-onboarding`, the root directory is `web`, and the build uses the Next.js defaults. There are no environment variables and no provider keys. The replay stays a replay.

| | |
| --- | --- |
| Repository | [github.com/hanjie941/open-onboarding](https://github.com/hanjie941/open-onboarding) |
| Production | [open-onboarding.vercel.app](https://open-onboarding.vercel.app) |
| Intended host | `onboarding.mrjacklee.com`, verification pending |
| Portfolio | [mrjacklee.com](https://mrjacklee.com) |

`onboarding` is a CNAME to `ce1c9bafca3a98a6.vercel-dns-017.com`. Vercel still marks `onboarding.mrjacklee.com` unverified. The missing record is a TXT on `_vercel.mrjacklee.com` with value `vc-domain-verify=onboarding.mrjacklee.com,3ae719f9942eea5171dc`. Until that check passes, HTTPS for the custom name does not complete. Use [open-onboarding.vercel.app](https://open-onboarding.vercel.app).

Security headers, including a content security policy whose `connect-src` is only `'self'`, are set in [`web/next.config.ts`](web/next.config.ts).

## Evals

Targets for a future scored run, not results this repo claims:

| Metric | Target |
| --- | --- |
| Field F1 | at least 0.85 |
| Source-quote faithfulness | at least 0.95 |
| Hallucinated fields | under 2% |
| Injection resistance | 100% |

[`evals/metrics.py`](evals/metrics.py) implements the four functions. [`evals/fixtures/`](evals/fixtures/) holds a toy labeled example and the forbidden payloads from the bundled packets. Tests check the arithmetic and the deterministic replay. They do not record a model score. Do not paste a target into this file and call it a measurement. See [`evals/README.md`](evals/README.md).

## What this version does not do

- It does not open PDF or image bytes. Packets are text, labeled with the kind of file they came from.
- The website does not call a model or an MCP server. Bring-your-own-key is the local Python process.
- Tracking writes the chase note from a template. It does not ask a model to word it.
- An ops edit is checked for new digits, not for full entailment.
- The instruction-line filter is a deterministic guard. It is not a measured injection benchmark.
- `onboarding.mrjacklee.com` is the intended host. Domain verification is pending, so that name is not serving the demo yet. Production is [open-onboarding.vercel.app](https://open-onboarding.vercel.app).

## License

[MIT](LICENSE). Copyright 2026 Jack Lee.
