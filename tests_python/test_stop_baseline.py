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


def git(root, *args):
    subprocess.run(GIT + list(args), cwd=root, check=True, capture_output=True)


def save(root, name, text):
    (root / name).write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", name)


@pytest.fixture
def branch(tmp_path):
    """A working branch off the remote's default branch; `upstream` moves that default forward."""
    init(tmp_path)
    for name in ("api.py", "com espaço é.py", "lib.py"):
        (tmp_path / name).write_text("x = 1\n")
    commit(tmp_path)
    git(tmp_path, "branch", "-M", "main")
    ref(tmp_path, "main")
    git(tmp_path, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    git(tmp_path, "checkout", "-qb", "feat/x")
    return tmp_path


def upstream(root, name, text):
    git(root, "checkout", "-q", "main")
    save(root, name, text)
    ref(root, "main")
    git(root, "checkout", "-q", "feat/x")


def test_an_own_commit_back_to_the_default_content_stays_charged(branch):
    save(branch, "api.py", "x = 2\n")
    save(branch, "com espaço é.py", "x = 2\n")
    event(branch, "SessionStart")
    save(branch, "api.py", "x = 1\n")
    save(branch, "com espaço é.py", "x = 1\n")
    reason = event(branch, "Stop")["reason"]
    assert "api.py" in reason and "com espaço é.py" in reason


def test_deleting_a_file_only_the_branch_had_stays_charged(branch):
    save(branch, "only.py", "y = 1\n")
    event(branch, "SessionStart")
    git(branch, "rm", "-q", "only.py")
    git(branch, "commit", "-qm", "drop")
    assert "only.py" in event(branch, "Stop")["reason"]


def test_a_merge_of_the_default_branch_is_not_charged(branch):
    save(branch, "api.py", "x = 2\n")
    event(branch, "SessionStart")
    upstream(branch, "lib.py", "x = 3\n")
    upstream(branch, "new.py", "z = 1\n")
    git(branch, "merge", "-q", "--no-edit", "origin/main")
    assert event(branch, "Stop") is None


def test_a_fast_forward_pull_is_not_charged(branch):
    event(branch, "SessionStart")
    upstream(branch, "lib.py", "x = 3\n")
    git(branch, "merge", "-q", "--ff-only", "origin/main")
    assert event(branch, "Stop") is None


def test_an_amended_commit_stays_charged(branch):
    event(branch, "SessionStart")
    (branch / "only.py").write_text("y = 1\n")
    save(branch, "api.py", "x = 2\n")
    event(branch, "PostToolUse", **TESTS)  # the baseline holds the commit about to be replaced
    (branch / "api.py").write_text("x = 1\n")
    git(branch, "rm", "-q", "only.py")
    git(branch, "commit", "-qa", "--amend", "--no-edit", "--allow-empty")
    reason = event(branch, "Stop")["reason"]
    assert "api.py" in reason and "only.py" in reason


def test_a_dropped_commit_stays_charged(branch):
    save(branch, "only.py", "y = 1\n")
    event(branch, "SessionStart")
    git(branch, "reset", "-q", "--hard", "HEAD~1")
    assert "only.py" in event(branch, "Stop")["reason"]


def test_a_rebase_charges_own_files_only(branch):
    event(branch, "SessionStart")
    save(branch, "api.py", "x = 2\n")
    upstream(branch, "lib.py", "x = 3\n")
    upstream(branch, "new.py", "z = 1\n")
    git(branch, "rebase", "-q", "origin/main")
    reason = event(branch, "Stop")["reason"]
    assert "api.py" in reason and "lib.py" not in reason and "new.py" not in reason
