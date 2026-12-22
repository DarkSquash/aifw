"""Review profile: light interface/text changes get one reviewer, the aifw-qa (ADR-0046)."""

from pathlib import Path

import pytest

from aifw import assessment, gates
from aifw.claude import enable_project
from test_skill_references import whole_skill
from test_workflows import init

TEMPLATES = Path(__file__).resolve().parent.parent / "templates/claude"
SKILL = "skills/aifw-workflow/SKILL.md"
QA = "agents/aifw-qa.md"
NOTICE = "Perfil de revisão interface ou texto"
COMPLEXITY = {"L1": "simples", "L2": "moderada", "L3": "alta"}
RISK = {"FAST": "L0", "SAFE": "L1", "CRITICAL": "L2"}


def context(path, final):
    return assessment.path_context(
        dict(
            status="recorded",
            risk=dict(value=final),
            finalRisk=final,
            importance=dict(value="média"),
            complexity=dict(value=COMPLEXITY[path.split("-")[0]]),
            path=path,
        )
    )


def template(name):
    if name == SKILL:
        return whole_skill()
    return (TEMPLATES / name).read_text(encoding="utf-8")


def test_notice_only_where_the_adversary_runs_below_the_critical_level():
    # ADR-0048: L3 SAFE is the one path with both reviewers and a level under CRITICAL
    paths = [f"{c}-{r}" for c in COMPLEXITY for r in RISK]
    assert [p for p in paths if NOTICE in context(p, RISK[p.split("-")[1]])] == ["L3-SAFE"]


@pytest.mark.parametrize("final", ["L2", "L3"])
def test_no_notice_on_high_risk(final):
    assert NOTICE not in context("L3-CRITICAL", final)


@pytest.mark.parametrize("path", ["L1-FAST", "L1-SAFE", "L2-FAST", "L2-SAFE", "L3-FAST"])
def test_no_notice_where_the_qa_reviews_alone_or_not_at_all(path):
    assert NOTICE not in context(path, RISK[path.split("-")[1]])


def test_skill_template_declares_the_profile():
    text = template(SKILL)
    for phrase in (
        "Perfil de revisão: completo",
        "Na dúvida",
        "no nível CRITICAL",
        "devolve sem",
        "o `aifw-qa` faz os dois",
        "só pelo `aifw-qa`, que faz também o eixo Spec",
    ):
        assert phrase in text, phrase


def test_qa_template_covers_the_light_profile():
    text = template(QA)
    for phrase in (
        "Perfil de revisão: interface",
        "eixo Spec",
        "não escreva a linha",
        "ferramenta Skill",
        "declarado no chat",
    ):
        assert phrase in text, phrase
    tools = next(line for line in text.splitlines() if line.startswith("tools:"))
    names = [name.strip() for name in tools.removeprefix("tools:").split(",")]
    assert "Skill" in names and "Agent" not in names


def test_adversary_template_ignores_profiles():
    assert "Perfil" not in template("agents/aifw-adversary.md")


@pytest.mark.parametrize("name", ["impeccable", "design-taste-frontend", "ui-ux-pro-max", "shadcn"])
def test_templates_do_not_name_front_end_skills(name):
    assert name not in template(SKILL) and name not in template(QA)


def test_installed_copies_carry_the_profile(tmp_path):
    init(tmp_path)
    enable_project(tmp_path)
    skill = whole_skill(tmp_path / ".claude/skills/aifw-workflow")
    qa = (tmp_path / ".claude/agents/aifw-qa.md").read_text(encoding="utf-8")
    assert "Perfil de revisão: completo" in skill
    assert "Perfil de revisão: interface" in qa


def test_gate_accepts_a_single_qa_section(tmp_path):
    review = tmp_path / "independent-review.md"
    review.write_text(
        "## QA\n\nPerfil de revisão: texto, declarado no chat.\n\nResultado: aprovado\n", encoding="utf-8"
    )
    assert gates.review_result(tmp_path, "independent-review.md")["status"] == "pass"
    review.write_text("## QA\n\nPerfil de revisão: texto, declarado no chat.\n", encoding="utf-8")
    assert gates.review_result(tmp_path, "independent-review.md")["status"] == "fail"


def test_qa_output_excepts_the_diff_return_from_the_result_line():
    saida = template(QA).split("## Saída")[1]
    assert "salvo na devolução por diff fora do perfil leve" in saida
    assert "só a seção `## QA`" in saida


@pytest.mark.parametrize("name", [QA, SKILL])
def test_text_profile_names_what_is_read_as_rule(name):
    assert "o que um agente ou o hook lê como regra" in template(name)


def test_skill_sends_the_complete_profile_back_to_the_qa():
    text = template(SKILL)
    for phrase in (
        "com `Perfil de revisão: completo` no brief",
        "em L3 SAFE, a única combinação com adversário e nível abaixo de CRITICAL",
        "chame só o `aifw-qa`",
    ):
        assert phrase in text, phrase


def test_routing_doc_states_the_single_reviewer_three_times():
    docs = (TEMPLATES.parent.parent / "docs/routing.md").read_text(encoding="utf-8")
    assert docs.count("passa só pelo `aifw-qa`") == 3
