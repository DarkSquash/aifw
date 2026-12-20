"""SCN-AIFW-NO-RESOLVER: the authority resolver is gone and old projects keep working."""

import json

import pytest

from aifw.common import assets, read_yaml, validate
from test_cli import REPO, cli, result

LEGACY = (".aifw/effective-policy.json", ".aifw/framework.lock.yaml")


@pytest.mark.parametrize("action", ["build", "check"])
def test_resolve_is_a_usage_error(tmp_path, action):
    process = cli(tmp_path, "resolve", action)
    assert process.returncode == 1
    assert "invalid choice: 'resolve'" in process.stderr


@pytest.mark.parametrize("flags", [[], ["--python"]])
def test_init_creates_no_resolver_files(tmp_path, flags):
    created = result(tmp_path, "init", "--id", "fresh", "--name", "Fresh", *flags)["createdFiles"]
    for name in LEGACY:
        assert name not in created
        assert not (tmp_path / name).exists()


def test_old_project_with_resolver_files_still_runs(tmp_path):
    result(tmp_path, "init", "--id", "legacy", "--name", "Legacy")
    (tmp_path / LEGACY[0]).write_text('{"kind": "EffectivePolicy"}\n', encoding="utf-8")
    (tmp_path / LEGACY[1]).write_text("kind: FrameworkLock\n", encoding="utf-8")
    result(tmp_path, "map", "build")
    assert result(tmp_path, "doctor")["healthy"] is True
    process = cli(tmp_path, "validate", "--level", "L1", "--json")
    # A fresh project only lacks a tests command; nothing else may block.
    assert [b["gateId"] for b in json.loads(process.stdout)["blockers"]] == ["tests"], process.stdout


def test_resolver_code_and_schemas_are_gone():
    for name in (
        "python/aifw/policy.py",
        "schemas/effective-policy.schema.json",
        "schemas/framework-lock.schema.json",
    ):
        assert not (REPO / name).exists(), name


def test_kept_policy_and_profile_match_their_schemas():
    validate(read_yaml(assets() / "policies/core.yaml"), "policy-set.schema.json")
    validate(read_yaml(assets() / "profiles/python/profile.yaml"), "profile.schema.json")
