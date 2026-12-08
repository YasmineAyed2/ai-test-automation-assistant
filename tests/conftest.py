"""Shared fixtures: the web layer is tested against a fake service, never real I/O."""

from __future__ import annotations

import pytest

from spec_generator import create_app
from spec_generator.exceptions import SpecNotFoundError, WorkItemNotFoundError
from spec_generator.models import GeneratedSpec


class FakeSpecService:
    """Stands in for SpecService so route tests need no Azure DevOps / OpenAI."""

    def __init__(self) -> None:
        self.saved: list[tuple[str, str]] = []

    def generate_from_test_case(self, test_case_id: int) -> GeneratedSpec:
        if test_case_id == 404:
            raise WorkItemNotFoundError("Test case 404 was not found.")
        return GeneratedSpec(
            test_case_id=test_case_id,
            title="Login works",
            filename=f"TC-{test_case_id}-login-works.spec.ts",
            code="// generated",
            project="Demo",
        )

    def save_reviewed_spec(self, filename: str, code: str) -> None:
        if filename == "TC-1-missing.spec.ts":
            raise SpecNotFoundError("not found")
        self.saved.append((filename, code))


@pytest.fixture
def fake_service() -> FakeSpecService:
    return FakeSpecService()


@pytest.fixture
def client(fake_service):
    app = create_app(service=fake_service)
    app.testing = False  # exercise the real error handlers
    return app.test_client()
