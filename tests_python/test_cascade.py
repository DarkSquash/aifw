"""Cascade orchestration: complexity L1-L3 and level FAST/SAFE/CRITICAL choose the cascade (ADR-0048)."""

from pathlib import Path

import pytest
import yaml

from aifw import assessment
from aifw.claude import AGENTS, OBSOLETE_AGENTS, check_project, enable_project
from test_skill_references import whole_skill
from test_workflows import init

COMPLEXITY = {"L1": "simples", "L2": "moderada", "L3": "alta"}
FINAL = {"FAST": "L0", "SAFE": "L1", "CRITICAL": "L2"}
WORDS = {"L0": "baixo", "L1": "médio", "L2": "alto", "L3": "crítico"}
PATHS = [f"{c}-{r}" for c in COMPLEXITY for r in FINAL]

# path: (planner, executor, reviewers) as the context names them
MATRIX = {
    "L1-FAST": ("sem etapa de planejamento", "`aifw-quick` (Haiku)", "revisão só por testes e gates"),
    "L1-SAFE": ("sem etapa de planejamento", "`aifw-quick` (Haiku)", "revisão só por testes e gates"),
    "L1-CRITICAL": (
        "sem etapa de planejamento",
        "`aifw-executor` (Sonnet) executa",
        "revisão só por testes e gates",
    ),
    "L2-FAST": (
        "nem plano do agente principal",
        "`aifw-executor` (Sonnet) executa",
        "revisão só por testes e gates",
    ),
    "L2-SAFE": (
        "nem plano do agente principal",
        "`aifw-executor` (Sonnet) executa",
        "`aifw-qa` revisa, sem adversário",
    ),
    "L2-CRITICAL": (
        "você (o agente principal) planeja",
        "`aifw-executor` (Sonnet) executa",
        "`aifw-adversary` revisa",
    ),
    "L3-FAST": (
        "você (o agente principal) planeja",
        "`aifw-executor` (Sonnet) executa",
        "`aifw-qa` revisa, sem adversário",
    ),
    "L3-SAFE": (
        "você (o agente principal) planeja",
        "`aifw-executor` (Sonnet) executa",
        "`aifw-adversary` revisa",
    ),
    "L3-CRITICAL": ("você (o agente principal) planeja", "`model: opus`", "`aifw-adversary` revisa"),
}
RETIRED = ("aifw-planner", "aifw-lead", "aifw-worker", "aifw-senior")


def context(path, final=None, model_risk=None):
    level = path.split("-")[1]
    final = final or FINAL[level]
    return assessment.path_context(
        dict(
            status="recorded",
            risk=dict(value=model_risk or final),
            finalRisk=final,
            importance=dict(value="média"),
            complexity=dict(value=COMPLEXITY[path.split("-")[0]]),
            path=path,
        )
    )


@pytest.mark.parametrize("path", PATHS)
def test_each_path_names_its_cascade(path):
    text = context(path)
    complexity, level = path.split("-")
    assert f"{complexity} {level}" in text
    for part in MATRIX[path]:
        assert part in text
    assert "só orquestra e planeja" in text
    assert not any(name in text for name in RETIRED)


@pytest.mark.parametrize("path", PATHS)
def test_path_rule_has_one_entry_per_path(path):
    assert assessment.PATH_RULE[path] == assessment.path_rule(path)
    assert set(assessment.PATH_RULE) == set(PATHS)


@pytest.mark.parametrize(
    ("risk", "level"), [("L0", "FAST"), ("L1", "SAFE"), ("L2", "CRITICAL"), ("L3", "CRITICAL")]
)
@pytest.mark.parametrize(
    ("complexity", "number"),
    [("trivial", "L1"), ("simples", "L1"), ("moderada", "L2"), ("alta", "L3")],
)
def test_path_for_joins_complexity_and_level(risk, level, complexity, number):
    assert assessment.path_for(risk, "média", complexity) == f"{number}-{level}"


@pytest.mark.parametrize("path", PATHS)
def test_approval_follows_the_critical_level(path):
    text = context(path)
    assert ("aifw spec request-approval" in text) == path.endswith("CRITICAL")


def test_the_adversary_runs_only_from_l2_critical_up():
    ran = {p for p in PATHS if "`aifw-adversary`" in assessment.PATH_RULE[p]}
    assert ran == {"L2-CRITICAL", "L3-SAFE", "L3-CRITICAL"}
    only_qa = {p for p in PATHS if "sem adversário" in assessment.PATH_RULE[p]}
    assert only_qa == {"L2-SAFE", "L3-FAST"}


def test_the_main_agent_plans_only_in_l2_critical_and_l3():
    assert {p for p in PATHS if "você (o agente principal) planeja" in assessment.PATH_RULE[p]} == {
        "L2-CRITICAL",
        "L3-FAST",
        "L3-SAFE",
        "L3-CRITICAL",
    }
    assert {p for p in PATHS if "sem etapa de planejamento" in assessment.PATH_RULE[p]} == {
        p for p in PATHS if p.startswith("L1") or p in {"L2-FAST", "L2-SAFE"}
    }


def test_the_quick_executor_runs_only_in_l1_fast_and_safe():
    assert {p for p in PATHS if "`aifw-quick`" in assessment.PATH_RULE[p]} == {"L1-FAST", "L1-SAFE"}


def test_diff_raised_risk_is_shown():
    assert "elevado pelo diff" in context("L2-CRITICAL", "L2", model_risk="L0")


def meta(root, name):
    text = (Path(root) / f".claude/agents/{name}.md").read_text(encoding="utf-8")
    return yaml.safe_load(text.split("---")[1])


def test_enable_installs_the_seven_roles(tmp_path):
    init(tmp_path)
    enable_project(tmp_path)
    assert len(AGENTS) == 7
    for name, model, effort in [
        ("aifw-explorer", "haiku", "low"),
        ("aifw-quick", "haiku", "low"),
        ("aifw-executor", "sonnet", "medium"),
        ("aifw-security", "sonnet", "high"),
        ("aifw-adversary", "sonnet", "high"),
        ("aifw-tester", "sonnet", "high"),
        ("aifw-qa", "sonnet", "high"),
    ]:
        data = meta(tmp_path, name)
        assert (data["model"], data["effort"]) == (model, effort)
    for name in RETIRED:
        assert not (tmp_path / f".claude/agents/{name}.md").exists()
    assert not any("subagent" in f for f in check_project(tmp_path, tmp_path / "home")["findings"])


def test_enable_removes_the_retired_roles(tmp_path):
    init(tmp_path)
    agents = tmp_path / ".claude/agents"
    agents.mkdir(parents=True)
    for name in OBSOLETE_AGENTS:
        (agents / f"{name}.md").write_text(f"---\nname: {name}\n---\nedited\n", encoding="utf-8")
    home = tmp_path / "home"
    assert sum("retired" in f for f in check_project(tmp_path, home)["findings"]) == 4
    result = enable_project(tmp_path)
    assert sorted(result["agentsRemoved"]) == sorted(f".claude/agents/{n}.md" for n in OBSOLETE_AGENTS)
    for name in OBSOLETE_AGENTS:
        assert not (agents / f"{name}.md").exists()
        assert (agents / f"{name}.md.bak").read_text(encoding="utf-8").endswith("edited\n")
    assert not any("retired" in f for f in check_project(tmp_path, home)["findings"])
    assert enable_project(tmp_path)["agentsRemoved"] == []


def test_skill_has_the_matrix_and_no_retired_role(tmp_path):
    init(tmp_path)
    enable_project(tmp_path)
    text = whole_skill(tmp_path / ".claude/skills/aifw-workflow")
    for path in PATHS:
        assert "| " + path.replace("-", " ") + " |" in text
    assert "model: opus" in text and not any(name in text for name in RETIRED)
