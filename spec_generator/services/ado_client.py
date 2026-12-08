"""Client for the Azure DevOps MCP server.

The MCP Python SDK is asyncio-based while Flask handlers are synchronous.
``AdoMcpClient`` bridges the two: it keeps one long-lived MCP session (the
``npx @azure-devops/mcp`` subprocess) on a dedicated background thread with its
own event loop, and exposes a plain blocking method to the rest of the app.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import json
import logging
import shutil
import sys
import threading
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from ..config import Settings
from ..exceptions import AdoConnectionError, WorkItemNotFoundError
from ..models import REQUESTED_FIELDS, WorkItem

logger = logging.getLogger(__name__)

_NPX_COMMAND = "npx.cmd" if sys.platform == "win32" else "npx"
_MCP_PACKAGE = "@azure-devops/mcp"
_GET_WORK_ITEM_TOOL = "wit_get_work_item"


def extract_work_item_payload(result: Any, test_case_id: int, project: str) -> dict[str, Any]:
    """Validate an MCP tool result and return the decoded work item payload.

    The MCP server reports tool-level failures through ``result.isError``
    instead of raising, and may return a "successful" response that is not a
    usable work item, so every one of those cases is mapped to
    ``WorkItemNotFoundError``.
    """
    not_found = f"Test case {test_case_id} was not found in Azure DevOps project '{project}'."

    text_blocks = [c.text for c in getattr(result, "content", []) if getattr(c, "type", None) == "text"]

    if getattr(result, "isError", False):
        logger.warning("ADO MCP returned an error for %s: %s", test_case_id, " ".join(text_blocks))
        raise WorkItemNotFoundError(not_found)
    if not text_blocks:
        raise WorkItemNotFoundError(not_found)

    try:
        payload = json.loads(text_blocks[0])
    except (json.JSONDecodeError, TypeError) as exc:
        raise WorkItemNotFoundError(not_found) from exc

    if not isinstance(payload, dict) or not payload.get("fields"):
        raise WorkItemNotFoundError(not_found)

    payload.setdefault("id", test_case_id)
    return payload


class _SessionBrokenError(AdoConnectionError):
    """The MCP call failed in a way that suggests the session itself is dead."""


class AdoMcpClient:
    """Thread-safe, blocking facade over the Azure DevOps MCP server."""

    def __init__(
        self,
        settings: Settings,
        *,
        startup_timeout: float = 60.0,
        request_timeout: float = 60.0,
    ) -> None:
        self._settings = settings
        self._startup_timeout = startup_timeout
        self._request_timeout = request_timeout

        self._state_lock = threading.Lock()  # guards start/stop
        self._ready = threading.Event()
        self._thread: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._session: ClientSession | None = None
        self._stop_event: asyncio.Event | None = None
        self._call_lock: asyncio.Lock | None = None
        self._last_error: Exception | None = None

    # ------------------------------------------------------------------ public

    def start(self) -> None:
        """Start the MCP session if it is not already running (idempotent)."""
        with self._state_lock:
            if self._is_running():
                return
            self._launch()

    def stop(self) -> None:
        """Ask the background session to shut down and wait for it."""
        with self._state_lock:
            if self._thread is not None and self._thread.is_alive():
                if self._loop is not None and self._stop_event is not None:
                    self._loop.call_soon_threadsafe(self._stop_event.set)
                self._thread.join(timeout=10)

    def fetch_work_item(self, test_case_id: int) -> WorkItem:
        """Fetch a test case from Azure DevOps.

        If the MCP session turns out to be dead (e.g. the subprocess crashed),
        it is restarted and the call is retried once.

        Raises:
            WorkItemNotFoundError: the work item does not exist.
            AdoConnectionError: the MCP server is unavailable or timed out.
        """
        try:
            payload = self._request(test_case_id)
        except _SessionBrokenError:
            logger.warning("Azure DevOps MCP session looks broken; restarting and retrying once")
            self._restart()
            payload = self._request(test_case_id)

        return WorkItem.from_ado_payload(payload)

    # ---------------------------------------------------------------- internal

    def _request(self, test_case_id: int) -> dict[str, Any]:
        """Run one ``wit_get_work_item`` call on the session's event loop."""
        self.start()
        assert self._loop is not None  # guaranteed by start()

        future = asyncio.run_coroutine_threadsafe(self._get_work_item(test_case_id), self._loop)
        try:
            return future.result(timeout=self._request_timeout)
        except concurrent.futures.TimeoutError as exc:
            future.cancel()
            raise AdoConnectionError("Azure DevOps did not respond in time.") from exc
        except WorkItemNotFoundError:
            raise
        except Exception as exc:
            logger.exception("Azure DevOps MCP call failed")
            raise _SessionBrokenError("Could not retrieve the test case from Azure DevOps.") from exc

    def _restart(self) -> None:
        self.stop()
        self.start()

    def _is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive() and self._session is not None

    def _launch(self) -> None:
        if shutil.which(_NPX_COMMAND) is None:
            raise AdoConnectionError(
                f"'{_NPX_COMMAND}' was not found on PATH. Install Node.js 20+ to run the MCP server."
            )

        self._ready.clear()
        self._last_error = None
        self._session = None

        self._thread = threading.Thread(
            target=lambda: asyncio.run(self._run_session()),
            name="ado-mcp-session",
            daemon=True,
        )
        self._thread.start()

        if not self._ready.wait(timeout=self._startup_timeout):
            raise AdoConnectionError("Timed out starting the Azure DevOps MCP session.")
        if self._session is None:
            raise AdoConnectionError("Could not start the Azure DevOps MCP session.") from self._last_error

    async def _run_session(self) -> None:
        """Own the MCP session for its whole lifetime (runs on the background thread)."""
        self._loop = asyncio.get_running_loop()
        self._stop_event = asyncio.Event()
        self._call_lock = asyncio.Lock()

        server = StdioServerParameters(
            command=_NPX_COMMAND,
            args=[
                "-y",
                _MCP_PACKAGE,
                self._settings.ado_org,
                "--authentication",
                self._settings.ado_mcp_auth,
            ],
        )
        try:
            async with stdio_client(server) as (read, write), ClientSession(read, write) as session:
                await session.initialize()
                self._session = session
                self._ready.set()
                logger.info("Azure DevOps MCP session ready")
                await self._stop_event.wait()
        except Exception as exc:
            self._last_error = exc
            logger.exception("Azure DevOps MCP session terminated")
        finally:
            self._session = None
            self._ready.set()  # unblock start() if we failed before becoming ready

    async def _get_work_item(self, test_case_id: int) -> dict[str, Any]:
        assert self._session is not None and self._call_lock is not None
        async with self._call_lock:  # one request at a time over the stdio transport
            result = await self._session.call_tool(
                _GET_WORK_ITEM_TOOL,
                {
                    "id": test_case_id,
                    "project": self._settings.ado_project,
                    "fields": REQUESTED_FIELDS,
                },
            )
        return extract_work_item_payload(result, test_case_id, self._settings.ado_project)
