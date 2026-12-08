"""ADO -> Playwright spec generator: a small Flask app around Azure DevOps MCP and Azure OpenAI."""

from __future__ import annotations

import atexit
import logging
import threading

from flask import Flask

from .config import Settings
from .routes import bp
from .services.ado_client import AdoMcpClient
from .services.spec_generator import SpecGenerator
from .services.spec_repository import SpecRepository
from .services.spec_service import SpecService

_MAX_REQUEST_BYTES = 512 * 1024  # a spec is a few KB; reject anything unreasonable


def _build_service(settings: Settings) -> SpecService:
    return SpecService(
        ado_client=AdoMcpClient(settings),
        generator=SpecGenerator(settings),
        repository=SpecRepository(settings.output_dir),
        project=settings.ado_project,
    )


def create_app(
    settings: Settings | None = None,
    *,
    service: SpecService | None = None,
    warm_up: bool = False,
) -> Flask:
    """Application factory.

    Args:
        settings: Explicit settings; defaults to ``Settings.from_env()``.
        service: Inject a ready-made service (used by tests to avoid real I/O).
        warm_up: Start the Azure DevOps MCP session in the background so the
            first user request does not pay the start-up cost.
    """
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = _MAX_REQUEST_BYTES

    if service is None:
        service = _build_service(settings or Settings.from_env())
        atexit.register(service.shutdown)
    app.extensions["spec_service"] = service
    app.register_blueprint(bp)

    if warm_up:
        threading.Thread(target=service.warm_up, name="mcp-warm-up", daemon=True).start()

    return app
