"""Git output read as UTF-8 and file lists split by NUL (REQ-AIFW-GIT-UTF8, SCN-AIFW-GIT-UTF8)."""

import subprocess

import pytest

from aifw import routing, secrets, specs
from test_hardening import GIT
from test_workflows import init

AT = "2026-12-19T00:00:00Z"
NAME = "docs/decisão.md"


def git(root, *args):
    subprocess.run([*GIT, *args], cwd=root, check=True, capture_output=True, stdin=subprocess.DEVNULL)


@pytest.fixture
def repo(tmp_path):
    """José Ávila's repository with docs/decisão.md changed after the first commit."""
    init(tmp_path)
    specs.create_change(tmp_path, dict(id="big", title="Big", summary="S", level="L3", createdAt=AT))
    (tmp_path / "docs").mkdir(exist_ok=True)
    (tmp_path / NAME).write_text("antes\n", encoding="utf-8")
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-qm", "init")
    subprocess.run(["git", "config", "user.name", "José Ávila"], cwd=tmp_path, check=True)
    (tmp_path / NAME).write_text("depois\nkey = " + "AKIA" + "ABCDEFGHIJKLMNOP" + "\n", encoding="utf-8")
    return tmp_path


def test_chat_approval_records_the_accented_name(repo):
    specs.request_approval(repo, "big", AT)
    assert specs.record_chat_approval(repo, "sim", AT) == dict(approved="big")
    # person() keeps its existing rule: whitespace becomes "-" (common.human requires human:\S+).
    assert specs.load_change(repo, "big")["approval"]["approvedBy"] == "human:José-Ávila"


def test_failed_identity_keeps_the_request(repo, monkeypatch):
    specs.request_approval(repo, "big", AT)
    monkeypatch.setattr(specs, "person", lambda root: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        specs.record_chat_approval(repo, "sim", AT)
    assert (specs.change_dir(repo, "big") / specs.APPROVAL_REQUEST).is_file()


def test_validation_digest_sees_the_accented_file(repo):
    assert NAME in specs.project_files(repo)
    before = specs.validation_inputs(repo, "big")["workspace"]
    (repo / NAME).write_text("outra\n", encoding="utf-8")
    assert specs.validation_inputs(repo, "big")["workspace"] != before


def test_secrets_scan_sees_the_accented_file(repo):
    assert NAME in {f["path"] for f in secrets.scan(repo)["findings"]}
    git(repo, "commit", "-qam", "segredo")
    assert NAME in {f["path"] for f in secrets.scan_history(repo)}


def test_diff_signals_see_the_accented_file(repo):
    assert NAME in routing.changed_files(repo)
    assert "docsOnly" in routing.derive_signals(repo)["signals"]
