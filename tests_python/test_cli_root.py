"""The CLI finds the project root like the hook, and verified blockers exit 2."""

import json

import pytest
from test_cli import cli, result

from aifw import cli as module
from aifw.common import AifwError


def project(tmp_path):
    root = tmp_path / "p"
    root.mkdir()
    result(root, "init", "--id", "northstar", "--name", "Northstar")
    return root


def test_subfolder_uses_project_root(tmp_path):
    """SCN-AIFW-CLI-ROOT-SUBFOLDER"""
    root = project(tmp_path)
    sub = root / "src"
    sub.mkdir()
    result(root, "spec", "new", "login", "--title", "Login", "--summary", "Add login.", "--level", "L1")
    assert [c["id"] for c in result(sub, "spec", "list")] == ["login"]
    result(sub, "impasse", "open", "--id", "sub-case", "--impact", "L1")
    assert (root / ".aifw/impasses/sub-case.yaml").is_file()
    assert not (sub / ".aifw").exists()


def test_missing_root_and_nested_init(tmp_path):
    """SCN-AIFW-CLI-ROOT-MISSING"""
    outside = tmp_path / "outside"
    outside.mkdir()
    process = cli(outside, "spec", "list")
    assert process.returncode == 1
    assert process.stderr.startswith("NOT_READY") and "aifw init" in process.stderr
    root = project(tmp_path)
    sub = root / "src"
    sub.mkdir()
    process = cli(sub, "init", "--id", "inner", "--name", "Inner")
    assert process.returncode == 1
    assert process.stderr.startswith("POLICY_CONFLICT") and str(root / "aifw.yaml") in process.stderr
    assert list(sub.iterdir()) == []


def test_projectless_commands_run_outside_a_project(tmp_path, monkeypatch):
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    for command in (("template", "list"), ("claude", "install"), ("claude", "projects")):
        process = cli(outside, *command)
        assert process.returncode == 0, process.stderr
    assert cli(outside, "doctor").returncode in {0, 2}
    assert "NOT_READY" not in cli(outside, "doctor").stderr
    result(outside, "init", "--id", "fresh", "--name", "Fresh")


def test_verified_blockers_exit_2_and_bad_input_exits_1(tmp_path):
    """SCN-AIFW-EXIT-BLOCKED"""
    root = project(tmp_path)
    for change in ("nodelta", "draft"):
        result(root, "spec", "new", change, "--title", "T", "--summary", "S.", "--level", "L2")
    blocked = cli(root, "spec", "status", "nodelta", "--set", "ready")
    assert blocked.returncode == 2, blocked.stderr
    assert blocked.stderr.startswith("BLOCKED")
    archive = cli(root, "spec", "archive", "draft")
    assert archive.returncode == 2, archive.stderr
    missing = cli(root, "spec", "status", "absent")
    assert missing.returncode == 1
    assert missing.stderr.startswith("NOT_READY")


def test_frozen_impasse_attempt_exits_2(tmp_path):
    root = project(tmp_path)
    (root / "log.txt").write_text("run")
    result(root, "impasse", "open", "--id", "loop", "--impact", "L1")
    attempt = ("impasse", "attempt", "--id", "loop", "--hypothesis", "h", "--intervention", "i")
    attempt += ("--evidence", "log.txt", "--outcome", "failure")
    cli(root, *attempt)
    assert json.loads(cli(root, *attempt, "--json").stdout)["state"] == "OPEN"
    frozen = cli(root, *attempt)
    assert frozen.returncode == 2
    assert frozen.stderr.startswith("IMPASSE_OPEN")


def test_refused_approval_names_the_windows_terminals(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setattr(module.os, "name", "nt")
    with pytest.raises(AifwError, match="PowerShell or Windows Terminal"):
        module.confirm_human("human:me", "demo")
    monkeypatch.setattr(module.os, "name", "posix")
    with pytest.raises(AifwError) as error:
        module.confirm_human("human:me", "demo")
    assert "PowerShell" not in str(error.value)
