"""TEST-SMALL: audit items 9, 10, 12 and 13 (PRAC-61, ADR-0095)."""

import threading

import pytest

from aifw import assessment, brownfield, cli, gates, specs
from aifw.common import read_jsonl, read_yaml, write_yaml
from test_adoption import approved, put
from test_cuts_decisions import ID, l2_change, passing
from test_workflows import AT, init


@pytest.mark.parametrize(
    "reply",
    [
        "aprovo o plano",
        "Aprovado o plano.",
        "aprovada a mudança",
        "aprovo a mudança",
        "aprovo tudo",
        "pode prosseguir",
        "pode continuar",
        "sim 👍",
        "sim 👍🏽",
        "ok 👌",
        "✅️ pode seguir",
    ],
)
def test_natural_approvals(reply):  # SCN-AUTONOMY-APPROVAL-NATURAL
    assert specs.approving(reply)


@pytest.mark.parametrize(
    "reply",
    [
        "👍",
        "👌 ✅",
        "perfeito 👍",
        "aprovo o plano, mas espera",
        "aprovo o plano A e muda o B",
        "pode prosseguir com a revisão antes?",
        "não aprovo o plano",
        "o plano",
        "sim 👎",
    ],
)
def test_natural_replies_that_do_not_approve(reply):  # SCN-AUTONOMY-APPROVAL-NATURAL
    assert not specs.approving(reply)


def human_approval(report, key):
    return [r for r in report[key] if r["gateId"] == "human-approval"]


def test_l2_without_approval_warns_and_still_archives(tmp_path):  # SCN-AIFW-L2-APPROVAL-WARNING
    init(tmp_path)
    l2_change(tmp_path, "aprovado")
    report = gates.validate_change_workspace(tmp_path, ID, write=True, run=passing)
    (warning,) = human_approval(report, "warnings")
    assert warning["enforcement"] == "audit" and warning["status"] != "pass"
    assert report["blockers"] == [] and report["status"] == "warning"
    specs.update_status(tmp_path, ID, "ready")
    assert specs.archive_change(tmp_path, ID, AT)["archivePath"]


def test_l2_with_approval_has_no_warning(tmp_path):  # SCN-AIFW-L2-APPROVAL-WARNING
    init(tmp_path)
    l2_change(tmp_path, "aprovado")
    (tmp_path / "proof.md").write_text("sim\n", encoding="utf-8")
    specs.approve_change(tmp_path, ID, dict(approvedBy="human:test", approvedAt=AT, record="proof.md"))
    report = gates.validate_change_workspace(tmp_path, ID, run=passing)
    assert human_approval(report, "warnings") == [] == human_approval(report, "blockers")


def test_approved_adoption_stays_current(tmp_path):  # SCN-AIFW-ADOPT-APPROVED-DRIFT
    approved(tmp_path)
    put(tmp_path, "docs/adr/0002-second.md", "# Second")
    (tmp_path / "docs/adr/0001-first.md").unlink()
    value = brownfield.assess_adoption(tmp_path)
    assert value["status"] == "current" and not value["blockingHumanApproval"]
    assert "adrFiles:docs/adr/0002-second.md" in value["added"]
    assert "adrFiles:docs/adr/0001-first.md" in value["removed"]

    catalog = read_yaml(tmp_path / ".aifw/catalog.yaml")
    catalog["entities"][0]["owner"] = "human:another"
    write_yaml(tmp_path / ".aifw/catalog.yaml", catalog)
    assert brownfield.assess_adoption(tmp_path)["status"] == "invalid"


def attempt(evidence):
    return cli.main(
        ["impasse", "attempt", "--id", "x", "--hypothesis", "h", "--intervention", "i"]
        + ["--evidence", evidence, "--outcome", "failure"]
    )


def test_impasse_evidence_must_be_project_files(tmp_path, monkeypatch, capsys):  # SCN-AIFW-RECORDS-CHECKED
    init(tmp_path)
    monkeypatch.chdir(tmp_path)
    put(tmp_path, "run1.txt")
    assert cli.main(["impasse", "open", "--id", "x", "--impact", "L2"]) == 0
    case = tmp_path / ".aifw/impasses/x.yaml"
    before = case.read_bytes()
    for evidence in ("missing.txt", "run1.txt,missing.txt", "..", "docs"):
        assert attempt(evidence) != 0
        assert case.read_bytes() == before
    attempt("run1.txt")
    assert read_yaml(case)["attempts"][0]["evidence"] == ["run1.txt"]

    value = read_yaml(case)
    value["state"] = "HALF_OPEN"
    write_yaml(case, value)
    before = case.read_bytes()
    revalidate = ["impasse", "revalidate", "--id", "x", "--result", "passed", "--artifacts", "a.yaml"]
    capsys.readouterr()
    assert cli.main([*revalidate, "--evidence", "missing.txt"]) != 0
    assert "missing.txt" in capsys.readouterr().err and case.read_bytes() == before
    assert cli.main([*revalidate, "--evidence", "run1.txt"]) == 0


def test_runs_show_of_a_missing_session_fails(tmp_path, monkeypatch, capsys):  # SCN-AIFW-RECORDS-CHECKED
    init(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert cli.main(["runs", "show", "--session", "latest"]) == 0
    assert cli.main(["runs", "show"]) == 0
    capsys.readouterr()
    assert cli.main(["runs", "show", "--session", "nope"]) != 0
    assert "Session not found: nope" in capsys.readouterr().err
    assert cli.main(["runs", "show", "--session", ""]) != 0
    assert "Session not found" in capsys.readouterr().err


def test_simultaneous_assessments_get_distinct_ids(tmp_path):  # SCN-ASSESSOR-LOG-ID
    for _ in range(10):
        barrier = threading.Barrier(12)

        def record():
            barrier.wait()
            assessment.store(tmp_path, dict(task="t"))

        threads = [threading.Thread(target=record) for _ in range(12)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
    ids = [e["id"] for e in read_jsonl(tmp_path / assessment.SHADOW_LOG)]
    assert sorted(ids) == list(range(1, 121))
