import json

import pytest

from aifw import assessment
from aifw.assessment import enabled, pending_notices, record_verdicts, settings
from aifw.cli import create_parser
from aifw.common import AifwError, FEATURES, read_yaml, validate
from aifw.hooks import handle
from test_assessment import project, set_spec  # noqa: F401 - fixture


def test_manifest_listing_decisions_validates_and_loads(project):  # noqa: F811
    set_spec(project, assessment=dict(mode="shadow", features=["tasks", "decisions"]))
    validate(read_yaml(project / "aifw.yaml"), "project-manifest.schema.json")
    assert "decisions" not in FEATURES
    assert settings(project)["features"] == ["tasks", "decisions"]
    assert enabled(project, "tasks") and "decisions" not in assessment.LOGS


def test_reminders_never_mention_decisions(project):  # noqa: F811
    set_spec(project, assessment=dict(mode="shadow", features=["tasks", "decisions"]))
    log = project / ".aifw/assessments/decisions.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text("".join(json.dumps(dict(id=i)) + "\n" for i in range(1, 51)), encoding="utf-8")
    assert not any("decisions" in notice for notice in pending_notices(project))
    start = handle(dict(cwd=str(project), hook_event_name="SessionStart", session_id="s"))
    assert "decisions" not in start["hookSpecificOutput"]["additionalContext"].replace("docs/decisions", "")


def test_assess_verdict_refuses_the_decisions_feature(project):  # noqa: F811
    with pytest.raises(AifwError):
        record_verdicts(project, [1], "human:me", feature="decisions")
    with pytest.raises(AifwError):
        create_parser().parse_args(
            ["assess", "verdict", "--id", "1", "--agree", "--by", "human:me", "--feature", "decisions"]
        )


def test_manifest_listing_context_validates_and_the_feature_is_gone(project):  # noqa: F811
    set_spec(project, assessment=dict(mode="shadow", features=["tasks", "context"]))
    validate(read_yaml(project / "aifw.yaml"), "project-manifest.schema.json")
    assert "context" not in FEATURES and "context" not in assessment.LOGS
    with pytest.raises(AifwError):
        record_verdicts(project, [1], "human:me", feature="context")
    with pytest.raises(AifwError):
        create_parser().parse_args(
            ["assess", "verdict", "--id", "1", "--agree", "--by", "human:me", "--feature", "context"]
        )
    assert not any("context" in notice for notice in pending_notices(project))
