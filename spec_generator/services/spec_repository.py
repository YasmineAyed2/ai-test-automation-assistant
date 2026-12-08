"""Persistence of generated specs on the local filesystem."""

from __future__ import annotations

import os
import re
from pathlib import Path

from ..exceptions import InvalidSpecFilenameError, SpecNotFoundError

_MAX_SLUG_LENGTH = 60
_FALLBACK_SLUG = "test-case"

# The only filenames this repository will ever write: TC-<id>-<slug>.spec.ts
SPEC_FILENAME_PATTERN = re.compile(r"^TC-\d+-[a-z0-9-]+\.spec\.ts$")


def slugify(text: str, max_length: int = _MAX_SLUG_LENGTH) -> str:
    """Lowercase, hyphen-separated, ASCII-only slug (never empty)."""
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return slug[:max_length].strip("-") or _FALLBACK_SLUG


def build_filename(test_case_id: int, title: str) -> str:
    return f"TC-{test_case_id}-{slugify(title)}.spec.ts"


class SpecRepository:
    """Reads and writes spec files inside a single directory."""

    def __init__(self, directory: Path) -> None:
        self._directory = Path(directory)

    def save_new(self, test_case_id: int, title: str, code: str) -> Path:
        """Write a freshly generated spec (replacing any earlier one for the same test case)."""
        self._directory.mkdir(parents=True, exist_ok=True)
        path = self._directory / build_filename(test_case_id, title)
        self._write(path, code)
        return path

    def overwrite(self, filename: str, code: str) -> Path:
        """Replace an existing spec with human-reviewed content.

        Only files that match the generated naming scheme and already exist
        can be overwritten, which also rules out path traversal.
        """
        if not SPEC_FILENAME_PATTERN.fullmatch(filename):
            raise InvalidSpecFilenameError("Invalid spec filename.")

        path = self._directory / filename
        if not path.is_file():
            raise SpecNotFoundError(f"Spec file '{filename}' was not found on the server.")

        self._write(path, code)
        return path

    @staticmethod
    def _write(path: Path, code: str) -> None:
        """Atomic write: a crash mid-write can never leave a truncated spec behind."""
        temp_path = path.with_name(path.name + ".tmp")
        temp_path.write_text(code.rstrip("\n") + "\n", encoding="utf-8", newline="\n")
        os.replace(temp_path, path)
