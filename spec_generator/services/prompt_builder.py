"""Builds the chat messages sent to the LLM."""

from __future__ import annotations

from functools import cache
from pathlib import Path

from ..models import WorkItem

_SYSTEM_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "system_prompt.md"
_EMPTY = "(none)"


@cache
def load_system_prompt() -> str:
    """Read the system prompt once; it lives in a file so it can be reviewed and diffed."""
    return _SYSTEM_PROMPT_PATH.read_text(encoding="utf-8").strip()


def build_user_prompt(work_item: WorkItem) -> str:
    return (
        f"Test Case ID: {work_item.id}\n"
        f"Title: {work_item.title}\n\n"
        f"Description:\n{work_item.description or _EMPTY}\n\n"
        f"Steps:\n{work_item.steps or _EMPTY}\n\n"
        f"Acceptance Criteria:\n{work_item.acceptance_criteria or _EMPTY}\n"
    )


def build_messages(work_item: WorkItem) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": load_system_prompt()},
        {"role": "user", "content": build_user_prompt(work_item)},
    ]
