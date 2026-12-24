"""The Charter lists the documents the project needs, and validate warns about the missing ones."""

import pytest

from aifw import gates, intake, specs
from aifw.cli import main
from aifw.common import AifwError, digest, read_yaml, write_yaml
from test_spec_validation import change, delta, requirement
from test_workflows import AT, init

OPENAPI = dict(id="openapi", path="contracts/openapi.yaml")
ANSWERS = dict(
    problem="P",
    audiences=["a"],
    outcomes=["o"],
    scope={"in": ["x"], "out": ["y"]},
    dataClassification="internal",
    autonomy=dict(
        localGit=True,
        remoteGit="approval-required",
        previewDeploy=True,
        productionDeploy="approval-required",
    ),
)


def answered(root, **extra):
    charter = read_yaml(root / ".aifw/charter.yaml")
    charter.update(ANSWERS, **extra)
    write_yaml(root / ".aifw/charter.yaml", charter)
    return charter


def touch(root, *paths):
    for path in paths:
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text("x\n", encoding="utf-8")


def test_intake_asks_for_documents_with_the_files_found(tmp_path):  # SCN-AIFW-INTAKE-DOCUMENTS-ASK
    init(tmp_path, existing=True)
    answered(tmp_path)
    # besides the two documents: an auth token module and the scaffold READMEs, which are none
    touch(tmp_path, "docs/openapi.yaml", ".storybook/main.ts", "src/auth/tokens.ts")
    status = intake.assess_intake(tmp_path)
    (question,) = status["questions"]
    assert not status["ready"] and question["field"] == "documents"
    assert question["found"] == {"openapi": ["docs/openapi.yaml"], "storybook": [".storybook/main.ts"]}
    intake.set_charter_field(tmp_path, "documents", [])
    assert intake.assess_intake(tmp_path)["ready"]
    raw = r"[{id: openapi, path: 'contracts\openapi.yaml'}]"
    intake.set_charter_field(tmp_path, "documents", intake.parse_charter_value("documents", raw))
    # stored with `/`, so a Charter written on Windows still works on Linux
    assert intake.load_charter(tmp_path)["documents"] == [OPENAPI]


@pytest.mark.parametrize(
    "raw",
    [
        "[{id: wiki, path: docs/wiki.md}]",
        "[{id: openapi, path: a.yaml}, {id: openapi, path: b.yaml}]",
        "[{id: openapi}]",
        "[{id: openapi, path: ../outside.yaml}]",
        "[{id: openapi, path: '..\\outside.yaml'}]",
        "[{id: openapi, path: '   '}]",
        "[{id: openapi, path: /etc/openapi.yaml}]",
        "[{id: openapi, path: 'C:/openapi.yaml'}]",
        "[{id: openapi, path: '\\\\host\\openapi.yaml'}]",
        "[{id: openapi, path: INSIDE}]",
        "openapi",
        "{id: openapi, path: a.yaml}",
    ],
)
def test_invalid_documents_are_refused_without_writing(tmp_path, raw):  # SCN-AIFW-INTAKE-DOCUMENTS-INVALID
    init(tmp_path)
    raw = raw.replace("INSIDE", (tmp_path / "a.yaml").as_posix())  # absolute, though inside
    before = (tmp_path / ".aifw/charter.yaml").read_bytes()
    with pytest.raises(AifwError):
        intake.set_charter_field(tmp_path, "documents", intake.parse_charter_value("documents", raw))
    assert (tmp_path / ".aifw/charter.yaml").read_bytes() == before


def test_a_charter_approved_before_documents_stays_approved(tmp_path):  # SCN-AIFW-INTAKE-DOCUMENTS-LEGACY
    init(tmp_path)
    charter = dict(answered(tmp_path), state="approved")
    charter["approval"] = dict(approvedBy="human:me", approvedAt=AT, contentDigest=digest(charter))
    write_yaml(tmp_path / ".aifw/charter.yaml", charter)
    status = intake.assess_intake(tmp_path)
    assert status["charterApproved"]
    assert [q["field"] for q in status["questions"]] == ["documents"]


def documents_gate(root, bucket):
    report = gates.validate_workspace(root, "L1", run=lambda *_: dict(ok=True, stdout="", stderr=""))
    return [r for r in report[bucket] if r["gateId"] == "project-documents"]


@pytest.mark.parametrize("profile", [None, "python"])
def test_missing_documents_warn_without_blocking(tmp_path, profile):  # SCN-AIFW-DOCUMENTS-GATE
    init(tmp_path, profile)
    answered(tmp_path, documents=[OPENAPI])
    (warning,) = documents_gate(tmp_path, "warnings")
    assert "openapi" in warning["summary"] and OPENAPI["path"] in warning["summary"]
    assert not documents_gate(tmp_path, "blockers")
    touch(tmp_path, OPENAPI["path"])
    assert documents_gate(tmp_path, "passed")


def test_the_documents_gate_reports_an_unanswered_or_unreadable_charter(tmp_path):
    init(tmp_path)
    assert "not answered" in documents_gate(tmp_path, "warnings")[0]["summary"]
    (tmp_path / ".aifw/charter.yaml").unlink()
    assert documents_gate(tmp_path, "warnings")


def test_a_project_without_the_gate_does_not_change(tmp_path):  # SCN-AIFW-DOCUMENTS-GATE
    init(tmp_path)
    configured = read_yaml(tmp_path / ".aifw/gates.yaml")
    configured["gates"] = [g for g in configured["gates"] if g["id"] != "project-documents"]
    write_yaml(tmp_path / ".aifw/gates.yaml", configured)
    assert not any(documents_gate(tmp_path, bucket) for bucket in ("blockers", "warnings", "passed"))


def test_ready_shows_each_blocker(tmp_path, monkeypatch, capsys):  # SCN-AIFW-READY-MESSAGES
    init(tmp_path)
    delta(change(tmp_path), "search", added=[requirement("REQ-NEW", "SCN-NEW")])
    monkeypatch.chdir(tmp_path)
    assert main(["spec", "status", "check", "--set", "ready"]) == 2
    error = capsys.readouterr().err
    assert "- SCENARIO_WITHOUT_VERIFICATION: Scenario has no passed test verification. [SCN-NEW]" in error


def test_archive_shows_each_blocker(tmp_path, monkeypatch, capsys):  # SCN-AIFW-READY-MESSAGES
    init(tmp_path)
    base = change(tmp_path)
    delta(base, "search", added=[requirement("REQ-NEW", "SCN-NEW")])
    write_yaml(base / "change.yaml", dict(read_yaml(base / "change.yaml"), status="ready"))
    monkeypatch.chdir(tmp_path)
    assert main(["spec", "archive", "check"]) == 2
    error = capsys.readouterr().err
    line = "- SCENARIO_WITHOUT_VERIFICATION: Scenario has no passed test verification. [SCN-NEW]"
    assert error.count(line) == 1


def test_only_the_used_templates_remain():
    assert specs.list_templates() == [
        "adr.md",
        "asyncapi.yaml",
        "c4.md",
        "capability-delta.yaml",
        "change-tasks.yaml",
        "design-tokens.json",
        "observability.md",
        "openapi.yaml",
        "project-blueprint.md",
        "runbook.md",
        "storybook.md",
        "threat-model.md",
        "traceability.yaml",
    ]
