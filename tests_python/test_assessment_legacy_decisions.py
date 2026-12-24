import json


from aifw.assessment import enabled, settings
from aifw.common import read_yaml, validate
from aifw.hooks import handle
from test_assessment import project, set_spec  # noqa: F401 - fixture


def test_manifest_listing_decisions_validates_and_loads(project):  # noqa: F811
    set_spec(project, assessment=dict(mode="shadow", features=["tasks", "decisions"]))
    validate(read_yaml(project / "aifw.yaml"), "project-manifest.schema.json")
    assert settings(project)["features"] == ["tasks", "decisions"]
    assert enabled(project, "tasks")


def test_reminders_never_mention_decisions(project):  # noqa: F811
    set_spec(project, assessment=dict(mode="shadow", features=["tasks", "decisions"]))
    log = project / ".aifw/assessments/decisions.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text("".join(json.dumps(dict(id=i)) + "\n" for i in range(1, 51)), encoding="utf-8")
    start = handle(dict(cwd=str(project), hook_event_name="SessionStart", session_id="s"))
    assert "decisions" not in start["hookSpecificOutput"]["additionalContext"].replace("docs/decisions", "")


def test_manifest_listing_context_validates_and_loads(project):  # noqa: F811
    set_spec(project, assessment=dict(mode="shadow", features=["tasks", "context"]))
    validate(read_yaml(project / "aifw.yaml"), "project-manifest.schema.json")
    assert enabled(project, "tasks")
