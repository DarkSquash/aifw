"""The hook denies a step whose reference file of the aifw-workflow skill was not read (PRAC-30)."""

from pathlib import Path

import pytest

from aifw.common import read_yaml, write_yaml
from aifw.hook_session import run_log, summarize_runs
from aifw.hooks import handle
from test_workflows import init

MULTICA = dict(workspace="w", project="p", mergerAgentId="7c451b1b-d699-4d96-96aa-acc0a9fd23f4")
REFS = ".claude/skills/aifw-workflow/references"
REVIEW = dict(subagent_type="aifw-qa", prompt="revise")
CASES = [
    ("Agent", REVIEW, "revisao.md"),
    ("Bash", dict(command="aifw spec new x --title t"), "mudancas.md"),
    ("Bash", dict(command="aifw spec archive x"), "mudancas.md"),
    ("Bash", dict(command="aifw impasse open --id a --impact low"), "intake-impasse.md"),
    ("Bash", dict(command="gh pr create --title t"), "multica.md"),
]


def call(root, tool, tool_input, agent_id=None, **extra):
    payload = dict(cwd=str(root), session_id="s", tool_name=tool, tool_input=tool_input, **extra)
    if agent_id:
        payload["agent_id"] = agent_id
    out = handle(payload)
    return out and out["hookSpecificOutput"]


def denied_for(root, tool, tool_input, name, agent_id=None):
    out = call(root, tool, tool_input, agent_id)
    return (
        bool(out)
        and out.get("permissionDecision") == "deny"
        and f"{REFS}/{name}" in out["permissionDecisionReason"]
    )


def read(root, name, agent_id=None, **window):
    file = Path(root) / REFS / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("# apoio\n", encoding="utf-8")
    return call(root, "Read", dict(file_path=str(file), **window), agent_id)


def read_all(root, session="s", agent_id=None):
    """Setup of tests that go through the hook: this agent has read every reference file."""
    for name in ("revisao.md", "mudancas.md", "multica.md", "intake-impasse.md"):
        file = Path(root) / REFS / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("# apoio\n", encoding="utf-8")
        payload = dict(cwd=str(root), tool_name="Read", tool_input=dict(file_path=str(file)))
        handle(
            {
                **payload,
                **({"session_id": session} if session else {}),
                **({"agent_id": agent_id} if agent_id else {}),
            }
        )


def start(root, source):
    handle(dict(cwd=str(root), session_id="s", hook_event_name="SessionStart", source=source))


@pytest.fixture
def root(tmp_path):
    init(tmp_path)
    data = read_yaml(tmp_path / "aifw.yaml")
    data["spec"]["multica"] = MULTICA
    write_yaml(tmp_path / "aifw.yaml", data)
    return tmp_path


# SCN-HOOK-REFERENCE-READ
@pytest.mark.parametrize(("tool", "tool_input", "name"), CASES)
def test_step_is_denied_until_the_file_is_read_whole(root, tool, tool_input, name):
    assert denied_for(root, tool, tool_input, name)
    read(root, name, offset=1)
    read(root, name, limit=5)
    assert denied_for(root, tool, tool_input, name)
    read(root, name)
    assert not denied_for(root, tool, tool_input, name)


def test_missing_file_is_not_noted_and_the_reason_names_the_fix(root):
    file = Path(root) / REFS / "revisao.md"
    call(root, "Read", dict(file_path=str(file)))
    out = call(root, "Agent", REVIEW)
    assert "aifw claude enable" in out["permissionDecisionReason"]
    assert "Read" in out["permissionDecisionReason"]


def test_read_by_another_agent_does_not_release_the_step(root):
    read(root, "revisao.md", agent_id="outro")
    assert denied_for(root, "Agent", REVIEW, "revisao.md")
    read(root, "revisao.md")
    assert not denied_for(root, "Agent", REVIEW, "revisao.md")


def test_reads_with_other_names_or_paths_note_nothing(root):
    read(root, "multica.md")  # not the file the step asks
    assert denied_for(root, "Agent", REVIEW, "revisao.md")
    other = Path(root) / "outro" / "revisao.md"
    other.parent.mkdir()
    other.write_text("x", encoding="utf-8")
    call(root, "Read", dict(file_path=str(other)))
    assert denied_for(root, "Agent", REVIEW, "revisao.md")


def test_pr_create_needs_nothing_without_spec_multica(root):
    data = read_yaml(root / "aifw.yaml")
    data["spec"].pop("multica")
    write_yaml(root / "aifw.yaml", data)
    out = call(root, "Bash", dict(command="gh pr create --title t"))
    assert not out or "references" not in out.get("permissionDecisionReason", "")


@pytest.mark.parametrize(
    "command",
    [
        "grep -r 'aifw spec archive' docs",
        'echo "aifw impasse open"',
        'git commit -m "aifw spec new x"',
        "gh pr view 3",
        'grep -rnE "gh pr view|gh pr create" docs',
        'git commit -m "feat: x\n\naifw spec archive x\ngh pr create"',
        "cat > notes.md <<'EOF'\naifw spec archive x\ngh pr create\nEOF",
        "aifw spec archive --help",
        "aifw spec new -h",
        "gh pr create --help",
        "gh pr create -h",
        "gh pr create --title x -h",
        "aifw spec new --help",
        'git commit -m "docs: \\`aifw spec archive x\\` exige leitura"',
        'gh issue comment 3 --body "rode \\`gh pr create --fill\\`"',
        'grep -rn "\\`aifw impasse open --id\\`" docs',
        "echo \\`aifw spec new x\\`",
    ],
)
def test_quoted_commands_are_not_denied(root, command):
    out = call(root, "Bash", dict(command=command))
    assert not out or "references" not in out.get("permissionDecisionReason", "")


@pytest.mark.parametrize(
    ("command", "name"),
    [
        ("GH_PROMPT_DISABLED=1 gh pr create", "multica.md"),
        ("gh.exe pr create", "multica.md"),
        ("timeout 60 gh pr create", "multica.md"),
        ("if true; then gh pr create; fi", "multica.md"),
        ("if true; then\n  aifw spec archive x\nfi", "mudancas.md"),
        ("false || ! aifw spec new x", "mudancas.md"),
        ("for i in 1; do aifw spec archive x; done", "mudancas.md"),
        ("{ aifw spec archive x; }", "mudancas.md"),
        ("(aifw spec archive x)", "mudancas.md"),
        ("echo $(aifw spec archive x)", "mudancas.md"),
        ("uv run --no-sync aifw spec archive x", "mudancas.md"),
        ("python -m aifw spec archive x", "mudancas.md"),
        ('"C:/x/aifw.exe" spec archive x', "mudancas.md"),
        ('& "C:/x/aifw.exe" impasse open --id a', "intake-impasse.md"),
        ("AIFW_X=1 aifw spec request-approval x", "mudancas.md"),
        ("gh pr create -H feat -B main --title t --body b", "multica.md"),
        ("gh pr create --title -h --body b", "multica.md"),  # -h is the value of the option
        ("aifw spec new x --title t --summary -h", "mudancas.md"),
        ("gh pr create --draft -h", "multica.md"),  # accepted: costs one needless read
        ("gh pr create `\n  --title t", "multica.md"),
        ("gh pr create `\n  --title t `\n  --body b `\n  --base main", "multica.md"),
        ("aifw spec new x `\n  --title t", "mudancas.md"),
        ("aifw spec new x \\\n  --title t", "mudancas.md"),
        ('echo "\\`x\\`"; aifw spec archive x', "mudancas.md"),
        ('echo "$(aifw spec archive x)"', "mudancas.md"),
        ("echo `aifw spec archive x`", "mudancas.md"),
        ('echo "`aifw spec archive x`"', "mudancas.md"),
        # unreadable text: the command line is searched anywhere in the text
        ("aifw impasse open 'unterminated", "intake-impasse.md"),
        ("gh pr create --title 'Don'\\''t crash' --body b", "multica.md"),
        ('gh pr create --title t --body "say \\"don\'t\\" now"', "multica.md"),
        ("gh pr create --title t --body @'\nit's ok\n'@", "multica.md"),
        ("cd x; GH_X=1 gh.exe pr create --body @'\nit's ok\n'@", "multica.md"),
        ("cat <<'E'\nit's\nE\naifw spec new x --title 't", "mudancas.md"),
        # unreadable text: the step is searched anywhere, not only at the start of a segment
        ("git push; if ($?) { gh pr create --title t --body @'\nit's ok\n'@ }", "multica.md"),
        ('git push; if ($?) { gh pr create --title t --body "a`nb" }', "multica.md"),
        ("if git push; then gh pr create --title 'Don'\\''t crash' --body b; fi", "multica.md"),
        ("timeout 60 gh pr create --title 'Don'\\''t crash' --body b", "multica.md"),
        ("& \"C:/x/aifw.exe\" spec new x --title t --body @'\nit's ok\n'@", "mudancas.md"),
        # a backtick closing a substitution at the end of a line is no continuation
        ('out=`aifw spec new x --title t`\necho "$out"', "mudancas.md"),
    ],
)
def test_other_forms_of_the_step_are_denied(root, command, name):
    assert denied_for(root, "Bash", dict(command=command), name)


def test_unreadable_text_ignores_heredoc_bodies(root):
    command = "cat > n.md <<'E'\ngh pr create\nE\necho 'open"
    out = call(root, "Bash", dict(command=command))
    assert not out or "references" not in out.get("permissionDecisionReason", "")


def test_command_after_and_is_denied_and_may_need_more_than_one_file(root):
    assert denied_for(root, "Bash", dict(command="cd x && aifw spec archive x"), "mudancas.md")
    assert denied_for(
        root, "Bash", dict(command="aifw impasse open --id a && gh pr create"), "intake-impasse.md"
    )
    out = call(root, "Bash", dict(command="aifw impasse open --id a && gh pr create"))
    assert f"{REFS}/multica.md" in out["permissionDecisionReason"]


# SCN-HOOK-REFERENCE-COMPACT
@pytest.mark.parametrize(("source", "denied"), [("compact", True), ("clear", True), ("resume", False)])
def test_session_start_source_decides_if_the_read_survives(root, source, denied):
    read(root, "revisao.md")
    start(root, source)
    assert denied_for(root, "Agent", REVIEW, "revisao.md") is denied


# SCN-HOOK-REFERENCE-SUBAGENT
def test_subagent_reads_for_itself_even_if_the_session_read(root):
    for name in ("multica.md", "revisao.md", "mudancas.md", "intake-impasse.md"):
        read(root, name)
    pr = dict(command="gh pr create --title t")
    assert denied_for(root, "Bash", pr, "multica.md", agent_id="sub")
    read(root, "multica.md", agent_id="sub")
    assert not denied_for(root, "Bash", pr, "multica.md", agent_id="sub")


def test_denied_request_approval_keeps_no_owner(root):
    call(root, "Bash", dict(command="aifw spec request-approval x"))
    assert not (root / ".aifw/runs/approvals/x.session").exists()


def test_reference_entries_change_neither_stop_nor_runs_show(root):
    read(root, "revisao.md")
    read(root, "mudancas.md")
    entries = [
        e
        for e in run_log(root, dict(session_id="s")).read_text(encoding="utf-8").splitlines()
        if "Reference" in e
    ]
    assert len(entries) == 2 and '"reference": "revisao.md"' in entries[0]
    assert handle(dict(cwd=str(root), session_id="s", hook_event_name="Stop")) is None
    [summary] = summarize_runs(root)
    assert (summary["edits"], summary["findings"], summary["notes"], summary["status"]) == (0, [], [], "pass")
