"""Plain data models and the parsing of raw Azure DevOps payloads."""

from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from typing import Any

# Azure DevOps field reference names requested from the work item.
FIELD_TITLE = "System.Title"
FIELD_DESCRIPTION = "System.Description"
FIELD_STEPS = "Microsoft.VSTS.TCM.Steps"
FIELD_ACCEPTANCE_CRITERIA = "Microsoft.VSTS.Common.AcceptanceCriteria"

REQUESTED_FIELDS = [FIELD_TITLE, FIELD_DESCRIPTION, FIELD_STEPS, FIELD_ACCEPTANCE_CRITERIA]

_TAG_PATTERN = re.compile(r"<[^>]+>")
_WHITESPACE_PATTERN = re.compile(r"\s+")


def strip_html(text: str | None) -> str:
    """Convert an HTML fragment to single-spaced plain text."""
    if not text:
        return ""
    text = _TAG_PATTERN.sub(" ", text)
    text = html.unescape(text)
    text = _TAG_PATTERN.sub(" ", text)  # tags that were entity-escaped in the source
    return _WHITESPACE_PATTERN.sub(" ", text).strip()


def format_steps(steps_xml: str | None) -> str:
    """Render ADO's ``<steps>`` XML as a numbered action / expected-result list.

    Falls back to plain-text stripping when the value is not valid steps XML.
    """
    if not steps_xml:
        return ""
    try:
        root = ET.fromstring(steps_xml)
    except ET.ParseError:
        return strip_html(steps_xml)

    lines: list[str] = []
    for index, step in enumerate(root.iter("step"), start=1):
        texts = [strip_html(node.text) for node in step.findall("parameterizedString")]
        action = texts[0] if texts else ""
        expected = texts[1] if len(texts) > 1 else ""
        line = f"{index}. {action}".rstrip()
        if expected:
            line += f"\n   Expected: {expected}"
        lines.append(line)

    return "\n".join(lines) if lines else strip_html(steps_xml)


@dataclass(frozen=True)
class WorkItem:
    """The subset of an ADO test case needed to generate a spec."""

    id: int
    title: str
    description: str = ""
    steps: str = ""
    acceptance_criteria: str = ""

    @classmethod
    def from_ado_payload(cls, payload: dict[str, Any]) -> WorkItem:
        fields = payload.get("fields", {})
        return cls(
            id=int(payload["id"]),
            title=fields.get(FIELD_TITLE) or "Untitled test case",
            description=strip_html(fields.get(FIELD_DESCRIPTION)),
            steps=format_steps(fields.get(FIELD_STEPS)),
            acceptance_criteria=strip_html(fields.get(FIELD_ACCEPTANCE_CRITERIA)),
        )


@dataclass(frozen=True)
class GeneratedSpec:
    """A generated (and persisted) Playwright spec."""

    test_case_id: int
    title: str
    filename: str
    code: str
    project: str

    def to_dict(self) -> dict[str, Any]:
        """JSON shape returned by the API and consumed by the frontend."""
        data = asdict(self)
        return {
            "id": data["test_case_id"],
            "title": data["title"],
            "filename": data["filename"],
            "spec": data["code"],
            "project": data["project"],
        }
