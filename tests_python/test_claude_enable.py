"""`aifw claude enable`/`check`: stale copies, user hooks kept, settings shape; build and CLI reference."""

from hashlib import sha256
import importlib.util
import json
from pathlib import Path

import pytest
import setuptools
from setuptools.command.build_py import build_py

from aifw import __version__
from aifw.claude import HASH, STAMP, HOOKS, check_project, enable_project
from aifw.cli import create_parser, execute
from aifw.common import AifwError
from test_workflows import init

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def project(tmp_path):
    init(tmp_path)
    return tmp_path


def settings_file(root):
    return root / ".claude/settings.json"


def stale(body):
    """A copy stamped with this version whose hash matches a body other than the current template."""
    return (
        body
        + "\n\n"
        + STAMP.format(__version__)
        + "\n"
        + HASH.format(sha256(body.encode()).hexdigest())
        + "\n"
    )


# SCN-SUBAGENTS-CHECK-CONTENT
def test_check_flags_copies_that_differ_from_the_template(project):
    enable_project(project)
    home = project / "home"
    assert not [f for f in check_project(project, home)["findings"] if "aifw-qa" in f or "aifw-workflow" in f]
    (project / ".claude/agents/aifw-qa.md").write_text(stale("old qa"), encoding="utf-8")
    (project / ".claude/skills/aifw-workflow/SKILL.md").write_text(stale("old skill"), encoding="utf-8")
    (project / ".claude/agents/aifw-quick.md").write_text(
        "no footer\n" + STAMP.format(__version__), encoding="utf-8"
    )
    findings = check_project(project, home)["findings"]
    assert any("aifw-qa" in f for f in findings)
    assert any("aifw-workflow" in f for f in findings)
    assert any("aifw-quick" in f for f in findings)
    enable_project(project)
    findings = check_project(project, home)["findings"]
    assert not [f for f in findings if f.startswith(("subagent", "project skill"))]


def write_settings(root, value):
    settings_file(root).parent.mkdir(parents=True, exist_ok=True)
    settings_file(root).write_text(json.dumps(value), encoding="utf-8")


# SCN-HOOK-ENABLE-KEEP-USER
def test_enable_keeps_user_hooks_next_to_ours(project):
    notify = dict(type="command", command="npm run notify-done")
    wrapper = dict(type="command", command="./scripts/my-aifw-hook-wrapper.sh")
    mixed = dict(hooks=[*HOOKS["Stop"]["hooks"], notify])
    write_settings(
        project, dict(hooks=dict(Stop=[mixed], PreToolUse=[dict(matcher="Bash", hooks=[wrapper])]))
    )
    enable_project(project)
    hooks = json.loads(settings_file(project).read_text(encoding="utf-8"))["hooks"]
    assert hooks["Stop"] == [dict(hooks=[notify]), HOOKS["Stop"]]
    assert hooks["PreToolUse"] == [dict(matcher="Bash", hooks=[wrapper]), HOOKS["PreToolUse"]]
    assert not [f for f in check_project(project, project / "home")["findings"] if f.startswith("hook ")]
    assert enable_project(project)["hooksChanged"] == []


def test_old_aifw_hooks_are_still_ours(project):
    old = dict(type="command", command="aifw-hook || true", shell="bash", timeout=60, **{"async": True})
    judge = dict(type="command", command="aifw assess judge --hook || true")
    write_settings(
        project, dict(hooks=dict(Stop=[dict(hooks=[old])], PreToolUse=[dict(matcher="Bash", hooks=[judge])]))
    )
    enable_project(project)
    hooks = json.loads(settings_file(project).read_text(encoding="utf-8"))["hooks"]
    assert hooks["Stop"] == [HOOKS["Stop"]] and hooks["PreToolUse"] == [HOOKS["PreToolUse"]]


# SCN-HOOK-SETTINGS-SHAPE
@pytest.mark.parametrize(
    "value",
    [
        dict(hooks=None),
        dict(hooks=dict(Stop=dict(hooks=[]))),
        dict(hooks=dict(Stop=["aifw-hook"])),
        dict(hooks=dict(Stop=[dict(hooks=None)])),
        [],
    ],
)
def test_unexpected_settings_shape_is_a_policy_conflict(project, value):
    write_settings(project, value)
    before = settings_file(project).read_text(encoding="utf-8")
    for call in (lambda: enable_project(project), lambda: check_project(project, project / "home")):
        with pytest.raises(AifwError) as error:
            call()
        assert error.value.code == "POLICY_CONFLICT" and "settings.json" in str(error.value)
    assert settings_file(project).read_text(encoding="utf-8") == before


@pytest.mark.parametrize("value", [dict(hooks=None), dict(hooks=dict(Stop=[dict(hooks=None)]))])
def test_doctor_reports_the_claude_error_without_failing(project, value):
    write_settings(project, value)
    value, _ = execute(create_parser().parse_args(["doctor"]), project)
    assert "POLICY_CONFLICT" in str(value["claude"]) and "settings.json" in str(value["claude"])


def test_build_drops_files_removed_from_the_package(tmp_path, monkeypatch):
    """Runs only BuildWithAssets' own step: the setuptools build_py itself is stubbed out."""
    captured = {}
    monkeypatch.setattr(setuptools, "setup", lambda **kw: captured.update(kw))
    exec(
        compile((ROOT / "setup.py").read_text(encoding="utf-8"), "setup.py", "exec"),
        {"__file__": str(ROOT / "setup.py")},
    )
    monkeypatch.setattr(build_py, "run", lambda self: None)
    command = captured["cmdclass"]["build_py"](setuptools.Distribution())
    command.build_lib = str(tmp_path)
    (tmp_path / "aifw").mkdir()
    (tmp_path / "aifw/removed.py").write_text("", encoding="utf-8")
    command.run()
    assert not (tmp_path / "aifw/removed.py").exists()
    assert (tmp_path / "aifw/data/CONSTITUTION.md").is_file()


def test_cli_reference_ignores_terminal_width_and_color(monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "generate_cli_reference", ROOT / "scripts/generate_cli_reference.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for name in ("NO_COLOR", "PYTHON_COLORS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("COLUMNS", "80")
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    plain = module.render()
    monkeypatch.setenv("COLUMNS", "200")
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("PYTHON_COLORS", raising=False)
    wide = module.render()
    assert "\x1b" not in wide and wide == plain
