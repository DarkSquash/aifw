"""Context links: existence inside the project only, named targets, and line-ending neutral hashes."""

import os
import subprocess

import pytest

from aifw import context, gates, workspace
from aifw.common import API, AifwError, write_yaml
from aifw.context import build_index, check_context


def put(root, name, text, newline="\n"):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\n", newline).encode("utf-8"))
    return path


def test_legitimate_links_pass_and_broken_one_is_named(tmp_path):  # SCN-CONTEXT-LINKS
    for name in [".env.example", "docs/guide.md", "dist/app.js"]:
        put(tmp_path, name, "ok")
    put(
        tmp_path,
        "README.md",
        "[env](.env.example) [g](/docs/guide.md) [bundle](dist/app.js) [gone](missing.md)\n"
        "use `[text](url.md)` syntax\n",
    )
    value = build_index(tmp_path)
    assert value["findings"] == [
        dict(code="BROKEN_REFERENCE", path="README.md", severity="error", target="missing.md")
    ]


def test_link_outside_the_project_is_still_a_finding(tmp_path):
    put(tmp_path, "docs/a.md", "[out](../../outside.md)\n")
    findings = build_index(tmp_path)["findings"]
    assert [f["code"] for f in findings] == ["RESTRICTED_REFERENCE"]
    assert findings[0]["target"] == "../../outside.md"


@pytest.mark.parametrize("link", [r"\\servidor.exemplo\share\x.md", "%5C%5Cservidor.exemplo%5Cshare%5Cx.md"])
def test_unc_link_is_rejected_before_touching_the_path(tmp_path, monkeypatch, link):  # SCN-CONTEXT-LINKS
    put(tmp_path, "docs/a.md", f"[x]({link})\n")
    seen = watch_filesystem(monkeypatch)
    findings = build_index(tmp_path)["findings"]
    assert findings == [dict(code="RESTRICTED_REFERENCE", path="docs/a.md", severity="error", target=link)]
    assert not [p for p in seen if "servidor" in p]


def watch_filesystem(monkeypatch):
    seen = []
    for name in ("realpath", "exists", "isfile", "isdir"):
        real = getattr(os.path, name)
        monkeypatch.setattr(
            os.path, name, lambda p, *a, _r=real, **k: seen.append(os.fspath(p)) or _r(p, *a, **k)
        )
    real_stat = os.stat
    monkeypatch.setattr(os, "stat", lambda p, *a, **k: seen.append(os.fspath(p)) or real_stat(p, *a, **k))
    return seen


@pytest.mark.parametrize("link", [r"\\servidor.exemplo\share\x.md", "%5C%5Cservidor.exemplo%5Cshare%5Cx.md"])
def test_unc_link_is_refused_before_any_candidate(tmp_path, monkeypatch, link):
    def never(*_):
        raise AssertionError("a candidate was built for an external name")

    monkeypatch.setattr(context, "inside", never)
    monkeypatch.setattr(context, "safe_path", never)
    with pytest.raises(AifwError):
        context.resolve_reference(tmp_path, "docs/a.md", link, link=True)


@pytest.mark.parametrize(
    "text", ["---\nsources: [/pasta/x.md]\n---\n# A\n", "[x](/\\pasta\\x.md)\n"], ids=["source", "link"]
)
def test_leading_slash_name_is_refused_without_touching_the_path(tmp_path, monkeypatch, text):
    put(tmp_path, "docs/a.md", text)
    seen = watch_filesystem(monkeypatch)
    findings = build_index(tmp_path)["findings"]
    assert [(f["code"], "pasta" in f["target"]) for f in findings] == [("RESTRICTED_REFERENCE", True)]
    assert not [p for p in seen if "pasta" in p]


@pytest.mark.parametrize("name", ["//host/share/x.md", r"\\host\share\x.md", "/x.md", "C:/x.md", "C:x.md"])
def test_require_relative_refuses_external_names(name):
    with pytest.raises(AifwError):
        context.require_relative(name)


@pytest.mark.parametrize("name", ["docs/x.md", "x.md", "./x.md", "../x.md"])
def test_require_relative_accepts_relative_names(name):
    assert context.require_relative(name) == name


def test_restricted_source_names_its_target(tmp_path):
    put(tmp_path, ".env", "x")
    put(tmp_path, "docs/a.md", "---\nsources: [../.env]\n---\n# A\n")
    assert build_index(tmp_path)["findings"] == [
        dict(code="RESTRICTED_REFERENCE", path="docs/a.md", severity="error", target="../.env")
    ]


def test_horizontal_rule_at_the_top_is_body(tmp_path):
    put(tmp_path, "docs/a.md", "---\n\n# Title\n")
    assert build_index(tmp_path)["findings"] == []


def test_crlf_and_lf_share_a_hash(tmp_path):  # SCN-CONTEXT-LINE-ENDINGS
    put(tmp_path, "docs/a.md", "# A\nline\n", newline="\r\n")
    build_index(tmp_path, write=True)
    put(tmp_path, "docs/a.md", "# A\nline\n")
    value = check_context(tmp_path)
    assert value["status"] == "pass" and value["findings"] == []


def test_gate_summary_names_codes_and_paths(tmp_path):  # SCN-CONTEXT-LINKS
    workspace.initialize_project(tmp_path, dict(id="sample", name="Sample"))
    write_yaml(
        tmp_path / ".aifw/gates.yaml",
        dict(
            apiVersion=API,
            kind="QualityGateSet",
            philosophy="progressive-by-risk",
            gates=[dict(id="context-integrity", enforcement="hard", levels=["L1"])],
        ),
    )
    put(tmp_path, "docs/test.md", "[Missing](missing.md)")
    blocker = gates.validate_workspace(tmp_path, "L1")["blockers"][0]
    assert blocker["gateId"] == "context-integrity"
    assert "BROKEN_REFERENCE" in blocker["summary"]
    assert "docs/test.md" in blocker["summary"] and "missing.md" in blocker["summary"]


def test_index_follows_git(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    put(tmp_path, ".gitignore", "docs/drafts/\n")
    put(tmp_path, "docs/drafts/wip.md", "[gone](missing.md)\n")
    put(tmp_path, "docs/a.md", "# A\n")
    assert [d["path"] for d in build_index(tmp_path)["documents"]] == ["docs/a.md"]
