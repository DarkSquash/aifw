"""TEST-APPROVAL: only a whole reply of approval approves; quoted ids and terminal approvals (REQ-AUTONOMY-APPROVAL-WHOLE-REPLY)."""

import pytest

from aifw import specs
from aifw.hooks import approval_owner
from test_agent_autonomy import AT, approval, call, requested, say
from test_workflows import init

APPROVES = [
    "sim",
    "sim!",
    "Sim.",
    "pode seguir",
    "aprovo",
    "show, pode fazer",
    "sim, pode seguir",
    "Sim, aprovar o plano",
    "Sim, aprovar a mudança big como está",
    "Sim, aprovar",
    "Sim, aprovar a etapa 1 e seguir",
    "sim, aprovar audit-hook-reliability",
]
# the decision card's label followed by a condition holds like any other reply (ADR-0074)
LABEL_HOLDS = [
    "Sim, aprovar, mas espera eu revisar o ADR antes",
    "sim, aprovar só depois que os testes passarem",
    "sim, aprovar mas espera",
    "sim aprovar, mas não agora",
    "Sim, aprovar não, cancela",
]
HOLDS = [
    "ok, cancela isso",
    "sim, mas espera",
    "ok. na verdade não",
    "sim mas muda o nome",
    "ok?",
    "ok, não gostei",
    "ok, para tudo",
    "sim, exceto a migração",
    "aprovado, só que sem a parte 2",
    "ok, desisto dessa mudança",
    "yes and also rewrite the auth module",
    "Aprovo, só adiciona mais uma coisa",
    *LABEL_HOLDS,
]


@pytest.fixture
def change(tmp_path):
    init(tmp_path)
    specs.create_change(tmp_path, dict(id="big", title="Big", summary="S", level="L3", createdAt=AT))
    return tmp_path


@pytest.mark.parametrize("reply", APPROVES)
def test_a_whole_reply_of_approval_approves(reply):
    assert specs.approving(reply)


@pytest.mark.parametrize("reply", HOLDS)
def test_anything_more_than_approval_does_not_approve(reply):
    assert not specs.approving(reply)


@pytest.mark.parametrize("reply", [*HOLDS[:3], *LABEL_HOLDS])
def test_a_reply_that_holds_drops_the_request(change, reply):
    requested(change, "big")
    assert "não aprovou o plano de big" in say(change, reply)
    assert approval(change) is None
    assert not (specs.change_dir(change, "big") / specs.APPROVAL_REQUEST).exists()


@pytest.mark.parametrize("quote", ['"', "'"])
def test_a_quoted_id_freezes_like_a_bare_one(change, quote):
    requested(change, "big", command=f"aifw spec request-approval {quote}big{quote}")
    assert call(change, "Bash", command="git status") == "deny"
    assert "registrada" in say(change, "sim")


def approve_in_terminal(root):
    (root / "proof.md").write_text("aprovado no terminal\n", encoding="utf-8")
    specs.approve_change(root, "big", dict(approvedBy="human:test", approvedAt=AT, record="proof.md"))


def test_a_terminal_approval_drops_the_request_and_unfreezes(change):
    requested(change, "big", command='aifw spec request-approval "big"')
    assert call(change, "Read", file_path="README.md") == "deny"
    approve_in_terminal(change)
    assert not (specs.change_dir(change, "big") / specs.APPROVAL_REQUEST).exists()
    assert call(change, "Read", file_path="README.md") is None


def test_a_request_for_an_approved_change_does_not_freeze(change):
    approve_in_terminal(change)
    specs.request_approval(change, "big", AT)  # left behind by an older aifw
    approval_owner(change, "big").parent.mkdir(parents=True, exist_ok=True)
    approval_owner(change, "big").write_text("s", encoding="utf-8")
    assert call(change, "Bash", command="git status") is None


def test_an_approval_with_no_asking_session_says_so(change):
    specs.request_approval(change, "big", AT)  # asked without the hook seeing the command
    assert "não é desta sessão" in say(change, "sim")
    assert approval(change) is None
