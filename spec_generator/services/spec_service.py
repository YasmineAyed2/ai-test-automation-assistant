"""Use cases of the application, independent of HTTP."""

from __future__ import annotations

import logging

from ..exceptions import ValidationError
from ..models import GeneratedSpec
from .ado_client import AdoMcpClient
from .spec_generator import SpecGenerator
from .spec_repository import SpecRepository

logger = logging.getLogger(__name__)


class SpecService:
    """Orchestrates fetch -> generate -> persist."""

    def __init__(
        self,
        ado_client: AdoMcpClient,
        generator: SpecGenerator,
        repository: SpecRepository,
        project: str,
    ) -> None:
        self._ado_client = ado_client
        self._generator = generator
        self._repository = repository
        self._project = project

    def generate_from_test_case(self, test_case_id: int) -> GeneratedSpec:
        work_item = self._ado_client.fetch_work_item(test_case_id)
        code = self._generator.generate(work_item)
        path = self._repository.save_new(work_item.id, work_item.title, code)
        logger.info("Generated %s", path.name)

        return GeneratedSpec(
            test_case_id=work_item.id,
            title=work_item.title,
            filename=path.name,
            code=code,
            project=self._project,
        )

    def save_reviewed_spec(self, filename: str, code: str) -> None:
        if not code.strip():
            raise ValidationError("Spec content cannot be empty.")
        self._repository.overwrite(filename, code)
        logger.info("Saved reviewed spec %s", filename)

    def warm_up(self) -> None:
        """Open the MCP session ahead of the first request."""
        self._ado_client.start()

    def shutdown(self) -> None:
        self._ado_client.stop()
