from aifw import gates, specs
from aifw.common import API, write_yaml
from test_workflows import AT, init

ID = "check"


def change(root, level="L2", title="Check"):
    specs.create_change(root, dict(id=ID, title=title, summary="S", level=level, createdAt=AT))
    return specs.change_dir(root, ID)


def requirement(req, scenario):
    return dict(
        id=req,
        strength="MUST",
        statement="Do it",
        scenarios=[dict(id=scenario, given=["g"], when=["w"], then=["t"])],
    )


def delta(base, capability, added=(), modified=(), removed=()):
    write_yaml(
        base / f"specs/{capability}.delta.yaml",
        dict(
            apiVersion=API,
            kind="CapabilityDelta",
            changeId=ID,
            capability=capability,
            title=capability.title(),
            purpose="Purpose",
            operations=dict(added=list(added), modified=list(modified), removed=list(removed)),
        ),
    )


def current(root, capability, req, scenario):
    write_yaml(
        root / f".aifw/specs/current/{capability}.yaml",
        dict(
            apiVersion=API,
            kind="CapabilitySpec",
            capability=capability,
            title=capability.title(),
            purpose="Purpose",
            requirements=[requirement(req, scenario)],
        ),
    )


def codes(root):
    result = specs.validate_change(root, ID)
    return result["pass"], {f["code"] for f in result["findings"]}


def test_empty_delta_blocks(tmp_path):
    delta(change(tmp_path), "search")
    assert codes(tmp_path) == (False, {"EMPTY_CAPABILITY_DELTA"})


def test_delta_cannot_add_ids_taken_by_accepted_specs(tmp_path):
    current(tmp_path, "billing", "REQ-ONE", "SCN-ONE")
    current(tmp_path, "search", "REQ-TWO", "SCN-TWO")
    base = change(tmp_path)
    delta(base, "search", added=[requirement("REQ-ONE", "SCN-TWO")])
    assert codes(tmp_path) == (False, {"DUPLICATE_REQUIREMENT_ID", "DUPLICATE_SCENARIO_ID"})
    delta(base, "search", modified=[requirement("REQ-TWO", "SCN-TWO")])
    assert codes(tmp_path) == (True, set())


def test_accepted_specs_are_not_revalidated_among_themselves(tmp_path):
    current(tmp_path, "billing", "REQ-ONE", "SCN-ONE")
    current(tmp_path, "search", "REQ-ONE", "SCN-ONE")  # an old duplicate the delta does not touch
    delta(change(tmp_path), "search", added=[requirement("REQ-NEW", "SCN-NEW")])
    assert codes(tmp_path) == (True, set())


def test_section_is_found_below_the_title_and_counts_subheadings():
    title = "# Design — Melhorar rollback do deploy\n\n"
    rollback = "## Risks and rollback\n\nReverter o commit.\n"
    approach = "## Approach\n\n### Passo 1\n\nFazer.\n"
    assert specs.has_content(title + approach + rollback, "rollback")
    assert specs.has_content(title + approach + rollback, "approach")
    assert not specs.has_content(title + rollback.replace("Reverter o commit.\n", "") + approach, "rollback")
    assert not specs.has_content(title + "## Approach\n\n## Risks and rollback\n\nx\n", "approach")


def test_validate_report_has_one_human_approval_and_names_the_missing_review(tmp_path):
    init(tmp_path)
    report = gates.validate_workspace(tmp_path, "L3", run=lambda *a, **k: dict(ok=True, stdout="", stderr=""))
    approvals = [b for b in report["blockers"] if b["gateId"] == "human-approval"]
    assert len(approvals) == 1 and "set one" not in approvals[0]["summary"]
    assert report["status"] == "blocked"
    change(tmp_path)
    report = gates.validate_change_workspace(
        tmp_path, ID, run=lambda *a, **k: dict(ok=True, stdout="", stderr="")
    )
    results = report["blockers"] + report["warnings"]  # the scaffold makes the review gate audit
    review = [b for b in results if b["gateId"] == "independent-review"]
    assert len(review) == 1 and review[0]["status"] == "not-run"
    assert "independent-review.md" in review[0]["summary"] and "--change" not in review[0]["summary"]
