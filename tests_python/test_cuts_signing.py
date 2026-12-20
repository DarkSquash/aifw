"""Signed commits no longer prove a human approval (ADR-0076, SCN-AUTONOMY-NO-SIGNED-COMMIT)."""

from pathlib import Path
import subprocess

from aifw import brownfield, impasse, intake
from aifw.common import read_yaml, write_yaml
from aifw.hooks import handle
from aifw.permissions import load_permission_policy
from aifw.shell import analyze
from test_workflows import AT, init

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
READY = dict(
    problem="Solve a real problem",
    audiences=["Users"],
    outcomes=["Working product"],
    scope={"in": ["Core"], "out": ["Extra"]},
    dataClassification="public",
    autonomy=dict(
        localGit=True, remoteGit="approval-required", previewDeploy=True, productionDeploy="approval-required"
    ),
    unknowns=[],
)


def pre(root, tool, **tool_input):
    out = handle(dict(cwd=str(root), tool_name=tool, tool_input=tool_input))
    return out and out["hookSpecificOutput"]["permissionDecision"]


def require_signed(root):
    data = read_yaml(root / ".aifw/permissions.yaml")
    write_yaml(root / ".aifw/permissions.yaml", dict(data, approvals=dict(requireSignedCommit=True)))


def commit_unsigned(root):
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(GIT + ["add", "-A"], cwd=root, check=True)
    subprocess.run(GIT + ["commit", "-qm", "unsigned"], cwd=root, check=True)


def test_unsigned_charter_approval_counts(tmp_path):
    init(tmp_path)
    write_yaml(tmp_path / ".aifw/charter.yaml", dict(read_yaml(tmp_path / ".aifw/charter.yaml"), **READY))
    intake.approve_workspace(tmp_path, "human:me", AT)
    require_signed(tmp_path)
    load_permission_policy(tmp_path)  # the key stays valid
    commit_unsigned(tmp_path)
    assert intake.assess_intake(tmp_path)["charterApproved"]


def test_unsigned_adoption_and_impasse_decision_count(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nname="x"\nversion="1"\n')
    init(tmp_path, "python", True)
    brownfield.write_analysis(tmp_path, AT)
    brownfield.apply_mapping(tmp_path, AT)
    brownfield.approve_mapping(tmp_path, "human:me", AT)
    case = impasse.create_impasse_case("impasse:x", "L2")
    impasse.save_case(tmp_path, dict(case, state="RESOLVED", humanDecision=dict(decidedBy="human:me")))
    require_signed(tmp_path)
    commit_unsigned(tmp_path)
    assert pre(tmp_path, "Edit", file_path="app.py") is None
    assert brownfield.assess_adoption(tmp_path)["status"] != "invalid"


def test_signed_commit_is_a_plain_commit(tmp_path):
    assert analyze("git commit -S -m x")["kind"] == "commit"
    assert analyze("git -c commit.gpgsign=true commit -m x")["kind"] == "commit"
    init(tmp_path)
    data = read_yaml(tmp_path / ".aifw/permissions.yaml")
    write_yaml(tmp_path / ".aifw/permissions.yaml", dict(data, commits="allow"))
    assert pre(tmp_path, "Bash", command="git commit -S -m x") is None


def test_no_module_imports_signing():
    package = Path(__file__).parents[1] / "python/aifw"
    assert not (package / "signing.py").exists()
    assert not [p.name for p in package.glob("*.py") if "signing" in p.read_text(encoding="utf-8")]
