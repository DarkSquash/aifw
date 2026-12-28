from contextlib import suppress
import os
import shutil
import stat
import sys

import pytest

FAILED = pytest.StashKey[bool]()


def _force_remove(func, path, _):
    """rmtree stops at read-only files (git objects on Windows); never fail the test over it."""
    with suppress(Exception):
        if not os.path.islink(path):
            os.chmod(path, stat.S_IRWXU)
        func(path)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if report.failed:
        item.stash[FAILED] = True
    # Emptied so pytest's later pruning is cheap; the folder stays so no test reuses its path (ADR-0104).
    path = getattr(item, "funcargs", {}).get("tmp_path")
    if report.when == "teardown" and path and not item.stash.get(FAILED, False):
        shutil.rmtree(path, onerror=_force_remove)
        with suppress(OSError):
            os.mkdir(path)
    return report


@pytest.fixture(autouse=True)
def no_real_graphify(monkeypatch):
    """enable_project would run the graphify installed on the developer's machine; point it nowhere."""
    monkeypatch.setattr("aifw.claude.GRAPHIFY", "graphify-absent-in-tests")


@pytest.fixture(autouse=True)
def no_commit_signing(monkeypatch):
    """A global commit.gpgsign=true would ask for the GPG passphrase on every test commit."""
    for key, value in {
        "GIT_CONFIG_COUNT": "2",
        "GIT_CONFIG_KEY_0": "commit.gpgsign",
        "GIT_CONFIG_VALUE_0": "false",
        "GIT_CONFIG_KEY_1": "tag.gpgsign",
        "GIT_CONFIG_VALUE_1": "false",
    }.items():
        monkeypatch.setenv(key, value)


@pytest.fixture(autouse=True)
def no_session_id(monkeypatch):
    """aifw validate would record itself in the log of the session that runs the suite."""
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)


@pytest.fixture(scope="session")
def repo_template(tmp_path_factory):
    """Built once: the git commands cost more than the tests; each test gets its own copy."""
    from test_agent_autonomy import git  # here: test modules load after conftest
    from test_workflows import init

    tmp_path = tmp_path_factory.mktemp("repo")
    init(tmp_path)
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-qm", "base")
    git(tmp_path, "checkout", "-q", "-b", "feat/x")
    git(tmp_path, "update-ref", "refs/tags/v1.0", "HEAD")
    # The remote's HEAD says which branch is the default, as a clone records it.
    git(tmp_path, "remote", "add", "origin", "https://example.invalid/r.git")
    git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(tmp_path, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    return tmp_path


if sys.platform == "win32":
    import ctypes
    import msvcrt

    import _winapi

    # pytest swaps fd 0 for its capture, but the Windows stdin handle can keep pointing at the closed
    # original (or be missing in agent shells); subprocesses started without stdin= then fail with
    # WinError 6 while duplicating it. Point the handle at whatever fd 0 is now.
    try:
        _stdin = msvcrt.get_osfhandle(0)
    except OSError:
        _stdin = msvcrt.get_osfhandle(os.open(os.devnull, os.O_RDONLY))
    ctypes.windll.kernel32.SetStdHandle(_winapi.STD_INPUT_HANDLE, _stdin)
