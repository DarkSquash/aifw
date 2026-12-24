"""aifw hook explain, aifw claude disable and the impasse exits (change audit-structure-commands)."""

import json

import pytest

from aifw import claude, impasse
from aifw.cli import create_parser, execute, main
from aifw.common import AifwError
from aifw.hooks import evaluate
from test_workflows import init

AT = "2026-12-20T10:00:00Z"


@pytest.fixture
def project(tmp_path):
    init(tmp_path)
    return tmp_path


def run(root, *args):
    return execute(create_parser().parse_args([*args, "--json"]), root)


def snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


# SCN-HOOK-EXPLAIN
def test_explain_reports_the_decision_without_writing(project, tmp_path_factory):
    before = snapshot(project)
    approval, code = run(
        project, "hook", "explain", "--command", "aifw spec approve x --by human:me --record r"
    )
    assert code == 0 and approval["decision"] == "deny"
    assert any("own terminal" in r for r in approval["reasons"])
    push = run(project, "hook", "explain", "--command", "git push origin main")[0]
    assert push["decision"] == "ask" and push["parts"] == ["git-remote"]
    status = run(project, "hook", "explain", "--command", "git status")[0]
    assert status == dict(status, decision="allow", reasons=[], parts=["read-only"])
    assert "orchestration" in status["note"]
    edit = run(project, "hook", "explain", "--tool", "Edit", "--file", "a.py")[0]
    assert edit["decision"] == "allow" and edit["parts"] == ["filesystem-write"]
    payload = tmp_path_factory.mktemp("in") / "call.json"
    payload.write_text(
        json.dumps(dict(tool_name="Bash", tool_input=dict(command="git push origin main"), cwd=str(project)))
    )
    assert run(project, "hook", "explain", "--input", str(payload))[0] == push
    assert snapshot(project) == before


def test_explain_rejects_missing_or_mixed_input(project, tmp_path_factory):
    with pytest.raises(AifwError):
        run(project, "hook", "explain")
    payload = tmp_path_factory.mktemp("in") / "call.json"
    payload.write_text(json.dumps(dict(tool_name="Bash", tool_input=dict(command="ls"))))
    with pytest.raises(AifwError):
        run(project, "hook", "explain", "--input", str(payload), "--command", "ls")


def test_explain_file_alone_is_an_edit(project):
    core = run(project, "hook", "explain", "--file", ".aifw/runs/x.jsonl")[0]
    assert (
        core["decision"] == "deny"
        and core == run(project, "hook", "explain", "--tool", "Edit", "--file", ".aifw/runs/x.jsonl")[0]
    )
    plain = run(project, "hook", "explain", "--file", "a.py")[0]
    assert plain["decision"] == "allow" and plain["parts"] == ["filesystem-write"]


@pytest.mark.parametrize(
    "payload",
    [
        dict(tool_name="Edit", tool_input="a.py"),
        dict(tool_name="Edit", tool_input=["a.py"]),
        dict(tool_input=dict(command="ls")),
        dict(tool_name=3, tool_input=dict(command="ls")),
    ],
)
def test_explain_rejects_malformed_input(project, tmp_path_factory, payload, capsys, monkeypatch):
    path = tmp_path_factory.mktemp("in") / "call.json"
    path.write_text(json.dumps(payload))
    with pytest.raises(AifwError, match="--input"):
        run(project, "hook", "explain", "--input", str(path))
    monkeypatch.chdir(project)
    assert main(["hook", "explain", "--input", str(path)]) == 1
    assert "--input" in capsys.readouterr().err


def test_impasse_decide_help_covers_rejection():
    leaf = create_parser().command_parsers[("impasse", "decide")]
    assert "rejecting" in leaf.description
    reject = next(a for a in leaf._actions if "--reject" in a.option_strings)
    assert "OPEN" in reject.help


def enabled_with_user_changes(root):
    claude.enable_project(root)
    settings_file = root / ".claude/settings.json"
    settings = json.loads(settings_file.read_text(encoding="utf-8"))
    notify = dict(type="command", command="npm run notify-done")
    settings["hooks"]["Stop"][0]["hooks"].append(notify)
    settings["model"] = "opus"
    settings_file.write_text(json.dumps(settings), encoding="utf-8")
    edited = root / ".claude/agents/aifw-qa.md"
    edited.write_text(edited.read_text(encoding="utf-8") + "\nmy note\n", encoding="utf-8")
    (root / ".claude/settings.local.json").write_text('{"env": {"MINE": "1"}}', encoding="utf-8")
    return notify


# SCN-HOOK-DISABLE
def test_disable_undoes_enable_and_keeps_what_the_person_wrote(project):
    notify = enabled_with_user_changes(project)
    local = (project / ".claude/settings.local.json").read_bytes()
    kept_before = {p: v for p, v in snapshot(project).items() if p == "aifw.yaml" or p.startswith(".aifw/")}
    result = claude.disable_project(project)
    settings = json.loads((project / ".claude/settings.json").read_text(encoding="utf-8"))
    assert "aifw-hook" not in json.dumps(settings)
    assert settings == dict(model="opus", hooks=dict(Stop=[dict(hooks=[notify])]))
    assert not (project / ".claude/skills/aifw-workflow").exists()
    assert [p.name for p in (project / ".claude/agents").iterdir()] == ["aifw-qa.md"]
    assert result["kept"] == [".claude/agents/aifw-qa.md"]
    assert ".claude/skills/aifw-workflow/SKILL.md" in result["removed"]
    assert (project / ".claude/settings.local.json").read_bytes() == local
    assert any("graphify hook uninstall" in step for step in result["manual"])
    assert {
        p: v for p, v in snapshot(project).items() if p == "aifw.yaml" or p.startswith(".aifw/")
    } == kept_before
    claude.enable_project(project)
    findings = claude.check_project(project, project / "home")["findings"]
    assert not [f for f in findings if f.startswith(("hook ", "subagent", "project skill"))]
    assert (project / ".claude/settings.local.json").read_bytes() == local


def test_enable_rejects_the_removed_headroom_option(capsys):
    assert main(["claude", "enable", "--headroom", "on"]) == 1
    assert "unrecognized arguments: --headroom" in capsys.readouterr().err


def test_disable_refuses_a_malformed_settings_file(project):
    claude.enable_project(project)
    (project / ".claude/settings.json").write_text('{"hooks": []}', encoding="utf-8")
    with pytest.raises(AifwError) as error:
        claude.disable_project(project)
    assert error.value.code == "POLICY_CONFLICT"
    assert (project / ".claude/skills/aifw-workflow/SKILL.md").is_file()


# SCN-HOOK-DISABLE-AGENT
def test_agent_cannot_disable(project, monkeypatch, capsys):
    claude.enable_project(project)
    settings = (project / ".claude/settings.json").read_bytes()
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.chdir(project)
    assert main(["claude", "disable"]) == 2
    assert capsys.readouterr().err.startswith("APPROVAL_REQUIRED")
    assert (project / ".claude/settings.json").read_bytes() == settings
    level, _ = evaluate(project, "Bash", dict(command="aifw claude disable"))
    assert level == "deny"


def under_review(case_id="x"):
    case = impasse.create_impasse_case(f"impasse:{case_id}", "L2")
    for n in (1, 2):
        case = impasse.record_attempt(
            case,
            dict(
                id=f"a{n}",
                hypothesis=f"cause {n}",
                intervention=f"fix {n}",
                evidence=["log"],
                outcome="failure",
                occurredAt=AT,
            ),
        )
    return impasse.request_human_review(case, dict(suspectedRuleId="r", explanation="e", proposedChange="p"))


# SCN-AIFW-IMPASSE-REJECT
def test_reject_returns_the_case_to_open_and_keeps_edits_frozen(project):
    decision = dict(approved=False, decisionRecord="d.md", decidedBy="human:me", decidedAt=AT)
    case = impasse.apply_human_decision(under_review(), decision)
    assert case["state"] == "OPEN" and case["humanDecision"]["approved"] is False
    impasse.save_case(project, case)
    assert evaluate(project, "Edit", dict(file_path="a.py"))[0] == "deny"


def test_decide_reject_through_the_cli(project, monkeypatch):
    monkeypatch.setattr("aifw.cli.confirm_human", lambda *_: None)
    impasse.save_case(project, under_review())
    (project / "d.md").write_text("no")
    case, code = run(
        project,
        *("impasse", "decide", "--id", "x", "--record", "d.md", "--by", "human:me", "--at", AT, "--reject"),
    )
    assert code == 2 and case["state"] == "OPEN" and case["humanDecision"]["approved"] is False


# SCN-AIFW-IMPASSE-CLOSE
def test_close_resolves_and_unfreezes(project, monkeypatch, capsys):
    open_case = dict(under_review(), state="OPEN")
    impasse.save_case(project, open_case)
    assert evaluate(project, "Edit", dict(file_path="a.py"))[0] == "deny"
    assert (
        evaluate(project, "Bash", dict(command='aifw impasse close --id x --by human:me --reason "ok"'))[0]
        == "deny"
    )
    monkeypatch.setattr("aifw.cli.confirm_human", lambda *_: None)
    case, code = run(project, *("impasse", "close", "--id", "x", "--by", "human:me", "--reason", "moved on"))
    assert code == 0 and case["state"] == "RESOLVED" and not case["stopDestructiveChanges"]
    assert case["closure"]["closedBy"] == "human:me" and case["closure"]["reason"] == "moved on"
    assert impasse.load_case(project, "x")["state"] == "RESOLVED"
    assert evaluate(project, "Edit", dict(file_path="a.py")) is None
    with pytest.raises(AifwError) as error:
        run(project, *("impasse", "close", "--id", "x", "--by", "human:me", "--reason", "again"))
    assert error.value.code == "NOT_READY"


def test_open_with_an_existing_id_is_an_aifw_error(project, monkeypatch, capsys):
    monkeypatch.chdir(project)
    assert main(["impasse", "open", "--id", "dup", "--impact", "L2"]) == 0
    capsys.readouterr()
    assert main(["impasse", "open", "--id", "dup", "--impact", "L2"]) == 1
    err = capsys.readouterr().err
    assert err.startswith("NOT_READY") and "impasse:dup" in err
