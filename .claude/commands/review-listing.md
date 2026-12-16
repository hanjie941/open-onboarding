# Review a listing and try to publish

Follow the "Approvals" section of `AGENTS.md`.

1. Read `.onboarding-state/<merchant>.json`. If it is missing, run `open-onboarding run` for that merchant first.
2. Ops decides every kept field: approve, edit, or reject. An edit cannot introduce a number that is not in the packet.
3. `open-onboarding approve ops` with the contact still waiting.
4. `open-onboarding approve merchant` with `--actor` set to the packet contact.
5. `open-onboarding publish`. If it refuses, quote the blockers and stop. Do not set `published` by hand.
6. A prohibited offer can be withdrawn by the merchant. A missing licence cannot.
