"""Brownfield adoption: stale detection, additive apply and git-aware discovery (audit stage 2)."""

import subprocess

import pytest

from aifw import brownfield, workspace
from aifw.common import AifwError, read_yaml, write_yaml
from aifw.discovery import discover_project

AT, LATER = "2026-09-06T03:00:00.000Z", "2026-09-07T03:00:00.000Z"
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]


def put(root, name, text="x"):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def existing(root):
    put(root, "pyproject.toml", '[project]\nname="x"\nversion="1"\n')
    put(root, "docs/adr/0001-first.md", "# First")
    workspace.initialize_project(root, dict(id="sample", name="Sample", projectType="existing"))


def approved(root):
    existing(root)
    brownfield.write_analysis(root, AT)
    brownfield.apply_mapping(root, AT)
    brownfield.approve_mapping(root, "human:test", AT)
    assert brownfield.assess_adoption(root)["status"] == "current"


def test_stale_lists_what_entered_and_left(tmp_path):  # SCN-AIFW-ADOPT-STALE
    existing(tmp_path)
    brownfield.write_analysis(tmp_path, AT)  # not approved yet: an approved one stays current (ADR-0095)
    put(tmp_path, "services/billing/package.json", "{}")
    (tmp_path / "docs/adr/0001-first.md").unlink()
    value = brownfield.assess_adoption(tmp_path)
    assert value["status"] == "stale"
    assert "moduleManifests:services/billing/package.json" in value["added"]
    assert "adrFiles:docs/adr/0001-first.md" in value["removed"]
    assert value["nextAction"] == "aifw adopt analyze --write"


def test_two_analyses_have_the_same_digest(tmp_path):  # SCN-AIFW-ADOPT-STALE
    existing(tmp_path)
    first = brownfield.analyze_brownfield(tmp_path, AT)
    assert first["digest"] == brownfield.analyze_brownfield(tmp_path, LATER)["digest"]
    assert first["candidates"]["entities"][0]["lastVerifiedAt"] == AT


def test_apply_keeps_review_and_only_adds(tmp_path):  # SCN-AIFW-ADOPT-APPLY-KEEP
    existing(tmp_path)
    brownfield.write_analysis(tmp_path, AT)
    brownfield.apply_mapping(tmp_path, AT)
    catalog = read_yaml(tmp_path / ".aifw/catalog.yaml")
    reviewed = next(e for e in catalog["entities"] if e["id"] == "component:sample-root")
    reviewed["description"] = "Billing API reviewed by a person."
    reviewed["relations"].append(dict(type="dependsOn", target="system:sample"))
    write_yaml(tmp_path / ".aifw/catalog.yaml", catalog)
    brownfield.approve_mapping(tmp_path, "human:test", AT)
    before = read_yaml(tmp_path / ".aifw/catalog.yaml")
    state = read_yaml(tmp_path / ".aifw/adoption/status.yaml")

    value = brownfield.apply_mapping(tmp_path, LATER)
    assert value["appliedEntityIds"] == []
    assert read_yaml(tmp_path / ".aifw/catalog.yaml")["entities"] == before["entities"]
    assert read_yaml(tmp_path / ".aifw/adoption/status.yaml") == state
    assert brownfield.assess_adoption(tmp_path)["status"] == "current"

    catalog = read_yaml(tmp_path / ".aifw/catalog.yaml")
    next(e for e in catalog["entities"] if e["id"] == "component:sample-root")["origin"] = "manual"
    write_yaml(tmp_path / ".aifw/catalog.yaml", catalog)
    put(tmp_path, "services/billing/package.json", "{}")
    (tmp_path / "docs/adr/0001-first.md").unlink()
    brownfield.write_analysis(tmp_path, LATER)
    value = brownfield.apply_mapping(tmp_path, LATER)
    assert value["appliedEntityIds"] == ["component:services-billing"]
    assert value["skippedEntityIds"] == ["component:sample-root"]
    assert value["missingSourceEntityIds"] == ["decision:docs-adr-0001-first-md"]
    entities = {e["id"]: e for e in read_yaml(tmp_path / ".aifw/catalog.yaml")["entities"]}
    assert entities["component:sample-root"]["description"] == "Billing API reviewed by a person."
    assert "decision:docs-adr-0001-first-md" in entities
    state = read_yaml(tmp_path / ".aifw/adoption/status.yaml")
    assert state["status"] == "review-required" and "approval" not in state


def test_discovery_follows_git(tmp_path):  # SCN-AIFW-DISCOVERY-GIT
    put(tmp_path, ".gitignore", "dist/\n")
    put(tmp_path, "README.md", "# App")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(GIT + ["add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(GIT + ["commit", "-qm", "init"], cwd=tmp_path, check=True)
    worktree = ["git", "worktree", "add", "-q", ".claude/worktrees/wt1"]
    subprocess.run(worktree, cwd=tmp_path, check=True)
    put(tmp_path, ".claude/worktrees/wt1/package.json", "{}")
    put(tmp_path, ".claude/worktrees/wt1/docs/adr/0009-wt.md", "# Wt")
    put(tmp_path, "dist/package.json", "{}")
    put(tmp_path, "package.json", "{}")
    put(tmp_path, "pyproject.toml", '[project]\nname="x"\nversion="1"\n')
    discovery = discover_project(tmp_path)
    assert discovery["moduleManifests"] == ["package.json", "pyproject.toml"]
    assert discovery["adrFiles"] == []
    workspace.initialize_project(tmp_path, dict(id="sample", name="Sample", projectType="existing"))
    components = [
        e
        for e in brownfield.analyze_brownfield(tmp_path, AT)["candidates"]["entities"]
        if e["kind"] == "Component"
    ]
    assert [c["id"] for c in components] == ["component:sample-root"]
    assert "package.json" in components[0]["description"]
    assert "pyproject.toml" in components[0]["description"]


def test_colliding_ids_name_both_paths(tmp_path):  # SCN-AIFW-DISCOVERY-COLLISION
    put(tmp_path, "packages/foo-bar/package.json", "{}")
    put(tmp_path, "packages/foo_bar/package.json", "{}")
    workspace.initialize_project(tmp_path, dict(id="sample", name="Sample", projectType="existing"))
    with pytest.raises(AifwError) as error:
        brownfield.analyze_brownfield(tmp_path, AT)
    text = str(error.value) + str(error.value.details)
    assert "packages/foo-bar/package.json" in text and "packages/foo_bar/package.json" in text


@pytest.mark.parametrize(
    "name, content",
    [
        ("pubspec.yaml", "name: app\ndependencies:\n"),
        ("package.json", '{"name": "app",}'),
        ("package.json", '{"scripts": null}'),
    ],
)
def test_bad_manifest_is_an_unknown(tmp_path, name, content):  # SCN-AIFW-DISCOVERY-COLLISION
    put(tmp_path, name, content)
    workspace.initialize_project(tmp_path, dict(id="sample", name="Sample", projectType="existing"))
    report = brownfield.analyze_brownfield(tmp_path, AT)
    assert any(name in u for u in report["unknowns"])


def test_utf16_manifest_is_an_unknown(tmp_path):
    (tmp_path / "package.json").write_text('{"name": "app"}', encoding="utf-16")
    workspace.initialize_project(tmp_path, dict(id="sample", name="Sample", projectType="existing"))
    assert any("package.json" in u for u in brownfield.analyze_brownfield(tmp_path, AT)["unknowns"])
