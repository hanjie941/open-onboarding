"""JSON state files. One merchant, one file, under a directory the caller chooses."""

from __future__ import annotations

import re
from pathlib import Path

from open_onboarding.errors import ToolError
from open_onboarding.schemas import OnboardingState

_MERCHANT_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


class StateStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def path_for(self, merchant_id: str) -> Path:
        if not _MERCHANT_ID.fullmatch(merchant_id):
            raise ToolError(f"merchant id must be a short slug, got {merchant_id!r}")
        return self.root / f"{merchant_id}.json"

    def save(self, state: OnboardingState) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.path_for(state.merchant_id)
        path.write_text(state.model_dump_json(indent=2) + "\n", encoding="utf-8")
        return path

    def load(self, merchant_id: str) -> OnboardingState:
        path = self.path_for(merchant_id)
        if not path.is_file():
            raise ToolError(f"no saved state for {merchant_id}")
        return OnboardingState.model_validate_json(path.read_text(encoding="utf-8"))
