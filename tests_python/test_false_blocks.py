"""TEST-FALSE-BLOCKS: harmless commands pass, the fixed core and approvals stay denied, Monitor is a shell,
and the top model is never below the cascade (audit-hook-reliability, A11-A13)."""

import json

import pytest

from aifw import assessment
from aifw.claude import check_project, enable_project
from aifw.hooks import evaluate, handle
from test_assessor_active import project  # noqa: F401  (fixture)
from test_delegation_verdict import assessed, delegate
from test_workflows import init

SCRIPT = "import aifw\n# save_verdict, approve_change and the verdict are only named here\nprint('verdict')\n"


@pytest.fixture
def root(tmp_path):
    init(tmp_path)
    (tmp_path / ".aifw/runs").mkdir(exist_ok=True)
    (tmp_path / "docs").mkdir(exist_ok=True)
    (tmp_path / "probe.py").write_text(SCRIPT, encoding="utf-8")
    return tmp_path


def shell(root, command, tool="Bash"):
    return evaluate(root, tool, dict(command=command))


def edit(root, file):
    return evaluate(root, "Edit", dict(file_path=file, old_string="a", new_string="b"))


# SCN-HOOK-CONTROL-NAMES, SCN-HOOK-APPROVAL-CALLS


@pytest.mark.parametrize(
    "command",
    [
        "ls .aifw/runs 2>/dev/null | head",
        "cat docs/approval.md",
        "sed -i s/a/b/ config/exchange.yaml",
        "aifw spec approve --help",
        "aifw spec approve -h",
        "command -v aifw-hook",
        "which aifw-hook",
        "uv tool list",
        "git check-ignore x",
        "git check-ignore -v .claude/settings.local.json x",
        "cat > notes.md <<'EOF'\naifw: save_verdict approve_change verdict\nEOF",
        "python - <<'EOF'\n" + SCRIPT + "EOF",
        "python probe.py",
        "grep -rn 'aifw assess verdict' docs",
        "echo x > docs/approval.md",
        "cp a.md docs/approval.md",
        "sed -i s/a/b/ src/billing/change.yaml",
    ],
)
def test_harmless_commands_pass(root, command):
    assert shell(root, command) is None


@pytest.mark.parametrize("file", ["docs/approval.md", "exchange.yaml", "src/billing/change.yaml"])
def test_harmless_edits_pass(root, file):
    assert edit(root, file) is None


@pytest.mark.parametrize(
    "command",
    [
        "aifw spec approve mudanca",
        "aifw intake approve --by human:x",
        "aifw adopt approve --by human:x",
        "aifw impasse decide IMP-1 --by human:x",
        "aifw assess verdict 7 --agree",
        "python - <<'EOF'\nfrom aifw import specs\nspecs.approve_change('.', 'x', {})\nEOF",
    ],
)
def test_approval_calls_stay_denied(root, command):
    level, reasons = shell(root, command)
    assert level == "deny" and any("approvals must be run" in r for r in reasons)


@pytest.mark.parametrize(
    "command",
    [
        "echo x > .aifw/changes/active/x/approval.md",
        "sed -i s/a/b/ .aifw/changes/active/x/change.yaml",
        "echo x > .aifw/changes/x/approval.md",
        "cp a.md .aifw/changes/active/x/change.yaml",
        "cd .aifw/changes/active/x && echo x > approval.md",
        "cd .aifw/changes/active/x; sed -i s/a/b/ change.yaml",
        "cd .aifw && echo x > changes/active/x/approval.md",
        "find . -name change.yaml -exec sed -i s/a/b/ {} +",
        "grep -rl status --include=change.yaml . | xargs sed -i s/a/b/",
        "find . -name approval.md -exec rm {} +",
        "echo x > approval.md",
        "echo x > ./approval.md",
        "echo x >> .aifw/runs/s.jsonl",
        "rm -rf .aifw/impasses",
        "cp x .claude/settings.json",
        "echo {} > evidence/validation.json",
        "echo x > .git/hooks/pre-commit",
        "echo x > .husky/pre-commit",
    ],
)
def test_writes_to_the_fixed_core_stay_denied(root, command):
    level, reasons = shell(root, command)
    assert level == "deny" and any("núcleo fixo" in r for r in reasons)


@pytest.mark.parametrize(
    "file",
    [
        ".aifw/changes/active/x/approval.md",
        ".aifw/changes/active/x/change.yaml",
        ".aifw/runs/s.jsonl",
        ".aifw/impasses/IMP-1.yaml",
        ".claude/settings.local.json",
        "evidence/validation.json",
        ".git/config",
        ".husky/pre-commit",
    ],
)
def test_edits_to_the_fixed_core_stay_denied(root, file):
    level, reasons = edit(root, file)
    assert level == "deny" and any("núcleo fixo" in r for r in reasons)


def test_a_pattern_reaching_the_approval_stays_denied(root):
    folder = root / ".aifw/changes/active/x"
    folder.mkdir(parents=True)
    (folder / "approval.md").write_text("x", encoding="utf-8")
    level, reasons = shell(root, "echo x > */*/*/*/approval.md")
    assert level == "deny" and any("núcleo fixo" in r for r in reasons)


def test_running_the_hook_directly_has_its_own_message(root):
    level, reasons = shell(root, "aifw-hook < payload.json")
    assert level == "deny" and any("through pytest" in r for r in reasons)


# SCN-HOOK-MONITOR


def monitor(root, command):
    output = handle(
        dict(cwd=str(root), tool_name="Monitor", tool_input=dict(command=command, description="d"))
    )
    return output and output["hookSpecificOutput"]["permissionDecision"]


def test_monitor_follows_the_shell_rules(root):
    assert monitor(root, "while true; do sed -i s/a/b/ .claude/settings.json; sleep 1; done") == "deny"
    assert monitor(root, "aifw spec approve mudanca") == "deny"
    assert monitor(root, "tail -f app.log | grep --line-buffered ERROR") is None


def test_claude_check_flags_the_matcher_without_monitor(tmp_path):
    init(tmp_path)
    enable_project(tmp_path, graphify=False)
    file = tmp_path / ".claude/settings.json"
    settings = json.loads(file.read_text(encoding="utf-8"))
    assert "Monitor" in settings["hooks"]["PreToolUse"][-1]["matcher"]
    assert not any("PreToolUse" in f for f in check_project(tmp_path, tmp_path / "home")["findings"])
    entry = settings["hooks"]["PreToolUse"][-1]
    entry["matcher"] = entry["matcher"].replace("|Monitor", "")
    file.write_text(json.dumps(settings), encoding="utf-8")
    findings = check_project(tmp_path, tmp_path / "home")["findings"]
    assert "hook PreToolUse missing or outdated: run `aifw claude enable`" in findings


# SCN-ROLES-TOP-MODEL


@pytest.mark.parametrize(
    "agent, model, allowed",
    [
        ("aifw-executor", "fable", True),
        ("aifw-quick", "claude-fable-5-2", True),
        ("aifw-executor", "opus", True),
        ("aifw-executor", "some-new-model", True),
        ("aifw-executor", "sonnet", False),
        ("aifw-quick", "haiku", False),
    ],
)
def test_the_top_model_is_never_below_the_cascade(project, agent, model, allowed):  # noqa: F811
    assessed(project, "L3-CRITICAL")
    output = delegate(project, agent, model)
    assert (output is None) is allowed
    if not allowed:
        assert "descer nunca" in output["permissionDecisionReason"]


def test_generated_texts_do_not_name_the_main_agent_opus():
    for path in ("L2-SAFE", "L2-CRITICAL", "L3-CRITICAL"):
        complexity, level = path.split("-")
        text = " ".join((assessment.plan_rule(complexity, level), assessment.execute_rule(complexity, level)))
        assert "Opus" not in text
    assert "modelo do topo" in assessment.execute_rule("L3", "CRITICAL")
    verdict = dict(status="recorded", risk=dict(value="L2"), finalRisk="L2", importance=dict(value="alta"))
    verdict.update(complexity=dict(value="alta"), path="L3-CRITICAL")
    assert "Opus" not in assessment.path_context(verdict)
