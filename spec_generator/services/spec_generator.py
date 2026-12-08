"""Turns a work item into Playwright TypeScript using Azure OpenAI."""

from __future__ import annotations

import logging
import re

from openai import AzureOpenAI, OpenAIError

from ..config import Settings
from ..exceptions import SpecGenerationError
from ..models import WorkItem
from .prompt_builder import build_messages

logger = logging.getLogger(__name__)

_TEMPERATURE = 0.2  # low: we want deterministic, conventional test code
_REQUEST_TIMEOUT_SECONDS = 120
_MAX_RETRIES = 2

_FENCED_BLOCK = re.compile(r"^```[a-zA-Z]*\n(?P<code>.*?)\n?```$", re.DOTALL)


def strip_code_fences(text: str) -> str:
    """Remove a surrounding markdown fence the model may add despite instructions."""
    text = text.strip()
    match = _FENCED_BLOCK.match(text)
    return match.group("code").strip() if match else text


class SpecGenerator:
    """Generates a spec from a work item (the only class that talks to the LLM)."""

    def __init__(self, settings: Settings, client: AzureOpenAI | None = None) -> None:
        self._deployment = settings.openai_deployment
        self._client = client or AzureOpenAI(
            azure_endpoint=settings.openai_endpoint,
            api_key=settings.openai_api_key,
            api_version=settings.openai_api_version,
            timeout=_REQUEST_TIMEOUT_SECONDS,
            max_retries=_MAX_RETRIES,
        )

    def generate(self, work_item: WorkItem) -> str:
        """Return the TypeScript source of the generated spec.

        Raises:
            SpecGenerationError: the API call failed or returned no content.
        """
        try:
            response = self._client.chat.completions.create(
                model=self._deployment,
                messages=build_messages(work_item),
                temperature=_TEMPERATURE,
            )
        except OpenAIError as exc:
            logger.exception("Azure OpenAI request failed for test case %s", work_item.id)
            raise SpecGenerationError("The AI service failed to generate the spec.") from exc

        content = response.choices[0].message.content if response.choices else None
        if not content or not content.strip():
            raise SpecGenerationError("The AI service returned an empty response.")

        return strip_code_fences(content)
