"""The assessor keeps only the tasks feature (REQ-ASSESSOR-TASKS-ONLY, REQ-ASSESSOR-FAIL-FAST)."""

import io
import json
from pathlib import Path
import urllib.error

import pytest

from aifw import assessment, intake, specs
from aifw.cli import create_parser, execute
from aifw.common import API, AifwError, FEATURES, read_yaml, validate, write_yaml
from aifw.hooks import handle
from test_assessment import fake, set_spec
from test_workflows import AT, init

TASK = "Reescrever a busca do app para aceitar erros de digitação"


@pytest.fixture
def project(tmp_path, monkeypatch):
    init(tmp_path)
    set_spec(
        tmp_path,
        assessment=dict(mode="on", features=["tasks", "impasse", "intake", "traceability"]),
        externalAllowlist=["openrouter"],
    )
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    return tmp_path


@pytest.fixture
def calls(monkeypatch):
    """A decision service that answers the task questions and counts every call."""
    seen = []
    answer = fake("L1", "média", "simples")

    def decide(model, state, questions):
        seen.append(state)
        return {k: answer(model, state, k)[0] if k in assessment.QUESTIONS else {} for k in questions}, 0.0

    monkeypatch.setattr(assessment, "decide", decide)
    return seen


def run(root, *argv):
    return execute(create_parser().parse_args([*argv, "--json"]), root)


def prompt(root, text):
    return handle(dict(cwd=str(root), hook_event_name="UserPromptSubmit", session_id="s", prompt=text))


# SCN-ASSESSOR-TASKS-ONLY


def test_only_tasks_is_a_feature():
    assert FEATURES == ("tasks",)


def test_the_three_commands_never_call_the_service(project, calls):
    run(project, "impasse", "open", "--id", "login", "--impact", "L2")
    for n in (1, 2):
        value, _ = run(
            project,
            *("impasse", "attempt", "--id", "login", "--outcome", "failure", "--at", AT),
            *("--hypothesis", f"cause {n}", "--intervention", f"fix {n}", "--evidence", "log.txt"),
        )
        assert "assessment" not in value
    intake.set_charter_field(project, "problem", "a definir")
    value, _ = run(project, "intake", "status")
    assert "assessment" not in value
    specs.create_change(project, dict(id="login", title="Login", summary="S", level="L2", createdAt=AT))
    scenario = dict(id="SCN-LOCK", given=["um usuário"], when=["ele erra"], then=["a conta trava"])
    requirement = dict(id="REQ-LOCK", strength="MUST", statement="Travar a conta", scenarios=[scenario])
    delta = dict(
        apiVersion=API,
        kind="CapabilityDelta",
        changeId="login",
        capability="auth",
        title="Autenticação",
        purpose="Controlar o acesso",
        operations=dict(added=[requirement], modified=[], removed=[]),
    )
    write_yaml(specs.change_dir(project, "login") / "specs/auth.delta.yaml", delta)
    value, _ = run(project, "spec", "analyze", "login")
    assert "assessment" not in value
    assert calls == []
    assert prompt(project, TASK)["hookSpecificOutput"]["additionalContext"]
    assert calls  # the person's request still reaches the service


def test_report_refuses_the_cut_features_and_has_no_activation_criteria(project, calls):
    for feature in ("impasse", "intake", "traceability"):
        with pytest.raises(AifwError):
            create_parser().parse_args(["assess", "report", "--feature", feature])
        with pytest.raises(AifwError):
            assessment.report(project, feature)
        with pytest.raises(AifwError):
            assessment.record_verdicts(project, [1], "human:me", feature=feature)
    prompt(project, TASK)
    value, _ = run(project, "assess", "report")
    assert "criteria" not in value["summary"] and "criteriaMet" not in value["summary"]
    assert value["summary"]["criticalDemoted"] == []
    text = assessment.render_report(value)
    assert "ativação" not in text and "meta:" not in text


@pytest.mark.parametrize(("mode", "on"), [("on", True), ("shadow", True), ("off", False)])
def test_mode_on_and_shadow_turn_the_assessor_on(project, mode, on):
    set_spec(project, assessment=dict(mode=mode))
    validate(read_yaml(project / "aifw.yaml"), "project-manifest.schema.json")
    assert assessment.enabled(project, "tasks") is on
    assert (assessment.blocker(assessment.settings(project)) is None) is on
    if not on:
        assert "mode to on" in assessment.blocker(assessment.settings(project))


def test_a_manifest_with_the_old_feature_names_stays_valid(project):
    validate(read_yaml(project / "aifw.yaml"), "project-manifest.schema.json")
    assert assessment.enabled(project, "tasks")
    assert set(assessment.LOGS) == {"tasks"}


def test_this_repository_uses_mode_on_and_only_tasks():
    config = read_yaml(Path(__file__).resolve().parents[1] / "aifw.yaml")["spec"]["assessment"]
    assert config["mode"] == "on" and config["features"] == ["tasks"]


# SCN-ASSESSOR-FAIL-FAST


def test_a_401_is_asked_once_and_the_request_goes_on(project, monkeypatch):
    sent = []

    def urlopen(request, timeout=None):
        sent.append(json.loads(request.data)["questions"])
        raise urllib.error.HTTPError(assessment.URL, 401, "no", {}, io.BytesIO(b""))

    monkeypatch.setattr(assessment.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(assessment.time, "sleep", lambda _: None)
    context = prompt(project, TASK)["hookSpecificOutput"]["additionalContext"]
    assert "indisponível" in context
    asked = [key for questions in sent for key in questions]
    assert sorted(asked) == sorted(assessment.QUESTIONS)  # each question once, none repeated
