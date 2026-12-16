"""Context contracts using synthetic projects only; never contact external services."""

import json

from aifw.cli import create_parser, execute
from aifw.discovery import discover_project
from aifw.gates import evaluate_quality_gates
import pytest


def put(root, name, text):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def run(root, *args):
    return execute(create_parser().parse_args(args), root)


def test_conventional_adrs_and_templates(tmp_path):
    for name in [
        "docs/decisions/001-auth.md",
        "docs/decisions/README.md",
        "docs/decisions/_template.md",
        "docs/adr/002-api.md",
        "docs/adr-003-cache.md",
    ]:
        put(tmp_path, name, "# Decision")
    assert discover_project(tmp_path)["adrFiles"] == [
        "docs/adr-003-cache.md",
        "docs/adr/002-api.md",
        "docs/decisions/001-auth.md",
    ]


def test_context_freshness_and_broken_references(tmp_path):
    put(
        tmp_path,
        "docs/login.md",
        "---\nsources: [src/auth.ts]\n---\n[Guide](guide.md)\n`src/missing.ts`\n[Website](https://example.com)\n```ts\nconst demo = 'fake/missing.ts'\n```\n",
    )
    put(tmp_path, "src/auth.ts", "v1")
    value, code = run(tmp_path, "context", "check")
    assert code == 2
    assert {f["code"] for f in value["findings"]} == {"BROKEN_REFERENCE"}
    assert len(value["findings"]) == 2
    put(tmp_path, "docs/guide.md", "# Guide")
    put(tmp_path, "src/missing.ts", "ok")
    run(tmp_path, "context", "index", "--write")
    assert run(tmp_path, "context", "check")[1] == 0
    put(tmp_path, "src/auth.ts", "v2")
    value, code = run(tmp_path, "context", "check")
    assert code == 2
    assert "SOURCE_CHANGED" in {f["code"] for f in value["findings"]}
    assert value["semanticValidation"] == "not-performed"


def test_private_files_traversal_and_malformed_metadata_do_not_leak(tmp_path):
    secret = "private-fixture-value-do-not-output"
    put(tmp_path, ".env", secret)
    put(tmp_path, "docs/private.md", "---\nsources: [../.env, ../../outside.txt]\n---\n[secret](../.env)\n")
    put(tmp_path, "docs/bad.md", f"---\nscope: [unterminated {secret}\n---\n")
    value, code = run(tmp_path, "context", "index")
    assert code == 2
    assert secret not in json.dumps(value)
    assert {f["code"] for f in value["findings"]} >= {"RESTRICTED_REFERENCE", "INVALID_METADATA"}


def test_missing_hard_gate_never_passes():
    value = evaluate_quality_gates(
        dict(change={"level": "L1", "humanApproval": "none"}, requiredGateIds=["tests"], results=[])
    )
    assert value["status"] == "blocked"
    assert value["blockers"][0]["status"] == "not-run"


def test_directory_links_external_metadata_and_invalid_metadata(tmp_path):
    put(tmp_path, "docs/login.md", "[Directory](../src/)\n")
    put(tmp_path, "src/auth.ts", "ok")
    assert run(tmp_path, "context", "check")[1] == 0
    put(tmp_path, "docs/login.md", "---\nsources: [https://example.com/private]\n---\n")
    assert run(tmp_path, "context", "check")[1] == 2
    put(tmp_path, "docs/login.md", "---\nrequired: yes-not-a-boolean\n---\n")
    value, code = run(tmp_path, "context", "check")
    assert code == 2 and value["status"] == "blocked"


@pytest.mark.parametrize("status", ["skipped", "warning", "unknown"])
def test_unproven_hard_gate_blocks(status):
    value = evaluate_quality_gates(
        dict(
            change={"level": "L1", "humanApproval": "none"},
            requiredGateIds=["tests"],
            results=[
                dict(gateId="tests", enforcement="hard", status=status, summary="Not verified", evidence=[])
            ],
        )
    )
    assert value["status"] == "blocked"


def test_symlinked_source_is_rejected_without_reading(tmp_path):
    outside = put(tmp_path, "private.txt", "PRIVATE")
    link = tmp_path / "docs/link.md"
    link.parent.mkdir()
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("Host does not allow symlink creation")
    put(tmp_path, "docs/auth.md", "---\nsources: [link.md]\n---\n# Auth")
    value, code = run(tmp_path, "context", "index")
    assert code == 2 and "PRIVATE" not in json.dumps(value)


def test_builtin_context_gate_reports_real_broken_links(tmp_path):
    from aifw import workspace, gates
    from aifw.common import write_yaml, API

    workspace.initialize_project(
        tmp_path,
        dict(
            id="sample",
            name="Sample",
            projectType="new",
            locale="pt-BR",
            primaryEnvironment="windows",
            validationTargets=["windows"],
            profiles=[],
        ),
    )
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
    value = gates.validate_workspace(tmp_path, "L1")
    assert value["status"] == "blocked"
    assert value["blockers"][0]["gateId"] == "context-integrity"
