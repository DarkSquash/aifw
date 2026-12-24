"""TEST-STOP: the Stop rule keeps its baseline across commits, compaction and subfolder projects (REQ-HOOK-STOP-BASELINE)."""

from pathlib import Path
import subprocess

import pytest

from test_hardening import GIT, commit, event
from test_workflows import init

TESTS = dict(tool_name="Bash", tool_input=dict(command="python -m pytest -q"))


def start(root):
    init(root)
    (root / "app.py").write_text("x = 1\n")
    commit(root)
    event(root, "SessionStart")


def test_stop_sees_code_committed_after_verification(tmp_path):
    """SCN-HOOK-STOP-COMMITTED"""
    start(tmp_path)
    event(tmp_path, "PostToolUse", **TESTS)
    (tmp_path / "app.py").write_text("x = 2\n")
    subprocess.run(GIT + ["commit", "-qam", "unverified"], cwd=tmp_path, check=True)
    assert "app.py" in event(tmp_path, "Stop")["reason"]


def test_committing_verified_content_does_not_block(tmp_path):
    start(tmp_path)
    (tmp_path / "app.py").write_text("x = 2\n")
    event(tmp_path, "PostToolUse", **TESTS)
    subprocess.run(GIT + ["commit", "-qam", "verified"], cwd=tmp_path, check=True)
    assert event(tmp_path, "Stop") is None


def test_compaction_keeps_the_baseline(tmp_path):
    """SCN-HOOK-STOP-COMPACT"""
    start(tmp_path)
    (tmp_path / "app.py").write_text("x = 2\n")
    event(tmp_path, "SessionStart", source="compact")
    assert "app.py" in event(tmp_path, "Stop")["reason"]


def test_project_in_a_subfolder_of_the_repository(tmp_path):
    """SCN-HOOK-STOP-SUBFOLDER"""
    project = tmp_path / "svc"
    project.mkdir()
    init(project)
    (project / "app.py").write_text("x = 1\n")
    commit(tmp_path)
    (project / "app.py").write_text("x = 2\n")
    event(project, "SessionStart")
    event(project, "PostToolUse", **TESTS)
    assert event(project, "Stop") is None
    (project / "app.py").write_text("x = 3\n")
    assert "app.py" in event(project, "Stop")["reason"]


def test_unreadable_file_does_not_break_the_handler(tmp_path, monkeypatch):
    start(tmp_path)
    (tmp_path / "locked.db").write_bytes(b"in use")
    read = Path.read_bytes

    def locked(self):
        if self.name == "locked.db":
            raise PermissionError(13, "locked")
        return read(self)

    monkeypatch.setattr(Path, "read_bytes", locked)
    (tmp_path / "app.py").write_text("x = 2\n")
    assert "app.py" in event(tmp_path, "Stop")["reason"]


def test_malformed_change_does_not_break_session_start(tmp_path):
    init(tmp_path)
    broken = tmp_path / ".aifw/changes/active/x/change.yaml"
    broken.parent.mkdir(parents=True)
    broken.write_text("metadata: [unclosed\n")
    context = event(tmp_path, "SessionStart")["hookSpecificOutput"]["additionalContext"]
    assert "aifw-workflow" in context


def test_stop_waits_while_the_plan_awaits_the_reply(tmp_path):
    start(tmp_path)
    (tmp_path / "app.py").write_text("x = 2\n")
    request = tmp_path / ".aifw/changes/active/x/approval-request.yaml"
    request.parent.mkdir(parents=True)
    request.write_text("change: x\n")
    owner = tmp_path / ".aifw/runs/approvals/x.session"
    owner.parent.mkdir(parents=True)
    owner.write_text("s")
    assert event(tmp_path, "Stop") is None


def ref(root, name):
    subprocess.run(GIT + ["update-ref", f"refs/remotes/origin/{name}", "HEAD"], cwd=root, check=True)


@pytest.mark.parametrize("folder", [".", "svc"])
def test_code_pulled_from_the_default_branch_is_not_charged(tmp_path, folder):
    """SCN-HOOK-STOP-PULL"""
    project = tmp_path / folder
    project.mkdir(exist_ok=True)
    init(project)
    (project / "app.py").write_text("x = 1\n")
    commit(tmp_path)
    ref(tmp_path, "main")
    subprocess.run(
        GIT + ["symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main"],
        cwd=tmp_path,
        check=True,
    )
    event(project, "SessionStart")
    # what a pull brings: a commit that origin/HEAD also has
    (project / "app.py").write_text("x = 2\n")
    (project / "new.py").write_text("y = 1\n")
    commit(tmp_path)
    ref(tmp_path, "main")
    assert event(project, "Stop") is None
    # an own commit stays charged, even after a push to the working branch
    (project / "own.py").write_text("z = 1\n")
    commit(tmp_path)
    ref(tmp_path, "feat/x")
    reason = event(project, "Stop")["reason"]
    assert "own.py" in reason and "app.py" not in reason and "new.py" not in reason
    # and so does an edit of pulled code
    (project / "new.py").write_text("y = 2\n")
    assert "new.py" in event(project, "Stop")["reason"]
