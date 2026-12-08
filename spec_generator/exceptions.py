"""Domain exceptions.

Every error raised on purpose by this package derives from ``SpecGeneratorError``
so the HTTP layer can translate them to status codes in a single place.
Messages are written to be safe to show to the end user; low-level details
belong in the exception chain (``raise ... from exc``) and in the logs.
"""


class SpecGeneratorError(Exception):
    """Base class for all expected application errors."""


class ConfigurationError(SpecGeneratorError):
    """Required configuration is missing or invalid."""


class ValidationError(SpecGeneratorError):
    """The request payload is malformed."""


class WorkItemNotFoundError(SpecGeneratorError):
    """The Azure DevOps work item does not exist (or is not accessible)."""


class AdoConnectionError(SpecGeneratorError):
    """The Azure DevOps MCP server could not be reached or timed out."""


class SpecGenerationError(SpecGeneratorError):
    """The LLM call failed or returned unusable output."""


class InvalidSpecFilenameError(SpecGeneratorError):
    """The spec filename does not follow the generated naming scheme."""


class SpecNotFoundError(SpecGeneratorError):
    """The spec file to overwrite does not exist."""
