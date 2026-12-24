"""SCN-AIFW-NO-RESOLVER: without the authority resolver, old projects keep working."""

import json

from aifw.common import assets, read_yaml, validate
from test_cli import cli, result

LEGACY = (".aifw/effective-policy.json", ".aifw/framework.lock.yaml")


def test_old_project_with_resolver_files_still_runs(tmp_path):
    result(tmp_path, "init", "--id", "legacy", "--name", "Legacy")
    (tmp_path / LEGACY[0]).write_text('{"kind": "EffectivePolicy"}\n', encoding="utf-8")
    (tmp_path / LEGACY[1]).write_text("kind: FrameworkLock\n", encoding="utf-8")
    result(tmp_path, "map", "build")
    assert result(tmp_path, "doctor")["healthy"] is True
    process = cli(tmp_path, "validate", "--level", "L1", "--json")
    # A fresh project only lacks a tests command; nothing else may block.
    assert [b["gateId"] for b in json.loads(process.stdout)["blockers"]] == ["tests"], process.stdout


def test_kept_policy_and_profile_match_their_schemas():
    validate(read_yaml(assets() / "policies/core.yaml"), "policy-set.schema.json")
    validate(read_yaml(assets() / "profiles/python/profile.yaml"), "profile.schema.json")
