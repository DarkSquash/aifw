"""TEST-JSONL: session and assessor logs survive concurrent writers and bad lines."""

import os
from pathlib import Path
import subprocess
import sys

from aifw import assessment
from aifw.common import append_jsonl, read_jsonl
from aifw.hook_session import summarize_runs
from aifw.hooks import handle
from test_workflows import init

PYTHON = Path(__file__).resolve().parents[1] / "python"
WRITER = """
import sys
from pathlib import Path
from aifw.common import append_jsonl
for n in range(200):
    append_jsonl(Path(sys.argv[1]), dict(writer=int(sys.argv[2]), n=n, pad="ç" * 150))
"""


def test_eight_writers_lose_and_break_nothing(tmp_path):
    log = tmp_path / "runs/s.jsonl"
    env = dict(os.environ, PYTHONPATH=str(PYTHON))
    writers = [subprocess.Popen([sys.executable, "-c", WRITER, str(log), str(w)], env=env) for w in range(8)]
    assert all(w.wait(timeout=120) == 0 for w in writers)
    lines = log.read_bytes().split(b"\n")
    assert lines[-1] == b"" and len(lines) == 1601
    entries = read_jsonl(log)
    assert sorted((e["writer"], e["n"]) for e in entries) == [(w, n) for w in range(8) for n in range(200)]


def event(root, name, **payload):
    return handle(dict(payload, cwd=str(root), hook_event_name=name, session_id="s"))


def test_truncated_line_keeps_stop_and_runs_show_working(tmp_path):
    init(tmp_path)
    log = tmp_path / ".aifw/runs/s.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text('{"at": "x", "tool": "Bash", "comm\n', encoding="utf-8")
    event(tmp_path, "PostToolUse", tool_name="Edit", tool_input=dict(file_path="app.py"))
    assert event(tmp_path, "Stop")["decision"] == "block"
    assert summarize_runs(tmp_path, "s")[0]["edits"] == 1


def test_line_separator_inside_a_value_stays_one_line(tmp_path):
    log = tmp_path / "s.jsonl"
    append_jsonl(log, dict(command="echo a\u2028b\u0085c"))
    append_jsonl(log, dict(command="next"))
    assert read_jsonl(log) == [dict(command="echo a\u2028b\u0085c"), dict(command="next")]


def test_assessment_id_follows_the_highest_id(tmp_path):
    log = tmp_path / assessment.SHADOW_LOG
    log.parent.mkdir(parents=True)
    log.write_text('{"id": 7}\n{broken\n', encoding="utf-8")
    assert assessment.store(tmp_path, "tasks", dict(task="x"))["id"] == 8
    assert [e["id"] for e in assessment.read_lines(log)] == [7, 8]
