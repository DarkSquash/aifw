"""The hook split in four modules: the core stays named everywhere and the import order holds (PRAC-24)."""

import ast
from pathlib import Path
import subprocess

import pytest
import yaml

from aifw import assessment

ROOT = Path(__file__).resolve().parent.parent
NEW = ("hook_control.py", "hook_roles.py", "hook_session.py")
CORE = ("hooks.py", *NEW, "shell.py", "indirect.py")


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, stdin=subprocess.DEVNULL)


# SCN-ASSESSOR-HOOK-CORE
@pytest.mark.parametrize("name", ["python/aifw/hook_session.py", "python/aifw/hook_roles.py"])
def test_a_diff_in_a_hook_module_calls_security(tmp_path, name):
    file = tmp_path / name
    file.parent.mkdir(parents=True)
    file.write_text("x = 1\n", encoding="utf-8")
    git(tmp_path, "init", "-q")
    git(tmp_path, "-c", "user.email=t@t", "-c", "user.name=t", "add", ".")
    git(tmp_path, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base")
    file.write_text("x = 2\n", encoding="utf-8")
    assert assessment.diff_triggers(tmp_path)["security"] == [name]


@pytest.mark.parametrize("module", NEW)
def test_new_modules_do_not_import_the_entry(module):
    tree = ast.parse((ROOT / "python/aifw" / module).read_text(encoding="utf-8"))
    imported = [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    imported += [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
    assert not [m for m in imported if m in ("hooks", "aifw.hooks")]
    for n in ast.walk(tree):  # from . import hooks
        if isinstance(n, ast.ImportFrom) and n.module is None:
            assert "hooks" not in [a.name for a in n.names]


def test_session_paths_cover_the_hook_core():
    paths = yaml.safe_load((ROOT / ".aifw/permissions.yaml").read_text(encoding="utf-8"))
    assert set(paths["orchestration"]["sessionPaths"]) >= {f"python/aifw/{m}" for m in CORE}


def test_entry_names_stay_in_hooks():
    from aifw.hooks import HANDLERS, evaluate, handle, main

    assert callable(main) and callable(handle) and callable(evaluate) and "PreToolUse" in HANDLERS
