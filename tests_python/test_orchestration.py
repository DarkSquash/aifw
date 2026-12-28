"""With an approved change active the main session delegates edits to subagents (ADR-0040)."""

import pytest

from aifw.common import AifwError, read_yaml, write_yaml
from aifw.hooks import handle
from aifw.permissions import load_permission_policy
from test_workflows import init

ALL = ["python/aifw/claude.py", "python/aifw/hooks.py", "docs/"]


@pytest.fixture
def project(tmp_path):
    init(tmp_path)
    set_orchestration(tmp_path, dict(mode="required", sessionPaths=["python/aifw/hooks.py"]))
    return tmp_path


def add_change(root, change_id, approved=True, paths=ALL):
    folder = root / ".aifw/changes/active" / change_id
    folder.mkdir(parents=True)
    change = dict(metadata=dict(id=change_id), status="draft")
    if approved:
        change["approval"] = dict(approvedBy="human:x", approvedAt="2026-10-25T00:00:00Z", record="x")
    write_yaml(folder / "change.yaml", change)
    write_yaml(folder / "tasks.yaml", dict(changeId=change_id, tasks=[dict(id="TASK-X", paths=paths)]))
    return folder


def set_orchestration(root, orchestration):
    file = root / ".aifw/permissions.yaml"
    policy = read_yaml(file)
    policy["orchestration"] = orchestration
    write_yaml(file, policy)


def edit(root, path, tool="Edit", agent_id=None):
    if tool == "NotebookEdit":
        tool_input = dict(notebook_path=str(root / path), new_source="b")
    else:
        tool_input = dict(file_path=str(root / path), old_string="a", new_string="b", content="x")
    payload = dict(cwd=str(root), session_id="s", tool_name=tool, tool_input=tool_input)
    if agent_id:
        payload["agent_id"] = agent_id
    output = handle(payload)
    return output and output["hookSpecificOutput"]


def test_the_session_is_denied_and_told_who_to_delegate_to(project):
    add_change(project, "plan")
    for tool in ("Edit", "Write"):
        out = edit(project, "python/aifw/claude.py", tool=tool)
        assert out["permissionDecision"] == "deny"
        reason = out["permissionDecisionReason"]
        assert "orchestrated" in reason and "aifw-executor" in reason and "aifw-quick" in reason


def test_a_subagent_is_not_denied(project):
    add_change(project, "plan")
    assert edit(project, "python/aifw/claude.py", agent_id="sub") is None


def test_session_paths_change_folders_and_outside_files_are_free(project, tmp_path_factory):
    add_change(project, "plan")
    assert edit(project, "python/aifw/hooks.py") is None
    assert edit(project, ".aifw/changes/active/plan/evidence/tests.txt") is None
    outside = tmp_path_factory.mktemp("probe") / "probe.py"
    assert edit(project, outside, tool="Write") is None


def test_without_an_approved_change_the_session_edits(project):
    assert edit(project, "python/aifw/claude.py") is None
    add_change(project, "draft", approved=False)
    assert edit(project, "python/aifw/claude.py") is None


def test_mode_off(project):
    add_change(project, "plan")
    set_orchestration(project, dict(mode="off"))
    assert edit(project, "python/aifw/claude.py") is None


def test_every_approved_change_is_named(project):
    add_change(project, "plan")
    add_change(project, "other")
    reason = edit(project, "python/aifw/claude.py")["permissionDecisionReason"]
    assert "other, plan" in reason


def test_a_broken_plan_keeps_the_orchestration(project):
    """SCN-HOOK-BROKEN-PLAN"""
    folder = add_change(project, "plan")
    (folder / "tasks.yaml").write_text("tasks: [", encoding="utf-8")
    assert edit(project, "python/aifw/claude.py")["permissionDecision"] == "deny"


def test_the_schema_rejects_an_unknown_mode(project):
    set_orchestration(project, dict(mode="x"))
    with pytest.raises(AifwError):
        load_permission_policy(project)


def test_multiedit_and_notebookedit_follow_the_same_rule(project):
    add_change(project, "plan")
    for tool in ("MultiEdit", "NotebookEdit"):
        assert edit(project, "python/aifw/claude.py", tool=tool)["permissionDecision"] == "deny"
        assert edit(project, "python/aifw/claude.py", tool=tool, agent_id="sub") is None
    assert edit(project, "python/aifw/hooks.py", tool="NotebookEdit") is None


@pytest.mark.parametrize(
    ("entry", "path"),
    [
        ("docs/", "docs/a.md"),
        ("docs", "docs/sub/a.md"),
        ("templates/*.md", "templates/a.md"),
        ("./docs/", "docs/a.md"),
        ("docs\\", "docs/a.md"),
        (r".\python\aifw\claude.py", "python/aifw/claude.py"),
        ("Docs/", "docs/a.md"),
        ("docs/", "Docs/X.md"),
    ],
)
def test_session_paths_match_folder_pattern_dot_slash_backslash_and_case(project, entry, path):
    add_change(project, "plan", paths=[*ALL, "templates/"])
    set_orchestration(project, dict(mode="required", sessionPaths=[entry]))
    assert edit(project, path) is None


def test_a_dot_slash_session_path_does_not_free_the_whole_project(project):
    add_change(project, "plan")
    set_orchestration(project, dict(mode="required", sessionPaths=["./"]))
    assert edit(project, "python/aifw/claude.py")["permissionDecision"] == "deny"
