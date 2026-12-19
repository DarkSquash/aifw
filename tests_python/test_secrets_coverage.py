import pytest

from aifw import secrets
from aifw.common import AifwError

KEY = "AKIA" + "ABCDEFGHIJKLMNOP"


def test_large_files_and_change_evidence_are_scanned(tmp_path):
    (tmp_path / "big.txt").write_text("x" * 1_000_001 + "\nkey = " + KEY + "\n", encoding="utf-8")
    evidence = tmp_path / ".aifw/changes/active/login/evidence"
    evidence.mkdir(parents=True)
    (evidence / "tests.txt").write_text("key = " + KEY + "\n", encoding="utf-8")
    (tmp_path / "blob.bin").write_bytes(b"\0" + KEY.encode())
    result = secrets.scan(tmp_path)
    assert result["status"] == "blocked"
    assert {(f["path"], f["line"]) for f in result["findings"]} == {
        ("big.txt", 2),
        (".aifw/changes/active/login/evidence/tests.txt", 1),
    }


def test_history_outside_a_repository_is_not_a_pass(tmp_path):
    (tmp_path / "a.txt").write_text("nothing\n")
    with pytest.raises(AifwError) as error:
        secrets.scan(tmp_path, history=True)
    assert error.value.code == "NOT_READY"
