"""Application settings, loaded once from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

from .exceptions import ConfigurationError

_REQUIRED_VARIABLES = (
    "ADO_ORG",
    "ADO_PROJECT",
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_API_KEY",
    "AZURE_OPENAI_DEPLOYMENT",
)

_DEFAULT_OPENAI_API_VERSION = "2024-10-21"
_DEFAULT_OUTPUT_DIR = "generated_specs"


@dataclass(frozen=True)
class Settings:
    """Immutable application configuration."""

    ado_org: str
    ado_project: str
    openai_endpoint: str
    openai_api_key: str = field(repr=False)  # never print secrets
    openai_deployment: str
    openai_api_version: str = _DEFAULT_OPENAI_API_VERSION
    ado_mcp_auth: str = "azcli"
    output_dir: Path = Path(_DEFAULT_OUTPUT_DIR)

    @classmethod
    def from_env(cls) -> Settings:
        """Build settings from the environment (and a local ``.env`` file).

        Raises:
            ConfigurationError: listing *all* missing variables at once.
        """
        load_dotenv()

        missing = [name for name in _REQUIRED_VARIABLES if not os.getenv(name)]
        if missing:
            raise ConfigurationError(
                "Missing required environment variables: "
                f"{', '.join(missing)}. Copy .env.example to .env and fill it in."
            )

        return cls(
            ado_org=os.environ["ADO_ORG"],
            ado_project=os.environ["ADO_PROJECT"],
            openai_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            openai_api_key=os.environ["AZURE_OPENAI_API_KEY"],
            openai_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT"],
            openai_api_version=os.getenv("AZURE_OPENAI_API_VERSION", _DEFAULT_OPENAI_API_VERSION),
            ado_mcp_auth=os.getenv("ADO_MCP_AUTH", "azcli"),
            output_dir=Path(os.getenv("SPEC_OUTPUT_DIR", _DEFAULT_OUTPUT_DIR)),
        )
