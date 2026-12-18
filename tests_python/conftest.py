import sys

import pytest


@pytest.fixture(autouse=True)
def no_real_graphify(monkeypatch):
    """enable_project would run the graphify installed on the developer's machine; point it nowhere."""
    monkeypatch.setattr("aifw.claude.GRAPHIFY", "graphify-absent-in-tests")


@pytest.fixture(autouse=True)
def no_real_headroom(monkeypatch):
    """enable now probes the headroom proxy by default; never hit the developer's real proxy."""
    monkeypatch.setattr("aifw.claude.headroom_up", lambda url: False)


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


if sys.platform == "win32":
    import ctypes
    import msvcrt
    import os

    import _winapi

    # pytest swaps fd 0 for its capture, but the Windows stdin handle can keep pointing at the closed
    # original (or be missing in agent shells); subprocesses started without stdin= then fail with
    # WinError 6 while duplicating it. Point the handle at whatever fd 0 is now.
    try:
        _stdin = msvcrt.get_osfhandle(0)
    except OSError:
        _stdin = msvcrt.get_osfhandle(os.open(os.devnull, os.O_RDONLY))
    ctypes.windll.kernel32.SetStdHandle(_winapi.STD_INPUT_HANDLE, _stdin)
