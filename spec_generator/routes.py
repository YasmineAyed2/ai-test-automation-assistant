"""HTTP layer: request parsing, response shaping and error mapping only."""

from __future__ import annotations

import logging
import re
from typing import Any

from flask import Blueprint, Response, current_app, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from .exceptions import (
    AdoConnectionError,
    InvalidSpecFilenameError,
    SpecGenerationError,
    SpecGeneratorError,
    SpecNotFoundError,
    ValidationError,
    WorkItemNotFoundError,
)
from .services.spec_service import SpecService

logger = logging.getLogger(__name__)

bp = Blueprint("api", __name__)

_TEST_CASE_ID_PATTERN = re.compile(r"[0-9]{1,9}", re.ASCII)

_STATUS_BY_ERROR: dict[type[SpecGeneratorError], int] = {
    ValidationError: 400,
    InvalidSpecFilenameError: 400,
    WorkItemNotFoundError: 404,
    SpecNotFoundError: 404,
    AdoConnectionError: 502,
    SpecGenerationError: 502,
}


def _service() -> SpecService:
    return current_app.extensions["spec_service"]


def _json_body() -> dict[str, Any]:
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def parse_test_case_id(value: object) -> int:
    """Accept ``183444`` or ``"183444"``; reject everything else."""
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValidationError("Please enter a numeric test case ID (e.g. 183444).")
    text = str(value).strip()
    if not _TEST_CASE_ID_PATTERN.fullmatch(text) or int(text) == 0:
        raise ValidationError("Please enter a numeric test case ID (e.g. 183444).")
    return int(text)


# ------------------------------------------------------------------- pages


@bp.get("/")
def index() -> str:
    return render_template("index.html")


@bp.get("/health")
def health() -> Response:
    return jsonify(status="ok")


# --------------------------------------------------------------------- API


@bp.post("/api/specs")
def create_spec() -> tuple[Response, int]:
    """Generate a spec for an Azure DevOps test case."""
    test_case_id = parse_test_case_id(_json_body().get("test_case_id"))
    spec = _service().generate_from_test_case(test_case_id)
    return jsonify(spec.to_dict()), 201


@bp.put("/api/specs/<string:filename>")
def update_spec(filename: str) -> Response:
    """Persist a human-reviewed version of an already generated spec."""
    code = _json_body().get("spec")
    if not isinstance(code, str):
        raise ValidationError("Spec content cannot be empty.")
    _service().save_reviewed_spec(filename, code)
    return jsonify(ok=True, filename=filename)


# ---------------------------------------------------------- error handling


@bp.app_errorhandler(SpecGeneratorError)
def handle_domain_error(error: SpecGeneratorError) -> tuple[Response, int]:
    status = next((code for cls, code in _STATUS_BY_ERROR.items() if isinstance(error, cls)), 500)
    if status >= 500:
        logger.error("Request failed: %s", error)
    return jsonify(error=str(error)), status


@bp.app_errorhandler(HTTPException)
def handle_http_error(error: HTTPException) -> Response | tuple[Response, int]:
    if request.path.startswith("/api/"):
        return jsonify(error=error.description or error.name), error.code or 500
    return error.get_response()


@bp.app_errorhandler(Exception)
def handle_unexpected_error(error: Exception) -> tuple[Response, int]:
    logger.exception("Unhandled error")  # details stay in the logs, not in the response
    return jsonify(error="An unexpected server error occurred."), 500
