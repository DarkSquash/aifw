"""The assessor's verdict for every task, and the delegation bound to it (ADR-0053)."""

import json

import pytest

from aifw import assessment, channel, specs
from aifw.common import AifwError, read_jsonl
from aifw.hooks import handle
from test_agent_autonomy import AT, approval, change, requested, say  # noqa: F401
from test_assessment import set_spec
from test_assessor_active import project, prompt, use  # noqa: F401
from test_hook_references import read_all
from test_project_channel import EARLIER, rc, relay, wake

TASK = "Reescrever a busca do app para aceitar erros de digitação"


def recorded_task(root):
    return read_jsonl(root / assessment.SHADOW_LOG)[-1]["task"]


def delegate(root, agent=None, model=None, **extra):
    read_all(root, agent_id=extra.get("agent_id"))
    tool_input = {k: v for k, v in dict(subagent_type=agent, model=model, prompt="x").items() if v}
    output = handle(dict(cwd=str(root), session_id="s", tool_name="Agent", tool_input=tool_input, **extra))
    return output and output["hookSpecificOutput"]


def assessed(root, path, status="recorded", **extra):
    """`aifw change assess` run by the main session, as PostToolUse sees it."""
    stdout = json.dumps(dict(status=status, path=path, id=7))
    handle(
        dict(
            cwd=str(root),
            session_id="s",
            hook_event_name="PostToolUse",
            tool_name="Bash",
            tool_input=dict(command=f'aifw change assess --task "{TASK}" --diff'),
            tool_response=dict(stdout=stdout, stderr="", interrupted=False),
            **extra,
        )
    )


def verdict_file(root):
    return root / ".aifw/runs/verdicts/s.json"


# SCN-ASSESSOR-ENVELOPE-TASK


def test_the_task_text_of_an_envelope():
    assert channel.task_text(relay(note=TASK)) == TASK
    both = channel.task_text(
        relay(("cmsg_1", "user", EARLIER, "Quero a busca tolerante"), note="Resumo &amp; nota")
    )
    assert both == "Quero a busca tolerante\n\nResumo & nota"
    assert "Projeto." not in channel.task_text(relay(note=TASK))
    assert channel.task_text(wake(TASK)) == TASK
    assert channel.task_text(rc(sender="agent")) is None
    assert channel.task_text(TASK) is None
    assert channel.task_text("<task-notification>done</task-notification>") is None


def test_a_relay_that_opens_a_thread_is_assessed_from_the_note(project, monkeypatch):  # noqa: F811
    use(monkeypatch)
    context = prompt(project, relay(note=TASK))["hookSpecificOutput"]["additionalContext"]
    assert "L3 CRITICAL" in context
    assert recorded_task(project) == TASK
    saved = json.loads(verdict_file(project).read_text(encoding="utf-8"))
    assert saved["status"] == "recorded" and saved["path"] == "L3-CRITICAL" and saved["id"] and saved["at"]


def test_a_relay_with_the_persons_message_is_assessed_without_the_session_context(project, monkeypatch):  # noqa: F811
    use(monkeypatch)
    prompt(project, relay(("cmsg_1", "user", EARLIER, TASK), note="A pessoa pediu isto na thread."))
    task = recorded_task(project)
    assert task.startswith(TASK) and "A pessoa pediu" in task
    assert "Projeto." not in task and "<" not in task


# SCN-ASSESSOR-DELEGATION-NO-VERDICT


def test_a_delegation_without_a_verdict_is_denied_until_assess_runs(project):  # noqa: F811
    denied = delegate(project, "aifw-quick")
    assert (
        denied["permissionDecision"] == "deny" and "aifw change assess" in denied["permissionDecisionReason"]
    )
    assessed(project, "L1-FAST", agent_type="aifw-executor")  # a subagent's run is not the session's verdict
    assert delegate(project, "aifw-quick")["permissionDecision"] == "deny"
    assessed(project, "L1-FAST")
    assert delegate(project, "aifw-quick") is None


# SCN-ASSESSOR-DELEGATION-BELOW


@pytest.mark.parametrize("path", ["L1-FAST", "L1-SAFE"])
@pytest.mark.parametrize(
    "agent, model",
    [("aifw-quick", None), ("aifw-executor", None), ("aifw-quick", "sonnet"), ("aifw-executor", "opus")],
)
def test_l1_fast_and_safe_accept_the_quick_executor(project, path, agent, model):  # noqa: F811
    assessed(project, path)
    assert delegate(project, agent, model) is None


@pytest.mark.parametrize("path", ["L2-FAST", "L2-SAFE"])
@pytest.mark.parametrize(
    "agent, model, allowed",
    [
        ("aifw-quick", None, False),
        ("aifw-executor", None, True),
        ("aifw-quick", "sonnet", True),
        ("aifw-executor", "haiku", False),
        ("aifw-executor", "opus", True),
    ],
)
def test_l2_fast_and_safe_need_the_executor(project, path, agent, model, allowed):  # noqa: F811
    assessed(project, path)
    output = delegate(project, agent, model)
    assert (output is None) is allowed
    if not allowed:
        reason = output["permissionDecisionReason"]
        assert path in reason and "aifw-executor" in reason and "descer nunca" in reason


@pytest.mark.parametrize(
    "agent, model, allowed",
    [
        ("aifw-executor", None, False),
        ("aifw-executor", "opus", True),
        ("aifw-executor", "claude-opus-4", True),
        ("aifw-quick", "sonnet", False),
        ("aifw-qa", None, True),
        ("aifw-adversary", "sonnet", True),
        ("aifw-explorer", None, True),
        ("Explore", None, True),
        ("general-purpose", None, True),  # no known level: it inherits the session's model
    ],
)
def test_l3_critical_needs_opus(project, agent, model, allowed):  # noqa: F811
    assessed(project, "L3-CRITICAL")
    output = delegate(project, agent, model)
    assert (output is None) is allowed
    if not allowed:
        assert "model: opus" in output["permissionDecisionReason"]


def test_subagents_and_tasks_off_are_not_held(project):  # noqa: F811
    assert delegate(project, "aifw-quick", agent_type="aifw-executor") is None
    set_spec(project, assessment=dict(mode="off"))
    assert delegate(project, "aifw-quick") is None


def test_an_unavailable_assessor_does_not_hold_the_delegation(project, monkeypatch):  # noqa: F811
    def offline(*_):
        raise AifwError("NOT_READY", "offline")

    monkeypatch.setattr(assessment, "decide", offline)
    prompt(project, TASK)
    assert json.loads(verdict_file(project).read_text(encoding="utf-8"))["status"] == "unavailable"
    assert delegate(project, "aifw-quick") is None


def failed_assess(root, stdout=""):
    handle(
        dict(
            cwd=str(root),
            session_id="s",
            hook_event_name="PostToolUse",
            tool_name="Bash",
            tool_input=dict(command=f'aifw change assess --task "{TASK}" --diff'),
            tool_response=dict(stdout=stdout, stderr="NOT_READY: offline", interrupted=False, exit_code=1),
        )
    )


def test_a_failed_assess_unlocks_the_delegation(project, monkeypatch):  # noqa: F811
    """The adversary's probe: a short first prompt saves nothing and the assessor is offline."""

    def offline(*_):
        raise AifwError("NOT_READY", "offline")

    monkeypatch.setattr(assessment, "decide", offline)
    prompt(project, "continue a tarefa")
    assert not verdict_file(project).exists()
    assert delegate(project, "aifw-quick")["permissionDecision"] == "deny"
    failed_assess(project)
    assert json.loads(verdict_file(project).read_text(encoding="utf-8"))["status"] == "unavailable"
    assert delegate(project, "aifw-quick") is None


def shell(root, command, stdout):
    handle(
        dict(
            cwd=str(root),
            session_id="s",
            hook_event_name="PostToolUse",
            tool_name="Bash",
            tool_input=dict(command=command),
            tool_response=dict(stdout=stdout, stderr="", interrupted=False, exit_code=0),
        )
    )


def test_an_assess_that_records_nothing_is_unavailable(project):  # noqa: F811
    shell(project, "aifw change assess --task x --diff", '{"status": "unavailable", "reason": "offline"}')
    saved = json.loads(verdict_file(project).read_text(encoding="utf-8"))
    assert saved == {**saved, "status": "unavailable", "reason": "offline"}
    assert delegate(project, "aifw-quick") is None


@pytest.mark.parametrize(
    "command, stdout",
    [
        ('grep -rn "aifw change assess" docs/', "docs/claude-code.md:70: `aifw change assess --task`\n"),
        ('git log --oneline --grep "aifw change assess"', "abc123 doc\n"),
        ('git commit -m "doc: aifw change assess"', "[main abc123] doc\n"),
        ("aifw change assess --help", "usage: aifw change assess [-h] --task TASK\n"),
    ],
)
def test_a_command_without_a_verdict_keeps_the_saved_one(project, command, stdout):  # noqa: F811
    """The adversary's probe: only the command itself counts, and one that prints no JSON changes nothing."""
    assessed(project, "L3-CRITICAL")
    before = verdict_file(project).read_text(encoding="utf-8")
    shell(project, command, stdout)
    assert verdict_file(project).read_text(encoding="utf-8") == before
    assert delegate(project, "aifw-quick")["permissionDecision"] == "deny"


@pytest.mark.parametrize(
    "command",
    [
        "aifw change assess --task x",
        "cd app && uv run aifw change assess --task x",
        "FOO=1 .venv/bin/aifw change assess --task x",
        "python -m aifw change assess --task x",
    ],
)
def test_the_assess_command_is_recognized_at_the_start_of_a_line(project, command):  # noqa: F811
    shell(project, command, json.dumps(dict(status="recorded", path="L3-CRITICAL", id=7)))
    assert json.loads(verdict_file(project).read_text(encoding="utf-8"))["path"] == "L3-CRITICAL"


def test_no_verdict_and_no_key_does_not_hold_the_delegation(project, monkeypatch):  # noqa: F811
    monkeypatch.delenv("OPENROUTER_API_KEY")
    assert not verdict_file(project).exists()
    assert delegate(project, "aifw-quick") is None


# A late wake (ADR-0053, item 5)


def test_a_wake_sent_before_the_request_neither_approves_nor_cancels(change):  # noqa: F811
    requested(change, "big")
    late = wake("ainda não, ajuste o plano").replace('id="cmsg_C"', f'id="cmsg_C" sent-at="{EARLIER}"')
    say(change, late)
    assert approval(change) is None
    assert (specs.change_dir(change, "big") / specs.APPROVAL_REQUEST).is_file()
    say(change, wake("sim").replace('id="cmsg_C"', f'id="cmsg_C" sent-at="{EARLIER}"'))
    assert approval(change) is None
    say(change, wake("sim").replace('id="cmsg_C"', 'id="cmsg_C" sent-at="2026-10-22T00:05:00Z"'))
    assert approval(change) is not None
