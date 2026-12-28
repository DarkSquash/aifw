"""TEST-ADOPTION-CHAT: the Charter, the map and the discovery approved by one reply in the chat."""

import pytest

from aifw import brownfield, intake, specs
from aifw.cli import create_parser, execute
from aifw.common import AifwError, read_yaml, write_yaml
from aifw.hooks import handle
from test_agent_autonomy import AT, call, requested, say
from test_intake_documents import answered
from test_project_channel import relay, wake
from test_workflows import init, write_blueprint, write_review

COMMAND = "aifw intake request-approval"
REQUEST = ".aifw/approval-request.yaml"


def project(root, existing=False, ready=True):
    """A project whose Charter and map are filled and checked; an existing one has its discovery applied."""
    if existing:
        (root / "pyproject.toml").write_text('[project]\nname="example"\nversion="1.0.0"\n', encoding="utf-8")
    init(root, existing=existing)
    if existing:
        brownfield.write_analysis(root, AT)
        brownfield.apply_mapping(root, AT)
    if ready:
        answered(root, documents=[])
        write_blueprint(root)
        write_review(root)
    return root


def ask(root):
    """The agent runs the command in session `s`: the hook sees it first."""
    assert call(root, "Bash", command=COMMAND) is None
    return intake.request_approval(root, AT)


def pending(root):
    return (root / REQUEST).exists()


def approved(root):
    return intake.charter_approved(intake.load_charter(root))


@pytest.mark.parametrize("existing", [False, True])
def test_one_yes_completes_the_intake(tmp_path, existing):  # SCN-AIFW-INTAKE-CHAT-YES
    project(tmp_path, existing)
    args = create_parser().parse_args(["intake", "request-approval"])
    assert call(tmp_path, "Bash", command=COMMAND) is None
    value, code = execute(args, tmp_path)
    covers = ["charter", "blueprint", *(["adoption"] if existing else [])]
    assert code == 0 and value["status"] == "awaiting-approval" and value["covers"] == covers
    context = say(tmp_path, "sim")
    assert "aprovação do intake registrada a partir da mensagem da pessoa" in context
    assert ", ".join(covers) in context
    assert intake.assess_intake(tmp_path)["complete"] and not pending(tmp_path)
    assert intake.load_charter(tmp_path)["approval"]["approvedBy"].startswith("human:")
    if existing:
        state = read_yaml(tmp_path / ".aifw/adoption/status.yaml")
        assert state["approval"]["approvedBy"].startswith("human:")


def test_an_approved_charter_asks_only_for_the_adoption(tmp_path):
    project(tmp_path, existing=True)
    intake.approve_workspace(tmp_path, "human:test", AT)
    before = (tmp_path / ".aifw/charter.yaml").read_bytes()
    # the map lives on after the approval: a later edit needs no new content check
    write_blueprint(tmp_path, empty="Dados", body="Outro texto.\n")
    assert brownfield.assess_adoption(tmp_path)["nextAction"].startswith(COMMAND)
    assert ask(tmp_path)["covers"] == ["adoption"]
    assert "(adoption)" in say(tmp_path, "sim")
    assert intake.assess_intake(tmp_path)["complete"]
    assert (tmp_path / ".aifw/charter.yaml").read_bytes() == before


def drop_review(root):
    (root / intake.INTAKE_REVIEW).unlink()


def not_applied(root):
    state = read_yaml(root / ".aifw/adoption/status.yaml")
    write_yaml(root / ".aifw/adoption/status.yaml", dict(state, status="analyzed"))


@pytest.mark.parametrize(
    "existing, breaking, missing",
    [
        (False, lambda r: intake.set_charter_field(r, "problem", ""), "Project Charter is not ready"),
        (False, lambda r: write_blueprint(r, empty="Dados"), "Dados"),
        (False, drop_review, "does not exist"),
        (False, lambda r: write_blueprint(r, empty="Dados", body="Outro texto.\n"), "Digest"),
        (False, lambda r: write_review(r, "reprovado"), "reprovado"),
        (True, not_applied, "aifw adopt apply"),
    ],
)
def test_not_ready_leaves_no_request(tmp_path, existing, breaking, missing):  # SCN-AIFW-INTAKE-CHAT-NOT-READY
    project(tmp_path, existing)
    ask(tmp_path)  # an older request must not survive
    say(tmp_path, "/status")
    (tmp_path / REQUEST).write_text("requestedAt: old\n", encoding="utf-8")
    breaking(tmp_path)
    with pytest.raises(AifwError, match=missing) as error:
        intake.request_approval(tmp_path, AT)
    assert error.value.code == "NOT_READY" and not pending(tmp_path)


def test_with_nothing_to_approve_it_fails(tmp_path):
    project(tmp_path)
    intake.approve_workspace(tmp_path, "human:test", AT)
    with pytest.raises(AifwError, match="nothing to approve") as error:
        intake.request_approval(tmp_path, AT)
    assert error.value.code == "NOT_READY" and not pending(tmp_path)


def test_the_session_is_frozen_while_waiting(tmp_path):  # SCN-AIFW-INTAKE-CHAT-OTHER
    project(tmp_path)
    ask(tmp_path)
    output = handle(dict(cwd=str(tmp_path), session_id="s", tool_name="Read", tool_input=dict(file_path="x")))
    reason = output["hookSpecificOutput"]["permissionDecisionReason"]
    assert output["hookSpecificOutput"]["permissionDecision"] == "deny" and "intake" in reason
    assert "mudança" not in reason
    for tool in ("AskUserQuestion", "mcp__hearthbot__reply", "mcp__claude-code-remote__send_message"):
        assert call(tmp_path, tool) is None


@pytest.mark.parametrize(
    "command",
    [
        "uv run aifw intake request-approval",
        "python -m aifw intake request-approval --json",
        "A=1 aifw intake request-approval",
    ],
)
def test_every_form_of_the_command_freezes_the_session(tmp_path, command):
    project(tmp_path)
    assert call(tmp_path, "Bash", command=command) is None
    intake.request_approval(tmp_path, AT)
    assert call(tmp_path, "Read", file_path="x") == "deny"


@pytest.mark.parametrize(
    "message, session",
    [
        ("<task-notification>sim</task-notification>", "s"),
        ("/sim", "s"),
        ("sim", "other"),
        (wake("sim", sender="agent", trust="relay"), "s"),
    ],
)
def test_what_is_not_the_persons_reply_leaves_it_waiting(tmp_path, message, session):
    project(tmp_path)
    ask(tmp_path)
    handle(dict(cwd=str(tmp_path), hook_event_name="UserPromptSubmit", session_id=session, prompt=message))
    assert pending(tmp_path) and not approved(tmp_path)


def test_a_reply_that_does_not_approve_cancels_it(tmp_path):
    project(tmp_path)
    ask(tmp_path)
    context = say(tmp_path, "ainda não")
    assert "não aprovou" in context and "`aifw intake request-approval`" in context
    assert "plano" not in context and not pending(tmp_path) and not approved(tmp_path)
    assert call(tmp_path, "Read", file_path="x") is None


def test_two_pending_requests_approve_neither(tmp_path):
    project(tmp_path)
    specs.create_change(tmp_path, dict(id="big", title="Big", summary="S", level="L3", createdAt=AT))
    # both asked in one command line: the freeze would deny a second call
    assert call(tmp_path, "Bash", command=f"{COMMAND} && aifw spec request-approval big") is None
    intake.request_approval(tmp_path, AT)
    specs.request_approval(tmp_path, "big", AT)
    context = say(tmp_path, "sim")
    assert "plano de big" in context and "intake" in context
    assert not approved(tmp_path) and not pending(tmp_path)
    assert specs.load_change(tmp_path, "big").get("approval") is None


def change_charter(root):
    intake.set_charter_field(root, "problem", "Outro problema.")
    write_review(root)


def change_map(root):
    write_blueprint(root, empty="Dados", body="Outro texto.\n")
    write_review(root)


def change_discovery(root):
    state = read_yaml(root / ".aifw/adoption/status.yaml")
    write_yaml(root / ".aifw/adoption/status.yaml", dict(state, appliedAt="2026-10-23T00:00:00Z"))


def stale_review(root):
    write_blueprint(root, empty="Dados", body="Outro texto.\n")


@pytest.mark.parametrize("edit", [change_charter, change_map, change_discovery, stale_review])
def test_a_file_changed_after_the_request_approves_nothing(tmp_path, edit):  # SCN-AIFW-INTAKE-CHAT-CHANGED
    project(tmp_path, existing=True)
    ask(tmp_path)
    edit(tmp_path)
    context = say(tmp_path, "sim")
    assert "não foi registrada" in context and "aifw intake request-approval" in context
    assert not approved(tmp_path) and not pending(tmp_path)
    assert read_yaml(tmp_path / ".aifw/adoption/status.yaml")["status"] == "review-required"


@pytest.mark.parametrize("prompt", [wake("sim"), relay(("cmsg_2", "user", "2026-10-22T00:05:00Z", "sim"))])
def test_the_yes_from_a_claude_project_counts(tmp_path, prompt):
    project(tmp_path)
    ask(tmp_path)
    assert "intake registrada" in say(tmp_path, prompt)
    assert approved(tmp_path)


def test_a_request_the_hook_never_saw_is_not_of_this_session(tmp_path):
    project(tmp_path)
    intake.request_approval(tmp_path, AT)
    context = say(tmp_path, "sim")
    assert "não é desta sessão" in context and "`aifw intake request-approval`" in context
    assert not approved(tmp_path)


@pytest.mark.parametrize("approve", [intake.approve_workspace, brownfield.approve_mapping])
def test_a_terminal_approval_unfreezes(tmp_path, approve):
    project(tmp_path, existing=True)
    ask(tmp_path)
    approve(tmp_path, "human:test", AT)
    assert not pending(tmp_path) and call(tmp_path, "Read", file_path="x") is None


@pytest.mark.parametrize("command", ["aifw intake approve --by human:x", "aifw adopt approve --by human:x"])
def test_the_terminal_commands_stay_the_persons(tmp_path, command):
    project(tmp_path)
    assert call(tmp_path, "Bash", command=command) == "deny"


def test_next_actions_point_to_the_chat_request(tmp_path):
    project(tmp_path, existing=True, ready=False)
    assert "together" in brownfield.assess_adoption(tmp_path)["nextAction"]
    answered(tmp_path, documents=[])
    write_blueprint(tmp_path)
    write_review(tmp_path)
    status = intake.assess_intake(tmp_path)
    assert status["nextAction"].startswith(COMMAND) and "aifw intake approve" in status["nextAction"]
    adoption = brownfield.assess_adoption(tmp_path)["nextAction"]
    assert adoption.startswith(COMMAND) and "aifw adopt approve" in adoption


def test_requested_helper_of_plans_still_holds(tmp_path):
    project(tmp_path)
    specs.create_change(tmp_path, dict(id="big", title="Big", summary="S", level="L3", createdAt=AT))
    requested(tmp_path, "big")
    assert "aprovação da mudança big registrada" in say(tmp_path, "sim")
