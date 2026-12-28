"""conftest.py empties the tmp_path of a test that passed (ADR-0104)."""

import os
from pathlib import Path
import shutil
import subprocess
import sys

INNER = """
import os, stat
import pytest

def make(tmp_path):
    (tmp_path / "readonly").write_text("x")
    os.chmod(tmp_path / "readonly", stat.S_IREAD)

def test_ok(tmp_path):
    make(tmp_path)

def test_bad(tmp_path):
    make(tmp_path)
    assert False

@pytest.fixture
def broken_setup(tmp_path):
    make(tmp_path)
    raise RuntimeError

@pytest.fixture
def broken_teardown(tmp_path):
    make(tmp_path)
    yield
    raise RuntimeError

def test_setup(broken_setup):
    pass

def test_teardown(broken_teardown):
    pass

def record(tmp_path):
    with open("paths.txt", "a") as f:
        f.write(str(tmp_path) + chr(10))

def test_same_first_thirty_characters_one(tmp_path):
    record(tmp_path)

def test_same_first_thirty_characters_two(tmp_path):
    record(tmp_path)
"""


def test_only_a_failed_test_keeps_its_files(tmp_path):
    shutil.copy(Path(__file__).with_name("conftest.py"), tmp_path)
    (tmp_path / "test_inner.py").write_text(INNER, encoding="utf-8")
    temproot = tmp_path / "temproot"
    temproot.mkdir()
    env = {**os.environ, "PYTEST_DEBUG_TEMPROOT": str(temproot), "PYTEST_ADDOPTS": ""}
    env["PYTHONPATH"] = str(Path(__file__).parents[1] / "python")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_inner.py"],
        cwd=tmp_path, env=env, capture_output=True, text=True, timeout=120,
    )  # fmt: skip
    assert "1 failed, 4 passed, 2 errors" in result.stdout, result.stdout + result.stderr
    kept = {p.parent.name for p in temproot.rglob("readonly")}
    assert kept == {"test_bad0", "test_setup0", "test_teardown0"}
    assert list(next(temproot.rglob("test_ok0")).iterdir()) == []
    first, second = (tmp_path / "paths.txt").read_text().splitlines()
    assert first != second
