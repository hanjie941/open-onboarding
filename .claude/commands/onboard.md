# Replay or run an onboarding

Follow the "Using the engine" section of `AGENTS.md`.

1. If the user did not ask for a live model, run `open-onboarding demo` (add `--json` when a summary is easier to read).
2. To stop before approval, run `open-onboarding run --merchant <id> --state-dir .onboarding-state` and read the state file.
3. Report kept fields, dropped fields with reasons, block flags, and whether publish would be allowed.
4. Do not invent quotes. Do not call a provider unless the user asked for `--byok` and a key is already in the environment.
5. Do not print a key.
