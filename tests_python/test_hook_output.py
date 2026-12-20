"""TEST-HOOK-OUTPUT: the hook's stdout is UTF-8 bytes, and a failing handler never looks like a missing hook."""

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from aifw import hooks
from aifw.common import read_jsonl as read_log
from aifw.hook_session import run_log
from aifw.hooks import handle
from test_workflows import init

PYTHON = Path(__file__).resolve().parents[1] / "python"


def hook(stdin):
    """`python -m aifw.hooks` as Claude Code runs it: bytes in, bytes out, the system's own encoding."""
    env = {k: v for k, v in os.environ.items() if k not in {"PYTHONUTF8", "PYTHONIOENCODING"}}
    env["PYTHONPATH"] = str(PYTHON)
    return subprocess.run(
        [sys.executable, "-m", "aifw.hooks"], input=stdin, env=env, capture_output=True, timeout=60
    )


def pre_bytes(root, tool, **tool_input):
    payload = dict(cwd=str(root), hook_event_name="PreToolUse", tool_name=tool, tool_input=tool_input)
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


@pytest.mark.parametrize(
    ("tool", "tool_input", "decision", "text"),
    [
        ("Edit", dict(file_path=".claude/settings.json"), "deny", "não pelo agente"),
        ("Bash", dict(command="rm -rf .aifw/notas→velhas"), "ask", None),
    ],
)
def test_hook_writes_utf8_whatever_the_system_encoding(tmp_path, tool, tool_input, decision, text):
    init(tmp_path)
    done = hook(pre_bytes(tmp_path, tool, **tool_input))
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    output = json.loads(done.stdout.decode("utf-8"))["hookSpecificOutput"]
    assert output["permissionDecision"] == decision
    assert (text or "→") in output["permissionDecisionReason"]


@pytest.mark.parametrize("stdin", [b"[1, 2]", b'"texto"', b"null", b"{nope"])
def test_payload_that_is_not_an_object_exits_cleanly(stdin):
    done = hook(stdin)
    assert done.returncode == 0 and done.stdout == b"", done.stderr.decode("utf-8", "replace")


def test_tool_name_null_asks_instead_of_crashing(tmp_path):
    init(tmp_path)
    payload = dict(cwd=str(tmp_path), hook_event_name="PreToolUse", tool_name=None, tool_input={})
    done = hook(json.dumps(payload).encode("utf-8"))
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    assert json.loads(done.stdout.decode("utf-8"))["hookSpecificOutput"]["permissionDecision"] == "ask"


def boom(root, payload):
    raise RuntimeError("falhou → aqui")


def test_handler_error_asks_on_pre_tool_use(tmp_path, monkeypatch):
    init(tmp_path)
    monkeypatch.setitem(hooks.HANDLERS, "PreToolUse", boom)
    output = handle(dict(cwd=str(tmp_path), hook_event_name="PreToolUse", tool_name="Bash", session_id="s"))
    assert output == dict(
        hookSpecificOutput=dict(
            hookEventName="PreToolUse",
            permissionDecision="ask",
            permissionDecisionReason="AIFW: o hook falhou (RuntimeError: falhou → aqui); confirme antes de seguir",
        )
    )


def test_handler_error_on_stop_is_logged_as_hook_error(tmp_path, monkeypatch):
    init(tmp_path)
    monkeypatch.setitem(hooks.HANDLERS, "Stop", boom)
    payload = dict(cwd=str(tmp_path), hook_event_name="Stop", session_id="s")
    assert handle(payload) is None
    entry = read_log(run_log(tmp_path, payload))[-1]
    assert entry["tool"] == "HookError" and entry["event"] == "Stop"
    assert entry["error"] == "RuntimeError: falhou → aqui"


def test_hook_error_log_failure_is_swallowed(tmp_path, monkeypatch):
    init(tmp_path)
    monkeypatch.setitem(hooks.HANDLERS, "Stop", boom)
    (tmp_path / ".aifw/runs").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".aifw/runs/s.jsonl").mkdir()  # the log cannot be written
    assert handle(dict(cwd=str(tmp_path), hook_event_name="Stop", session_id="s")) is None
