"""Cuts and decisions of the general audit, stage 3 (A5 to A8)."""

import json
import subprocess

import pytest

from aifw import gates, impasse, routing, specs
from aifw.common import API, AifwError, read_yaml, write_yaml
from test_cli import REPO, cli, result
from test_cuts_assessor import calls, project, prompt  # noqa: F401 - fixtures used below
from test_cuts_assessor import TASK

AT = "2026-12-19T03:00:00.000Z"
ID = "risky"


# SCN-AIFW-REVIEW-HARD-DEFAULT


def l2_change(root, verdict):
    """An L2 change with every artifact in place and the review ending in `verdict`."""
    configured = read_yaml(root / ".aifw/gates.yaml")
    for gate in configured["gates"]:
        if gate["id"] == "tests":
            gate.setdefault("command", ["python", "-m", "pytest"])  # a fresh project has none yet
    write_yaml(root / ".aifw/gates.yaml", configured)
    specs.create_change(root, dict(id=ID, title="Risky", summary="S", level="L2", createdAt=AT))
    base = specs.change_dir(root, ID)
    scenario = dict(id="SCN-ONE", given=["input"], when=["search"], then=["records"])
    requirement = dict(id="REQ-ONE", strength="MUST", statement="Find records", scenarios=[scenario])
    write_yaml(
        base / "specs/search.delta.yaml",
        dict(
            apiVersion=API,
            kind="CapabilityDelta",
            changeId=ID,
            capability="search",
            title="Search",
            purpose="Find records",
            operations=dict(added=[requirement], modified=[], removed=[]),
        ),
    )
    (root / "tests").mkdir(exist_ok=True)
    (root / "tests/search.py").write_text("# evidence\n", encoding="utf-8")
    write_yaml(
        base / "traceability.yaml",
        dict(
            apiVersion=API,
            kind="ChangeTraceability",
            changeId=ID,
            artifacts=[dict(id="TEST-ONE", type="test", status="passed", path="tests/search.py")],
            links=[{"from": "SCN-ONE", "relation": "verifiedBy", "to": "TEST-ONE"}],
        ),
    )
    task = dict(id="TASK-ONE", title="Do", status="done", dependsOn=[], requirementIds=["REQ-ONE"], paths=[])
    write_yaml(base / "tasks.yaml", dict(apiVersion=API, kind="ChangeTasks", changeId=ID, tasks=[task]))
    (base / "design.md").write_text(
        "# Risky\n\n## Approach\n\nDo it.\n\n## Rollback\n\nRevert.\n", encoding="utf-8"
    )
    (base / "independent-review.md").write_text(f"# Revisão\n\nResultado: {verdict}\n", encoding="utf-8")


def passing(*_, **__):  # every gate command passes, so only the review can block
    return dict(ok=True, stdout="", stderr="")


@pytest.mark.parametrize("flags", [[], ["--python"]])
def test_new_project_blocks_a_failed_review(tmp_path, flags):
    result(tmp_path, "init", "--id", "fresh", "--name", "Fresh", *flags)
    l2_change(tmp_path, "reprovado")
    process = cli(tmp_path, "validate", "--change", ID, "--json")
    blockers = [b["gateId"] for b in json.loads(process.stdout)["blockers"]]
    assert "independent-review" in blockers, process.stdout
    report = gates.validate_change_workspace(tmp_path, ID, write=True, run=passing)
    assert [b["gateId"] for b in report["blockers"]] == ["independent-review"]
    specs.update_status(tmp_path, ID, "ready")
    with pytest.raises(AifwError, match="validation has blockers"):
        specs.archive_change(tmp_path, ID, AT)


@pytest.mark.parametrize("flags", [[], ["--python"]])
def test_new_project_archives_an_approved_review(tmp_path, flags):
    result(tmp_path, "init", "--id", "fresh", "--name", "Fresh", *flags)
    l2_change(tmp_path, "aprovado")
    assert gates.validate_change_workspace(tmp_path, ID, write=True, run=passing)["blockers"] == []
    specs.update_status(tmp_path, ID, "ready")
    assert specs.archive_change(tmp_path, ID, AT)["archivePath"].startswith(".aifw/changes/archive/")


# SCN-ASSESSOR-DIFF-BASE

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]


def commit(root, message):
    subprocess.run([*GIT, "add", "-A"], cwd=root, check=True)
    subprocess.run([*GIT, "commit", "-qm", message], cwd=root, check=True)


def touch_constitution(root):
    with (root / "CONSTITUTION.md").open("a", encoding="utf-8") as file:
        file.write("\nNova regra.\n")


@pytest.mark.parametrize("default", ["main", "master"])
def test_a_committed_constitution_change_keeps_the_floor_at_l3(project, calls, default):  # noqa: F811
    subprocess.run(["git", "init", "-q", "-b", default], cwd=project, check=True)
    commit(project, "init")
    subprocess.run(["git", "checkout", "-qb", "work"], cwd=project, check=True)
    touch_constitution(project)
    commit(project, "rule")
    merge_base = subprocess.run(
        ["git", "merge-base", "HEAD", default], cwd=project, capture_output=True, text=True, check=True
    ).stdout.strip()
    assert routing.default_base(project) == merge_base
    context = prompt(project, TASK)["hookSpecificOutput"]["additionalContext"]
    assert "L3, elevado pelo diff" in context


def test_on_the_default_branch_itself_the_base_is_head(project):  # noqa: F811
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=project, check=True)
    commit(project, "init")
    assert routing.default_base(project) is None


def test_without_a_default_branch_the_floor_comes_from_head(project, calls):  # noqa: F811
    subprocess.run(["git", "init", "-q", "-b", "trunk"], cwd=project, check=True)
    commit(project, "init")
    assert routing.default_base(project) is None
    touch_constitution(project)
    context = prompt(project, TASK)["hookSpecificOutput"]["additionalContext"]
    assert "L3, elevado pelo diff" in context
    commit(project, "rule")
    context = prompt(project, TASK)["hookSpecificOutput"]["additionalContext"]
    assert "elevado pelo diff" not in context  # against HEAD the committed change is gone


def test_a_repository_without_commits_has_no_base(project, calls):  # noqa: F811
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=project, check=True)
    assert routing.default_base(project) is None
    assert prompt(project, TASK)["hookSpecificOutput"]["additionalContext"]


def branch_with_a_rule(root):
    """Branch work over main with one commit creating CONSTITUTION.md."""
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
    commit(root, "init")
    subprocess.run(["git", "checkout", "-qb", "work"], cwd=root, check=True)
    touch_constitution(root)
    commit(root, "rule")


def test_a_tree_undoing_a_branch_commit_keeps_the_floor_at_l3(project, calls):  # noqa: F811
    branch_with_a_rule(project)
    (project / "CONSTITUTION.md").unlink()  # the tree undoes the branch commit, without a commit
    context = prompt(project, TASK)["hookSpecificOutput"]["additionalContext"]
    assert "L3, elevado pelo diff" in context


def dirty_branch(root):
    branch_with_a_rule(root)
    (root / "notes.md").write_text("x\n", encoding="utf-8")
    touch_constitution(root)


def dirty_default(root):
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
    commit(root, "init")
    touch_constitution(root)


def dirty_trunk(root):
    subprocess.run(["git", "init", "-q", "-b", "trunk"], cwd=root, check=True)
    commit(root, "init")
    touch_constitution(root)


def no_commits(root):
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)


@pytest.mark.parametrize("setup", [branch_with_a_rule, dirty_branch, dirty_default, dirty_trunk, no_commits])
def test_the_prompt_floor_never_drops_below_the_floor_against_head(project, setup):  # noqa: F811
    from aifw.assessment import LEVELS, diff_floor

    setup(project)
    union = routing.changed_files(project, [None, routing.default_base(project)])
    assert set(union) >= set(routing.changed_files(project))
    against_head = diff_floor(project)[0]
    union_floor = diff_floor(project, [None, routing.default_base(project)])[0]
    assert LEVELS.index(union_floor) >= LEVELS.index(against_head)


def code_change(root, branch=True, tree="edit"):
    """main, then (on work when branch) a commit with app.py; the tree edits it, adds new.py or stays clean."""
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
    commit(root, "init")
    if branch:
        subprocess.run(["git", "checkout", "-qb", "work"], cwd=root, check=True)
    (root / "app.py").write_text("print(1)\n", encoding="utf-8")
    commit(root, "code")
    if tree == "edit":
        (root / "app.py").write_text("print(2)\n", encoding="utf-8")
    elif tree == "new":
        (root / "new.py").write_text("print(3)\n", encoding="utf-8")


@pytest.mark.parametrize(
    "branch, tree", [(True, "edit"), (False, "edit"), (True, "clean"), (True, "new"), (False, "new")]
)
def test_the_prompt_hook_reads_a_diff_with_code(project, calls, branch, tree):  # noqa: F811
    code_change(project, branch, tree)
    context = prompt(project, TASK)["hookSpecificOutput"]["additionalContext"]
    assert "avaliador de tarefas (modo ativo)" in context
    assert "indisponível" not in context


def test_sensitive_code_only_in_the_branch_commit_still_calls_security(project):  # noqa: F811
    from aifw.assessment import diff_triggers

    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=project, check=True)
    commit(project, "init")
    subprocess.run(["git", "checkout", "-qb", "work"], cwd=project, check=True)
    (project / "auth").mkdir()
    (project / "auth" / "login.py").write_text("def login(): pass\n", encoding="utf-8")
    commit(project, "login")
    triggers = diff_triggers(project, [None, routing.default_base(project)])
    assert "auth/login.py" in triggers["security"]


def test_added_text_skips_an_invalid_base(project):  # noqa: F811
    from aifw.assessment import added_text

    code_change(project)
    assert "print(2)" in added_text(project, [None, "no-such-ref"], ["app.py"])


def test_manual_classify_compares_with_head_or_only_with_the_given_base(project):  # noqa: F811
    branch_with_a_rule(project)
    assert result(project, "change", "classify", "--diff")["level"] != "L3"
    assert result(project, "change", "classify", "--diff", "--base", "main")["level"] == "L3"
    (project / "CONSTITUTION.md").unlink()
    assert result(project, "change", "classify", "--diff")["level"] == "L3"
    assert result(project, "change", "classify", "--diff", "--base", "main")["level"] != "L3"


# SCN-AIFW-IMPASSE-LIMIT


def attempts(impact, outcomes):
    case = impasse.create_impasse_case("impasse:x", impact)
    for n, outcome in enumerate(outcomes):
        attempt = dict(
            id=f"a{n}", hypothesis=f"cause {n}", intervention=f"fix {n}", evidence=["log.txt"],
            occurredAt=AT, outcome=outcome,
        )  # fmt: skip
        case = impasse.record_attempt(case, attempt)
    return case


@pytest.mark.parametrize(
    ("impact", "outcomes"),
    [
        ("L2", ["inconclusive", "inconclusive"]),
        ("L2", ["failure", "inconclusive"]),
        ("L0", ["inconclusive"] * 5),
        ("L1", ["inconclusive", "failure"] * 2 + ["inconclusive"]),
    ],
)
def test_every_unsuccessful_attempt_counts_toward_the_limit(impact, outcomes):
    case = attempts(impact, outcomes)
    assert (case["state"], case["openReason"]) == ("OPEN", "distinct-attempt-limit")


def test_four_attempts_in_l0_stay_suspected():
    case = attempts("L0", ["inconclusive"] * 4)
    assert case["state"] == "SUSPECTED" and "openReason" not in case


# SCN-AIFW-DOCTOR-LOCAL


def test_doctor_never_starts_wsl():
    started = []

    def run(command, *_, **__):
        started.append(command)
        return dict(ok=True, stdout="v1\n", stderr="")

    report = gates.run_doctor(platform="win32", run=run)
    assert not any("wsl" in command.lower() for command in started)
    assert "wsl" not in report
    assert report["healthy"] is True


# A5: dead weight is gone


def test_dead_weight_is_gone():
    for name in ("evals", "schemas/change-case.schema.json", "templates/change-case.yaml"):
        assert not (REPO / name).exists(), name
