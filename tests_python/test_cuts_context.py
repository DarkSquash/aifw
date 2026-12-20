"""The context check only verifies references: no snapshot, no drift, odd front matter ignored (A4)."""

import json
from pathlib import Path

import pytest

from aifw.cli import create_parser, execute
from aifw.common import AifwError


def put(root, name, text):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def run(root, *args):
    return execute(create_parser().parse_args(args), root)


def test_index_write_is_an_unknown_option():  # SCN-CONTEXT-INTEGRITY
    with pytest.raises(AifwError, match="--write"):
        create_parser().parse_args(["context", "index", "--write"])


def test_editing_a_document_after_a_check_raises_no_finding(tmp_path):  # SCN-CONTEXT-INTEGRITY
    put(tmp_path, "src/auth.ts", "v1")
    put(tmp_path, "docs/a.md", "---\nsources: [../src/auth.ts]\n---\n# A\n")
    assert run(tmp_path, "context", "check") == run(tmp_path, "context", "index")
    put(tmp_path, "docs/a.md", "---\nsources: [../src/auth.ts]\n---\n# A\nnova linha\n")
    put(tmp_path, "src/auth.ts", "v2")
    value, code = run(tmp_path, "context", "check")
    assert (code, value["findings"]) == (0, [])
    assert not (tmp_path / ".aifw").exists()


def test_odd_front_matter_keys_raise_no_finding(tmp_path):  # SCN-CONTEXT-INTEGRITY
    put(tmp_path, "docs/a.md", '---\nrequired: "sim"\nintents: 7\nscope: [x, y]\n---\n# A\n')
    value, code = run(tmp_path, "context", "check")
    assert (code, value["findings"]) == (0, [])
    assert value["documents"] == [dict(path="docs/a.md", dependencies=[], sources=[])]


def test_an_old_snapshot_does_not_change_the_result(tmp_path):  # SCN-CONTEXT-INTEGRITY
    put(tmp_path, "docs/a.md", "# A\n[gone](missing.md)\n")
    before = run(tmp_path, "context", "check")
    put(tmp_path, ".aifw/context-index.json", json.dumps(dict(documents=[dict(path="docs/old.md")])))
    assert run(tmp_path, "context", "check") == before
    assert (tmp_path / ".aifw/context-index.json").is_file()


def test_broken_and_restricted_references_stay_findings(tmp_path):  # SCN-CONTEXT-INTEGRITY
    put(tmp_path, "docs/a.md", "---\ndepends-on: [gone.md]\nsources: [../../outside.md]\n---\n# A\n")
    value, code = run(tmp_path, "context", "check")
    assert code == 2 and value["status"] == "blocked"
    assert value["findings"] == [
        dict(code="BROKEN_REFERENCE", path="docs/a.md", severity="error", target="docs/gone.md"),
        dict(code="RESTRICTED_REFERENCE", path="docs/a.md", severity="error", target="../../outside.md"),
    ]


def test_a_secret_file_in_sources_is_not_read(tmp_path, monkeypatch):  # SCN-CONTEXT-INTEGRITY
    secret = "private-fixture-value-do-not-output"
    put(tmp_path, ".env", secret)
    put(tmp_path, "docs/a.md", "---\nsources: [../.env]\n---\n# A\n")
    seen = []
    for name in ("read_bytes", "read_text", "open"):
        real = getattr(Path, name)
        monkeypatch.setattr(Path, name, lambda p, *a, _r=real, **k: seen.append(p.name) or _r(p, *a, **k))
    value, _ = run(tmp_path, "context", "check")
    assert ".env" not in seen and secret not in json.dumps(value)
    assert [f["code"] for f in value["findings"]] == ["RESTRICTED_REFERENCE"]
