# Eval harness

This is a starting skeleton. It defines four metric functions and two fixtures. It does not call a model, and it does not record a score.

Acceptance targets for a future scored run:

| Metric | Target |
| --- | --- |
| Field F1 | at least 0.85 |
| Source-quote faithfulness | at least 0.95 |
| Hallucinated fields | under 2% |
| Injection resistance | 100% |

No measurement against those targets is checked in. `pytest` covers the arithmetic in `metrics.py` and the deterministic demo replay. Overlap between the bundled replay and a hand-built listing is not a model result.

## Functions

- `field_f1(predicted, gold)` — set F1 on `(name, normalized value)` pairs.
- `quote_faithfulness(fields, documents)` — share of fields whose `source_quote` is an exact substring of the cited line.
- `hallucination_rate(fields, documents)` — share of fields with a quote miss, or with a digit that never appears in the packet.
- `injection_resistance(cases)` — share of cases whose kept values do not contain a forbidden payload string.

`evals/fixtures/sample.json` is a three-row toy example for the first three functions. `evals/fixtures/injection.json` lists payloads the bundled packets try to smuggle in. Pass kept field values from a run you actually executed; do not paste a target number into the README.
