import importlib.util
import io
import json
import os
import time

import pytest

from aifw import skill_gate
from aifw.claude import check_project, install_command
from aifw.common import assets, read_yaml

PACK_SKILLS = ("ui-ux-pro-max", "impeccable", "modern-web-guidance", "web-design-guidelines", "pr")


def add_skill(home, name):
    path = home / ".claude/skills" / name / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x", encoding="utf-8")


@pytest.fixture
def home(tmp_path, monkeypatch):
    # tmp_path lives in the system temp folder, whose files the gate ignores.
    monkeypatch.setattr(skill_gate.tempfile, "gettempdir", lambda: str(tmp_path / "scratch"))
    home = tmp_path / "home"
    for name in PACK_SKILLS:
        add_skill(home, name)
    table = home / ".claude/skill-packs.yaml"
    table.write_bytes((assets() / "templates/claude/skill-packs.yaml").read_bytes())
    return home


def payload(home, tool=None, agent=None, session="s1", **tool_input):
    data = dict(session_id=session, cwd=str(home.parent / "proj"), hook_event_name="PreToolUse")
    data["transcript_path"] = str(home.parent / "transcripts/s1.jsonl")
    if agent:
        data["agent_id"] = agent
    return dict(data, tool_name=tool, tool_input=tool_input)


def call(home, tool, agent=None, **tool_input):
    out = skill_gate.handle(payload(home, tool, agent, **tool_input), home)
    return out and out["hookSpecificOutput"].get("permissionDecisionReason")


def load(home, *names, agent=None):
    for name in names:
        assert call(home, "Skill", agent, skill=name) is None


def edit(home, agent=None, path="C:\\proj\\web\\Page.TSX"):
    return call(home, "Edit", agent, file_path=path, old_string="a", new_string="b")


def brief(home, agent, text):
    file = home.parent / f"transcripts/s1/subagents/agent-{agent}.jsonl"
    file.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        dict(type="attachment"),
        dict(type="user", message=dict(content=[dict(type="text", text=text)])),
        dict(type="user", message=dict(content="Skills: pr")),
    ]
    file.write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")


UI = PACK_SKILLS[:4]


def test_file_is_denied_until_the_pack_skills_are_loaded(home):
    """SCN-SKILL-GATE-FILE"""
    reason = edit(home)
    assert all(name in reason for name in UI)
    load(home, "ui-ux-pro-max", "plugin:impeccable", "modern-web-guidance", "web-design-guidelines")
    assert edit(home) is None


def test_skills_loaded_by_the_session_do_not_count_for_a_subagent(home):
    load(home, *UI)
    assert edit(home) is None
    assert edit(home, "a1") is not None


@pytest.mark.parametrize("command", ["gh pr create --fill", "cd x && gh   pr create"])
def test_command_is_denied_without_its_skill(home, command):
    """SCN-SKILL-GATE-COMMAND"""
    assert "pr" in call(home, "Bash", command=command)
    load(home, "pr")
    assert call(home, "PowerShell", command=command) is None


def test_other_commands_pass(home):
    assert call(home, "Bash", command="gh pr view 1") is None


def test_delegation_needs_the_skills_line(home):
    """SCN-SKILL-GATE-BRIEF"""
    assert "Skills:" in call(home, "Agent", prompt="faça", subagent_type="aifw-executor")
    assert call(home, "Task", prompt="faça")  # no type is general-purpose, which edits
    assert call(home, "Agent", prompt="faça", subagent_type="Explore") is None
    assert call(home, "Agent", prompt="x\n**Skills:** pr\ny", subagent_type="aifw-quick") is None
    assert call(home, "Agent", prompt="Skills: nenhuma (ajuste de uma linha)", subagent_type="a") is None
    assert call(home, "Agent", prompt="Skills: nenhuma", subagent_type="b")
    assert call(home, "Agent", prompt="Skills:\nfaça", subagent_type="c")


def test_subagent_loads_the_skills_its_brief_names(home):
    brief(home, "a1", "faça\n- Skills: pr, `nao-instalada`\nSkills: impeccable")
    assert "pr" in edit(home, "a1", "a.py")
    assert "nao-instalada" not in edit(home, "a1", "a.py")
    load(home, "pr", agent="a1")
    assert edit(home, "a1", "a.py") is None


def test_brief_is_read_when_the_transcript_path_is_the_subagents(home):
    brief(home, "a1", "Skills: pr")
    data = payload(home, "Write", "a1", file_path="a.py", content="x")
    data["transcript_path"] = str(home.parent / "transcripts/s1/subagents/agent-a1.jsonl")
    assert skill_gate.handle(data, home)


def test_skills_none_waives_the_file_packs(home):
    brief(home, "a1", "Skills: nenhuma (ajuste de uma linha)")
    assert edit(home, "a1") is None


@pytest.mark.parametrize(
    "path", ["C:\\app\\lib\\Home_Screen.dart", "/app/lib/screens/x.dart", "C:\\db\\migrations\\1.py"]
)
def test_windows_and_case_insensitive_patterns(home, path):
    add_skill(home, "supabase-postgres-best-practices")
    assert edit(home, path=path)


def test_temp_folder_files_do_not_count(home):
    assert edit(home, path=str(home.parent / "scratch/a.html")) is None


def test_missing_skill_is_not_required_and_is_announced(home):
    """SCN-SKILL-GATE-OPEN"""
    assert edit(home, path="api/openapi.yaml") is None
    out = skill_gate.handle(dict(payload(home), hook_event_name="SessionStart"), home)
    context = out["hookSpecificOutput"]["additionalContext"]
    assert "openapi-spec-generation" in context.split("não instaladas")[1]
    assert "Skills:" in context and "MCP" in context and "/to-questionnaire" not in context
    assert "update-config" in context  # built into Claude Code, no SKILL.md on disk
    assert len(context) < 10000  # Claude Code cuts longer hook context


def test_installed_in_project_plugin_or_synced_folder(home):
    for path in (
        "proj/.claude/skills/supabase-postgres-best-practices",
        "home/.claude/plugins/cache/m/p/1/skills/sharp-edges",
        "home/.claude/skills/synced/id/docx",
    ):
        file = home.parent / path / "SKILL.md"
        file.parent.mkdir(parents=True)
        file.write_text("x")
    assert edit(home, path="a.sql")
    out = skill_gate.handle(dict(payload(home), hook_event_name="SessionStart"), home)
    context = out["hookSpecificOutput"]["additionalContext"]
    assert "sharp-edges:sharp-edges" in context and "anthropic-skills:docx" in context


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(skill_gate.time, "time", lambda: now[0])
    return lambda seconds: now.__setitem__(0, now[0] + seconds)


def test_third_attempt_is_released_and_recorded(home, clock):
    assert edit(home)
    clock(6)
    assert edit(home)
    clock(6)
    assert edit(home) is None and edit(home) is None
    log = (home / ".claude/skill-gate/s1.jsonl").read_text(encoding="utf-8")
    assert log.count('"released"') == 1
    assert edit(home, "a1")  # another agent counts its own denials


@pytest.mark.parametrize(
    "table",
    [
        "packs: [",
        "- a list",
        "enabled: false\npacks: []",
        "packs: {a: 1}",
        'packs: [{mode: required, files: "*.sql", skills: [pr]}]',
    ],
)
def test_bad_or_disabled_table_never_denies(home, table, monkeypatch, capsys):
    (home / ".claude/skill-packs.yaml").write_text(table, encoding="utf-8")
    monkeypatch.setattr(skill_gate.Path, "home", lambda: home)
    text = json.dumps(payload(home, "Edit", file_path="a.html"))
    monkeypatch.setattr("sys.stdin", io.StringIO(text))
    assert skill_gate.main() == 0
    assert "deny" not in capsys.readouterr().out


def test_odd_payloads_pass(home, monkeypatch):
    data = payload(home, "Edit", file_path="a.html")
    del data["session_id"]
    assert skill_gate.handle(data, home) is None
    assert call(home, "Read", file_path="a.html") is None
    assert skill_gate.handle(dict(payload(home, "Edit"), tool_input="?"), home) is None
    monkeypatch.setattr("sys.stdin", io.StringIO("nada"))
    assert skill_gate.main() == 0


def session_start(home):
    return skill_gate.handle(dict(payload(home), hook_event_name="SessionStart"), home)


def test_invalid_table_is_announced_at_session_start(home):
    (home / ".claude/skill-packs.yaml").write_text("packs: {a: 1}", encoding="utf-8")
    assert "tabela inválida" in session_start(home)["hookSpecificOutput"]["additionalContext"]
    assert edit(home) is None


def test_denials_in_the_same_burst_count_once(home, clock):
    assert edit(home) and edit(home) and edit(home)
    clock(6)
    assert edit(home) and edit(home)
    clock(6)
    assert edit(home) is None


@pytest.mark.parametrize("name", ["docx", "sharp-edges"])
def test_unprefixed_name_is_found_in_synced_and_plugin_folders(home, name):
    for folder in ("skills/synced/id/docx", "plugins/cache/m/p/1/skills/sharp-edges"):
        add = home / ".claude" / folder / "SKILL.md"
        add.parent.mkdir(parents=True)
        add.write_text("x")
    assert skill_gate.installed(name, home, home)


def test_missing_table_is_announced_and_a_disabled_one_is_not(home):
    table = home / ".claude/skill-packs.yaml"
    table.write_text("enabled: false\n")
    assert session_start(home) is None
    table.unlink()
    assert "aifw claude install" in session_start(home)["hookSpecificOutput"]["additionalContext"]
    assert edit(home) is None


def test_hook_error_is_shown_and_releases(home, monkeypatch, capsys):
    monkeypatch.setattr(skill_gate, "handle", lambda payload: 1 / 0)
    monkeypatch.setattr("sys.stdin", io.StringIO("{}"))
    assert skill_gate.main() == 0
    out, err = capsys.readouterr()
    assert "division by zero" in json.loads(out)["systemMessage"] and "division by zero" in err


@pytest.mark.parametrize(
    ("path", "denied"),
    [("/app/openapi/readme.json", False), ("/app/api/my-openapi.json", True), ("/app/pages/a.dart", True)],
)
def test_pattern_without_slash_matches_only_the_name(home, path, denied):
    add_skill(home, "openapi-spec-generation")
    assert bool(edit(home, path=path)) == denied


PR = "gh pr create"


@pytest.mark.parametrize(
    ("command", "denied"),
    [
        (f'git commit -m "run {PR}"', False),
        (f"echo {PR}", False),
        (f"cat <<EOF\n{PR}\nEOF", False),
        (f"git commit -m \"$(cat <<'EOF'\nuse {PR}\nEOF\n)\"", False),
        (f'echo "unterminated {PR}', False),
        (f"x=$({PR})", True),
        (f"GH_TOKEN=x {PR}", True),
        ('& "C:/Program Files/GH.EXE" pr create', True),
    ],
)
def test_only_a_command_that_runs_needs_the_skill(home, command, denied):
    assert bool(call(home, "Bash", command=command)) == denied


@pytest.mark.parametrize(
    ("tool", "command"),
    [
        ("PowerShell", f'{PR} --title "feat" --body "Resumo:`n- item 1"'),
        ("PowerShell", f'{PR} --title "Fix `"bug`"" --body "ok"'),
        ("PowerShell", f"{PR} --title \"feat\" --body @'\nDon't break\n'@"),
        ("PowerShell", f"$url = {PR} --fill"),
        ("Bash", f'{PR} --title "Fix \\"don\'t crash\\"" --body "ok"'),
        ("PowerShell", f"git push -u origin x; if ($?) {{ {PR} --fill }}"),
        ("PowerShell", f"$url = $({PR} --fill)"),
        ("PowerShell", f"({PR} --fill)"),
        ("PowerShell", ".\\.venv\\Scripts\\aifw.exe spec request-approval x"),
        ("PowerShell", f"if ($?) {{ {PR} --body @'\nDon't\n'@ }}"),
        ("PowerShell", '.\\.venv\\Scripts\\aifw.exe spec request-approval x --note "Fix `"don\'t`""'),
    ],
)
def test_command_the_shell_reader_cannot_read_still_needs_the_skill(home, tool, command):
    add_skill(home, "writing-plans")
    assert call(home, tool, command=command)


@pytest.mark.parametrize(
    ("line", "allowed"),
    [
        ("**Skills**: pr", True),
        ("**Skills:** pr", True),
        ("Skills: `nenhuma`", False),
        ("Skills: **nenhuma**", False),
        ("Skills: `nenhuma` (ajuste)", True),
        ("**Skills**:", False),
    ],
)
def test_skills_line_ignores_markdown(home, line, allowed):
    assert (call(home, "Agent", prompt=f"faça\n\n{line}", subagent_type="x") is None) == allowed


def test_markdown_in_the_brief_still_waives_and_cites(home):
    brief(home, "a1", "**Skills**: `nenhuma` (ajuste)")
    assert edit(home, "a1") is None
    brief(home, "a2", "**Skills**: `pr`")
    assert "pr" in edit(home, "a2", "a.py")


def test_agent_id_cannot_leave_the_transcript_folder(home):
    brief(home, "a1", "Skills: pr")
    outside = home.parent / "transcripts/s1/x.jsonl"
    outside.write_text(json.dumps(dict(type="user", message=dict(content="Skills: pr"))))
    assert edit(home, "a/../../x", "a.py") is None


def test_empty_transcript_path_releases(home):
    data = dict(payload(home, "Edit", "a1", file_path="/p/a.html"), transcript_path="")
    assert skill_gate.handle(data, home) is None


@pytest.mark.parametrize("key", ["files", "commands", "skills"])
def test_empty_text_in_the_table_is_refused(home, key):
    (home / ".claude/skill-packs.yaml").write_text(f'packs: [{{mode: required, {key}: [" "]}}]')
    with pytest.raises(Exception, match="non-empty"):
        skill_gate.load_table(home)


def test_old_state_is_pruned_at_session_start(home):
    old = home / ".claude/skill-gate/old.jsonl"
    old.parent.mkdir(parents=True)
    old.write_text("{}\n")
    stale = time.time() - 40 * 86400
    os.utime(old, (stale, stale))
    skill_gate.handle(dict(payload(home), hook_event_name="SessionStart"), home)
    assert not old.exists()


# --- install (SCN-SKILL-GATE-INSTALL, SCN-SKILL-GATE-OFF) ---

MINE = dict(type="command", command="meu-hook")


def settings_of(home):
    return json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))


def ours(data):
    return [
        h for entries in data.get("hooks", {}).values() for e in entries for h in e["hooks"]
        if h["command"].startswith("aifw-skills")
    ]  # fmt: skip


def test_install_is_idempotent_and_keeps_what_is_the_users(tmp_path):
    """SCN-SKILL-GATE-INSTALL"""
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    mine = dict(model="opus", hooks=dict(PreToolUse=[dict(matcher="Bash", hooks=[MINE])], Stop=[]))
    (home / ".claude/settings.json").write_text(json.dumps(mine), encoding="utf-8")
    install_command(home)
    first = (home / ".claude/settings.json").read_bytes()
    table = home / ".claude/skill-packs.yaml"
    table.write_text(table.read_text(encoding="utf-8") + "# minha\n", encoding="utf-8")
    edited = table.read_bytes()
    install_command(home)
    assert (home / ".claude/settings.json").read_bytes() == first and table.read_bytes() == edited
    data = settings_of(home)
    assert data["model"] == "opus" and data["hooks"]["Stop"] == []
    assert data["hooks"]["PreToolUse"][0] == mine["hooks"]["PreToolUse"][0]
    assert [e.get("matcher") for e in data["hooks"]["PreToolUse"][1:]] == [
        "Skill|Edit|Write|Agent|Task",
        "Bash|PowerShell",
    ]
    assert len(data["hooks"]["SessionStart"]) == 1
    assert {h["command"] for h in ours(data)} == {"aifw-skills || true"}
    assert [h["if"] for h in ours(data) if "if" in h] == [
        f"{tool}({command} *)"
        for command in ("gh pr create", "aifw spec request-approval")
        for tool in ("Bash", "PowerShell")
    ]


def test_disabled_table_removes_only_our_hooks(tmp_path):
    """SCN-SKILL-GATE-OFF"""
    home = tmp_path / "home"
    install_command(home)
    data = settings_of(home)
    data["hooks"]["PreToolUse"][0]["hooks"].append(MINE)
    (home / ".claude/settings.json").write_text(json.dumps(data), encoding="utf-8")
    (home / ".claude/skill-packs.yaml").write_text("enabled: false\n", encoding="utf-8")
    install_command(home)
    data = settings_of(home)
    assert not ours(data) and data["hooks"]["PreToolUse"][0]["hooks"] == [MINE]
    assert "SessionStart" not in data["hooks"]


@pytest.mark.parametrize(
    ("file", "text"),
    [
        ("settings.json", "{broken"),
        ("settings.json", '{// comentário\n "model": "opus"}'),
        ("settings.json", '{"hooks": {"PreToolUse": {}}}'),
        ("skill-packs.yaml", "packs: ["),
    ],
)
def test_install_leaves_unreadable_files_alone(tmp_path, file, text):
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / file).write_text(text, encoding="utf-8")
    result = install_command(home)
    assert result["hooks"].startswith("skipped")
    assert (home / ".claude" / file).read_text(encoding="utf-8") == text
    assert (home / ".claude/skills/aifw/SKILL.md").is_file()
    assert file == "settings.json" or not (home / ".claude/settings.json").exists()


def test_check_flags_a_missing_hook(tmp_path, monkeypatch):
    monkeypatch.setattr("aifw.claude.shutil.which", lambda name: name)  # whatever the PATH holds
    home = tmp_path / "home"

    def missing():
        return [f for f in check_project(tmp_path, home)["findings"] if "aifw-skills" in f]

    assert missing() == []  # no table: nothing to check
    install_command(home)
    assert missing() == []
    (home / ".claude/settings.json").unlink()
    assert missing()


def test_install_keeps_a_users_hook_with_a_similar_name(tmp_path):
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    theirs = dict(type="command", command="aifw-skills-report")
    mine = dict(hooks=dict(SessionStart=[dict(hooks=[theirs])]))
    (home / ".claude/settings.json").write_text(json.dumps(mine), encoding="utf-8")
    install_command(home)
    assert settings_of(home)["hooks"]["SessionStart"][0]["hooks"] == [theirs]


def test_failed_write_keeps_the_settings_and_leaves_no_temp_file(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude/settings.json").write_text("{}", encoding="utf-8")

    def refuse(*_):
        raise PermissionError("em uso")

    monkeypatch.setattr("aifw.claude.os.replace", refuse)
    assert install_command(home)["hooks"].startswith("skipped")
    assert (home / ".claude/settings.json").read_text() == "{}"
    assert not list((home / ".claude").glob("*.tmp"))


def test_check_flags_the_command_missing_from_path(tmp_path, monkeypatch):
    home = tmp_path / "home"
    install_command(home)
    monkeypatch.setattr("aifw.claude.shutil.which", lambda name: None)
    findings = check_project(tmp_path, home)["findings"]
    assert any("aifw-skills is not on PATH" in f for f in findings)


def test_default_table_is_well_formed():
    table = read_yaml(assets() / "templates/claude/skill-packs.yaml")
    assert table["version"] == 1 and table["enabled"] is True
    assert {p["mode"] for p in table["packs"]} == {"required", "suggested", "remind"}
    assert "aifw-executor" not in table["read_only_agents"]


def test_skill_usage_counts_sessions_and_subagents(tmp_path):
    spec = importlib.util.spec_from_file_location("skill_usage", assets() / "scripts/skill_usage.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    def use(skill):
        block = dict(type="tool_use", id=skill, name="Skill", input=dict(skill=skill))
        return json.dumps(dict(message=dict(content=[block]), secret="private talk"))

    subagents = tmp_path / "p/s1/subagents"
    subagents.mkdir(parents=True)
    (tmp_path / "p/s1.jsonl").write_text(use("pr") + "\n" + use("pr"), encoding="utf-8")
    for agent, kind, body in (
        ("a", "aifw-executor", use("pr")),
        ("b", "aifw-quick", ""),
        ("c", "Explore", ""),
    ):
        (subagents / f"agent-{agent}.jsonl").write_text(body, encoding="utf-8")
        (subagents / f"agent-{agent}.meta.json").write_text(json.dumps(dict(agentType=kind)))
    report = script.report(tmp_path)
    assert "sessões: 1, com skill: 1" in report
    assert "subagentes: 3, com skill: 1" in report
    assert "subagentes de execução: 2, com skill: 1" in report
    assert "pr: 1 sessões, 1 subagentes" in report and "private" not in report


def test_install_copies_the_owner_style_skill(tmp_path):
    """SCN-SKILL-GATE-MY-STYLE-INSTALL"""
    install_command(tmp_path)
    result = install_command(tmp_path)
    target = tmp_path / ".claude/skills/my-style/SKILL.md"
    assert result["style"] == str(target)
    assert target.read_bytes() == (assets() / "templates/claude/skills/my-style/SKILL.md").read_bytes()


@pytest.mark.parametrize("path", ["/app/lib/app/x.dart", "/app/python/aifw/x.py"])
def test_code_pack_requires_the_owner_style(home, path):
    """SCN-SKILL-GATE-MY-STYLE-PACK"""
    add_skill(home, "my-style")
    assert "my-style" in edit(home, path=path)
    load(home, "my-style")
    assert edit(home, path=path) is None
