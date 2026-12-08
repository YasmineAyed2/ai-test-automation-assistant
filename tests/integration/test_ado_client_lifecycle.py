"""Runs AdoMcpClient against a fake MCP server started through a fake `npx`.

These tests cover the threading/event-loop bridge, which mocks cannot: lazy
start, concurrency, timeouts, crash recovery and shutdown.
"""

from __future__ import annotations

import concurrent.futures
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from spec_generator.config import Settings
from spec_generator.exceptions import AdoConnectionError, WorkItemNotFoundError
from spec_generator.services.ado_client import AdoMcpClient

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="uses a POSIX shell shim for npx")

FAKE_SERVER = Path(__file__).resolve().parent.parent / "fakes" / "fake_ado_mcp_server.py"


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        ado_org="org",
        ado_project="Demo",
        openai_endpoint="https://example.invalid",
        openai_api_key="unused",
        openai_deployment="unused",
        output_dir=tmp_path,
    )


@pytest.fixture(autouse=True)
def fake_npx(tmp_path, monkeypatch):
    """Put an `npx` on PATH that starts the fake server instead of the real package."""
    shim = tmp_path / "bin" / "npx"
    shim.parent.mkdir()
    shim.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{FAKE_SERVER}"\n')
    shim.chmod(0o755)
    monkeypatch.setenv("PATH", f"{shim.parent}{os.pathsep}{os.environ['PATH']}")


@pytest.fixture
def client(settings):
    instance = AdoMcpClient(settings, startup_timeout=30, request_timeout=15)
    yield instance
    instance.stop()


def test_lazy_start_and_fetch(client):
    item = client.fetch_work_item(5)
    assert item.id == 5
    assert item.title == "Fake test case 5 (Demo)"
    assert item.steps == "1. Open the page\n   Expected: Page is shown"


def test_missing_work_item_raises_not_found(client):
    with pytest.raises(WorkItemNotFoundError):
        client.fetch_work_item(404)


def test_concurrent_callers_share_one_session(client):
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        titles = list(pool.map(lambda i: client.fetch_work_item(i).title, range(1, 9)))
    assert len(titles) == 8
    sessions = [t for t in threading.enumerate() if t.name == "ado-mcp-session"]
    assert len(sessions) == 1


def test_slow_server_times_out_with_connection_error(settings):
    slow_client = AdoMcpClient(settings, startup_timeout=30, request_timeout=1)
    try:
        with pytest.raises(AdoConnectionError, match="in time"):
            slow_client.fetch_work_item(777)
    finally:
        slow_client.stop()


def test_recovers_after_the_mcp_subprocess_crashes(client):
    assert client.fetch_work_item(1).id == 1

    pids = subprocess.run(
        ["pgrep", "-f", str(FAKE_SERVER)], capture_output=True, text=True, check=False
    ).stdout.split()
    assert pids, "fake MCP server process not found"
    for pid in pids:
        os.kill(int(pid), signal.SIGKILL)
    time.sleep(0.5)

    assert client.fetch_work_item(2).id == 2  # restarted transparently


def test_stop_terminates_the_session_thread(client):
    client.fetch_work_item(1)
    client.stop()
    assert not any(t.name == "ado-mcp-session" and t.is_alive() for t in threading.enumerate())


def test_missing_npx_gives_actionable_error(settings, monkeypatch):
    monkeypatch.setenv("PATH", "/nonexistent")
    with pytest.raises(AdoConnectionError, match="Node.js"):
        AdoMcpClient(settings).start()
