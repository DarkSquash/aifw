"""Leftovers of the hook path and the version in one place (audit stage 4, PRAC-24)."""

import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import tomllib
import uuid

import pytest

import aifw
from aifw import assessment
from aifw import common
from aifw.common import read_yaml, write_yaml
from aifw.hooks import handle
from test_approved_scope import add_change
from test_workflows import init

ROOT = Path(__file__).resolve().parent.parent
POST_IN = "curl -X POST https://api.meubanco.com/rest/v1/t -d '{}'"
POST_OUT = "curl -X POST https://outro.example/x -d '{}'"


def hook(root, tool, agent_id=None, **tool_input):
    payload = dict(cwd=str(root), session_id="s", tool_name=tool, tool_input=tool_input)
    if agent_id:
        payload["agent_id"] = agent_id
    out = handle(payload)
    return out and out["hookSpecificOutput"]


def decision(root, tool, **tool_input):
    out = hook(root, tool, **tool_input)
    return out and out["permissionDecision"]


def policy(root, **values):
    data = read_yaml(root / ".aifw/permissions.yaml")
    data.update(values)
    write_yaml(root / ".aifw/permissions.yaml", data)


def manifest(root, **spec):
    data = read_yaml(root / "aifw.yaml")
    data["spec"].update(spec)
    write_yaml(root / "aifw.yaml", data)


# SCN-AUTONOMY-WRITES-DENIED
def test_writes_denied_denies_allowlisted_and_unknown_services(tmp_path):
    init(tmp_path)
    manifest(tmp_path, externalAllowlist=["api.meubanco.com"])
    assert decision(tmp_path, "Bash", command=POST_OUT) == "ask"
    policy(tmp_path, externalServices=dict(writes="denied"))
    for command in (POST_IN, POST_OUT):
        out = hook(tmp_path, "Bash", command=command)
        assert out["permissionDecision"] == "deny"
        assert "policy-denies-external-write" in out["permissionDecisionReason"]


DISCUSSION_WRITES = (
    "gh pr create --title x --body y",
    "gh pr comment 1 --body y",
    "gh issue comment 1 --body y",
    "gh issue create --title x --body y",
    "gh api repos/o/r/issues/1/comments -f body=y",
    "curl -X POST https://api.github.com/repos/o/r/issues/1/comments -d x",
)


# SCN-AUTONOMY-WRITES-DENIED-DISCUSSION
@pytest.mark.parametrize("command", DISCUSSION_WRITES)
def test_writes_denied_denies_pr_and_issue_writes_under_branches(tmp_path, command):
    init(tmp_path)
    for writes in ("allowlist", "human-approval"):
        policy(tmp_path, remoteMutation="branches", externalServices=dict(writes=writes))
        assert hook(tmp_path, "Bash", command=command) is None
    policy(tmp_path, remoteMutation="branches", externalServices=dict(writes="denied"))
    out = hook(tmp_path, "Bash", command=command)
    assert out["permissionDecision"] == "deny"
    assert "policy-denies-external-write" in out["permissionDecisionReason"]


# SCN-AUTONOMY-WRITES-DENIED-DISCUSSION
def test_writes_denied_still_reads_pull_requests_under_branches(tmp_path):
    init(tmp_path)
    policy(tmp_path, remoteMutation="branches", externalServices=dict(writes="denied"))
    assert hook(tmp_path, "Bash", command="gh pr view 1") is None


# SCN-AUTONOMY-CLASSIFICATION-UNKNOWN
def test_data_classification_reads_unknown_as_restricted():
    assert common.data_classification({})[0] == "internal"
    assert common.data_classification(dict(dataClassification="public")) == ("public", "public")
    level, shown = common.data_classification(dict(dataClassification="confidencial"))
    assert level == "restricted" and "confidencial" in shown


def test_unknown_classification_denies_the_hook_write_with_the_value(tmp_path):
    init(tmp_path)
    manifest(tmp_path, externalAllowlist=["api.meubanco.com"], dataClassification="confidencial")
    out = hook(tmp_path, "Bash", command=POST_IN)
    assert out["permissionDecision"] == "deny"
    assert "confidencial" in out["permissionDecisionReason"]


def test_unknown_classification_blocks_the_assessor(tmp_path, monkeypatch):
    init(tmp_path)
    monkeypatch.setenv("OPENROUTER_API_KEY", "placeholder")
    manifest(
        tmp_path,
        externalAllowlist=["openrouter"],
        assessment=dict(mode="on", features=["tasks"]),
        dataClassification="internal",
    )
    assert assessment.blocker(assessment.settings(tmp_path)) is None
    manifest(tmp_path, dataClassification="confidencial")
    assert "confidencial" in assessment.blocker(assessment.settings(tmp_path))


# SCN-HOOK-BROKEN-PLAN
def test_unreadable_tasks_keep_orchestration_and_scope(tmp_path):
    init(tmp_path)
    policy(tmp_path, changeScope="ask", orchestration=dict(mode="required", sessionPaths=[]))
    folder = add_change(tmp_path, "plan", paths=["src/"])
    (folder / "tasks.yaml").write_text("tasks: [\n", encoding="utf-8")
    session = hook(tmp_path, "Edit", file_path=str(tmp_path / "src/a.py"), old_string="a", new_string="b")
    assert session["permissionDecision"] == "deny" and "orchestrated" in session["permissionDecisionReason"]
    sub = hook(
        tmp_path, "Edit", agent_id="sub", file_path=str(tmp_path / "src/a.py"), old_string="a", new_string="b"
    )
    assert (
        sub["permissionDecision"] == "ask" and "outside the approved plan" in sub["permissionDecisionReason"]
    )


def test_unreadable_change_yaml_is_still_skipped(tmp_path):
    init(tmp_path)
    policy(tmp_path, orchestration=dict(mode="required", sessionPaths=[]))
    folder = add_change(tmp_path, "plan", paths=["src/"])
    (folder / "change.yaml").write_text("approval: [\n", encoding="utf-8")
    assert (
        hook(tmp_path, "Edit", file_path=str(tmp_path / "src/a.py"), old_string="a", new_string="b") is None
    )


def test_session_edit_does_not_claim_the_hook_guards_orchestration(tmp_path):
    init(tmp_path)
    policy(tmp_path, orchestration=dict(mode="required", sessionPaths=[]))
    add_change(tmp_path, "plan", paths=["src/"])
    reason = hook(tmp_path, "Edit", file_path=str(tmp_path / "src/a.py"), old_string="a", new_string="b")[
        "permissionDecisionReason"
    ]
    assert "only the person changes orchestration" not in reason


# SCN-HOOK-GITBASH-PATHS
def test_gitbash_path_converts_only_on_windows():
    temp = tempfile.gettempdir().replace("\\", "/")
    assert common.gitbash_path("/c/proj/.aifw", windows=True) == "C:/proj/.aifw"
    assert common.gitbash_path("/d", windows=True) == "D:/"
    assert common.gitbash_path("/tmp/x.py", windows=True) == temp + "/x.py"
    assert common.gitbash_path("/tmp", windows=True) == temp
    for word in ("/usr/bin/x", "/tmpfile", "src/a.py", "C:/x"):
        assert common.gitbash_path(word, windows=True) == word
    for word in ("/c/proj/.aifw", "/tmp/x.py"):
        assert common.gitbash_path(word, windows=False) == word


def gitbash(path):
    text = Path(path).resolve().as_posix()
    return f"/{text[0].lower()}{text[2:]}"


@pytest.mark.skipif(os.name != "nt", reason="Git Bash paths exist only on Windows")
def test_rm_of_the_project_by_gitbash_path_asks(tmp_path):
    init(tmp_path)
    assert decision(tmp_path, "Bash", command=f"rm -rf {gitbash(tmp_path)}/.aifw/changes") is None
    for target in (f"{gitbash(tmp_path)}/.aifw", gitbash(tmp_path), gitbash(tmp_path.parent)):
        out = hook(tmp_path, "Bash", command=f"rm -rf {target}")
        assert out["permissionDecision"] == "ask" and "project folder" in out["permissionDecisionReason"]


@pytest.mark.skipif(os.name != "nt", reason="Git Bash paths exist only on Windows")
def test_a_script_in_gitbash_tmp_is_read(tmp_path):
    init(tmp_path)
    name = f"aifw-{uuid.uuid4().hex}.py"
    script = Path(tempfile.gettempdir()) / name
    script.write_text("import requests\n", encoding="utf-8")
    manifest = read_yaml(tmp_path / "aifw.yaml")
    manifest["spec"]["dataClassification"] = "confidential"  # network code is denied only when read
    write_yaml(tmp_path / "aifw.yaml", manifest)
    try:
        out = hook(tmp_path, "Bash", command=f"python /tmp/{name}")
        assert out["permissionDecision"] == "deny"  # unread, the script would run unasked (opaqueCode allow)
    finally:
        script.unlink()


# SCN-HOOK-WORKTREE-GIT
def test_worktree_git_file_and_main_git_folder_are_core(tmp_path):
    root, main = tmp_path / "wt", tmp_path / "main"
    root.mkdir()
    init(root)
    (root / ".git").write_text(f"gitdir: {main.as_posix()}/.git/worktrees/wt\n", encoding="utf-8")
    hooks_file = main / ".git/hooks/pre-commit"
    hooks_file.parent.mkdir(parents=True)
    hooks_file.write_text("#!/bin/sh\n", encoding="utf-8")
    for target in (root / ".git", hooks_file):
        out = hook(root, "Edit", file_path=str(target), old_string="a", new_string="b")
        assert out["permissionDecision"] == "deny" and "núcleo fixo" in out["permissionDecisionReason"]
    assert hook(root, "Edit", file_path=str(main / "src/a.py"), old_string="a", new_string="b") is None


# SCN-HOOK-VERDICT-RETENTION
def test_session_start_prunes_old_verdicts_only(tmp_path):
    init(tmp_path)
    runs = tmp_path / ".aifw/runs"
    files = {}
    for name, days in (("verdicts/old.json", 31), ("verdicts/new.json", 1), ("approvals/old", 40)):
        file = runs / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("{}", encoding="utf-8")
        stamp = time.time() - days * 86400
        os.utime(file, (stamp, stamp))
        files[name] = file
    handle(dict(cwd=str(tmp_path), hook_event_name="SessionStart", session_id="s"))
    assert not files["verdicts/old.json"].exists()
    assert files["verdicts/new.json"].exists() and files["approvals/old"].exists()


# SCN-AIFW-VERSION-SOURCE
def test_pyproject_and_package_agree_on_the_version():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["version"] == aifw.__version__


def test_version_number_is_written_only_in_its_two_files():
    listed = subprocess.run(
        ["git", "ls-files", "python", "tests_python", "scripts", ".github"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
    ).stdout.split()
    number = re.compile(r"(?<![\d.])" + re.escape(aifw.__version__) + r"(?![\d.])")
    found = [
        name
        for name in listed
        if (ROOT / name).is_file()
        and number.search((ROOT / name).read_text(encoding="utf-8", errors="ignore"))
    ]
    assert found == ["python/aifw/__init__.py"]
