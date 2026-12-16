"""Errors the engine raises. Messages must stay free of API keys."""


class OpenOnboardingError(Exception):
    """Base error for the package."""


class ToolError(OpenOnboardingError):
    """A tool was called with bad arguments or before its inputs existed."""


class ApprovalError(ToolError):
    """Publish or an approval step was refused."""


class ProviderError(OpenOnboardingError):
    """A bring-your-own-key model call failed. The message must not contain the key."""
