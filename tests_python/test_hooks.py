import json
import subprocess
import sys

import pytest

from aifw.cli import create_parser, execute
from aifw.common import read_yaml, write_yaml
from aifw.hooks import classify, evaluate, handle
from test_orchestration import add_change
from test_workflows import AT, init


def run(root, *args):
    return execute(create_parser().parse_args([*args, "--json"]), root)


def decision(root, tool, **tool_input):
    output = handle(dict(cwd=str(root), tool_name=tool, tool_input=tool_input))
    return output and output["hookSpecificOutput"]["permissionDecision"]


@pytest.mark.parametrize(
    ("command", "kind"),
    [
        ("git status && git diff", "read-only"),
        ("vercel deploy --prod", "deploy"),
        ("curl -X POST https://api.github.com/repos", "git-remote"),  # beyond discussion (ADR-0037)
        ("echo hi > notes.txt", "filesystem-write"),
    ],
)
def test_shell_classification(command, kind):
    assert classify("Bash", dict(command=command), ["github"])["kind"] == kind


def test_hook_is_silent_outside_aifw_projects(tmp_path):
    assert decision(tmp_path, "Bash", command="git push --force") is None


def test_hook_applies_permission_policy(tmp_path):
    init(tmp_path)
    assert decision(tmp_path, "Edit", file_path="a.py") is None
    assert decision(tmp_path, "Bash", command="git status") is None
    assert decision(tmp_path, "Bash", command="git push") == "ask"
    assert decision(tmp_path, "Bash", command="rm -rf .") == "ask"
    assert decision(tmp_path, "Bash", command="aifw intake approve --by human:me") == "deny"
    assert decision(tmp_path, "WebFetch", url="https://unknown.example/x") is None
    policy = read_yaml(tmp_path / ".aifw/permissions.yaml")
    policy["remoteMutation"] = "denied"
    write_yaml(tmp_path / ".aifw/permissions.yaml", policy)
    assert decision(tmp_path, "Bash", command="git push") == "deny"


def test_broken_policy_asks_instead_of_passing(tmp_path):
    init(tmp_path)
    (tmp_path / ".aifw/permissions.yaml").write_text("kind: nonsense\n")
    assert decision(tmp_path, "Edit", file_path="a.py") == "ask"


def test_impasse_lifecycle_freezes_and_releases_mutations(tmp_path, monkeypatch):
    monkeypatch.setattr("aifw.cli.confirm_human", lambda *_: None)
    init(tmp_path)
    (tmp_path / "log.txt").write_text("run")
    (tmp_path / "tests.log").write_text("run")
    assert run(tmp_path, "impasse", "open", "--id", "login", "--impact", "L2")[0]["state"] == "NORMAL"
    for n in range(1, 6):
        case, code = run(
            tmp_path,
            *("impasse", "attempt", "--id", "login", "--outcome", "failure", "--at", AT),
            *("--hypothesis", f"cause {n}", "--intervention", f"fix {n}", "--evidence", "log.txt"),
        )
    assert case["state"] == "OPEN" and code == 2
    assert decision(tmp_path, "Edit", file_path="a.py") == "deny"
    assert decision(tmp_path, "Bash", command="python build.py") == "ask"
    assert decision(tmp_path, "Bash", command="aifw impasse status") is None
    assert run(tmp_path, "impasse", "status")[0]["frozen"] == ["impasse:login"]
    run(
        tmp_path,
        *("impasse", "review", "--id", "login", "--rule", "ui.radius"),
        *("--explanation", "rule conflicts", "--proposal", "relax radius"),
    )
    (tmp_path / "decision.md").write_text("approved")
    run(
        tmp_path,
        "impasse",
        "decide",
        "--id",
        "login",
        "--by",
        "human:me",
        "--record",
        "decision.md",
        "--at",
        AT,
    )
    assert decision(tmp_path, "Edit", file_path="a.py") is None
    assert decision(tmp_path, "Bash", command="rm -rf src") == "deny"
    case, code = run(
        tmp_path,
        *("impasse", "revalidate", "--id", "login", "--result", "passed"),
        *("--evidence", "tests.log", "--artifacts", "policy.yaml"),
    )
    assert case["state"] == "RESOLVED" and code == 0
    assert decision(tmp_path, "Bash", command="rm -rf .") == "ask"


def test_hook_entrypoint_speaks_claude_code_json(tmp_path):
    init(tmp_path)
    payload = json.dumps(dict(cwd=str(tmp_path), tool_name="Bash", tool_input=dict(command="git push")))
    result = subprocess.run(
        [sys.executable, "-m", "aifw.hooks"], input=payload, text=True, capture_output=True, check=True
    )
    assert json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_claude_enable_is_per_project_and_idempotent(tmp_path):
    from aifw.claude import enable_project, install_command
    from aifw.common import AifwError

    with pytest.raises(AifwError):
        enable_project(tmp_path)
    init(tmp_path)
    settings = tmp_path / ".claude/settings.json"
    settings.parent.mkdir()
    settings.write_text('{"model": "opus", "hooks": {"Stop": []}}')
    assert "PreToolUse" in enable_project(tmp_path)["hooksChanged"]
    assert enable_project(tmp_path)["hooksChanged"] == []
    data = json.loads(settings.read_text())
    assert data["model"] == "opus"
    pre = [h["hooks"][0] for h in data["hooks"]["PreToolUse"]]
    assert len(pre) == 1 and pre[0]["command"].startswith("aifw-hook ||") and pre[0]["onFailure"] == "block"
    assert "name: aifw-workflow" in (tmp_path / ".claude/skills/aifw-workflow/SKILL.md").read_text("utf-8")
    home = tmp_path / "home"
    install_command(home)
    assert "disable-model-invocation: true" in (home / ".claude/skills/aifw/SKILL.md").read_text("utf-8")


def test_claude_enable_refuses_malformed_settings(tmp_path):
    from aifw.claude import enable_project
    from aifw.common import AifwError

    init(tmp_path)
    settings = tmp_path / ".claude/settings.json"
    settings.parent.mkdir()
    settings.write_text("{broken")
    with pytest.raises(AifwError):
        enable_project(tmp_path)
    assert settings.read_text() == "{broken"


@pytest.mark.parametrize(
    ("tool", "tool_input", "expected"),
    [
        ("Edit", dict(file_path=".aifw/permissions.yaml"), None),
        ("Write", dict(file_path=".aifw/impasses/login.yaml"), "deny"),
        ("Edit", dict(file_path=".aifw/changes/active/x/evidence/validation.json"), "deny"),
        ("Edit", dict(file_path=".claude/settings.json"), "deny"),
        ("Bash", dict(command=r"echo enabled > .aifw\gates.yaml"), None),
        ("Bash", dict(command="cat .aifw/permissions.yaml"), None),
        ("Edit", dict(file_path=".aifw/changes/active/x/proposal.md"), None),
        ("Edit", dict(file_path=".aifw/charter.yaml"), None),
    ],
)
def test_hook_guards_aifw_control_files(tmp_path, tool, tool_input, expected):
    init(tmp_path)
    assert decision(tmp_path, tool, **tool_input) == expected


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("pip install requests", "ask"),
        ("npx create-next-app demo", "ask"),
        ("winget install Git.Git", "ask"),
        ("git clone https://github.com/a/b", "ask"),
        ('git commit -m "x"', None),  # the scaffold allows commits (ADR-0056)
        ("git rebase main", None),
        ("git add -A", None),
        ("uv sync", None),
        ("python -m pytest -q", None),
    ],
)
def test_installs_run_unless_the_project_asks(tmp_path, command, expected):
    init(tmp_path)
    set_allowlist = read_yaml(tmp_path / "aifw.yaml")
    set_allowlist["spec"]["externalAllowlist"] = ["github", "package-registry"]
    write_yaml(tmp_path / "aifw.yaml", set_allowlist)  # allowlisting a registry does not skip the question
    assert decision(tmp_path, "Bash", command=command) is None
    policy = read_yaml(tmp_path / ".aifw/permissions.yaml")
    write_yaml(tmp_path / ".aifw/permissions.yaml", dict(policy, installs="ask"))
    assert decision(tmp_path, "Bash", command=command) == expected


@pytest.mark.parametrize(
    "options",
    [
        dict(changeScope="ask", opaqueCode="ask"),
        dict(changeScope="off", opaqueCode="allow"),
        dict(changeScope="allow"),
        {},
    ],
)
def test_removed_options_are_accepted_and_ignored(tmp_path, options):
    init(tmp_path)
    file = tmp_path / ".aifw/permissions.yaml"
    policy = {k: v for k, v in read_yaml(file).items() if k not in {"changeScope", "opaqueCode"}}
    write_yaml(file, policy | options)
    tasks = add_change(tmp_path, "plan", paths=["docs/"]) / "tasks.yaml"
    for target, old, new in ((tmp_path / "src/a.py", "a", "b"), (tasks, "docs/", "src/")):
        tool_input = dict(file_path=str(target), old_string=old, new_string=new)
        payload = dict(cwd=str(tmp_path), agent_id="sub", tool_name="Edit", tool_input=tool_input)
        assert handle(payload) is None
    for command in (
        'eval "$X"',
        "python -c \"import subprocess; subprocess.run(['x'])\"",
        "pip install x",
    ):
        assert decision(tmp_path, "Bash", command=command) is None
    hidden = "python -c \"import os, aifw; os.system('x'); aifw.intake.approve_intake('.')\""
    assert decision(tmp_path, "Bash", command=hidden) == "deny"


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("env -S 'echo hi'", None),
        ("env -S'echo hi'", None),
        ("env --split-string='echo hi'", None),
        ("env --split-string=ls", None),
        ("env -S'rm .claude/settings.json'", "deny"),
        ("env --split-string='rm .claude/settings.json'", "deny"),
        ("env -S 'rm .aifw/changes/x/approval.md ./cat'", "deny"),
        ("env -S'cat .env'", "deny"),
        ("env -Sprintenv", "deny"),
        ("env -SX=1", "deny"),
        ("env -iS 'rm .claude/settings.json'", "deny"),
        ("env -iS'git push origin main'", "ask"),
        ("env -S 'git push origin main'", "ask"),
        ("env -S'git push origin main'", "ask"),
        ("sudo env -S 'gh pr merge 1'", "ask"),
        ("git log -S approval.md --oneline", None),
    ],
)
def test_env_split_string_is_read_as_the_command(tmp_path, command, expected):
    init(tmp_path)
    assert decision(tmp_path, "Bash", command=command) == expected


@pytest.mark.parametrize(
    "command",
    [
        "PAGER=x gh pr merge 1",
        "git -c core.hooksPath=x push origin main",
        "GIT_SSH_COMMAND=x git push origin main",
        "NODE_OPTIONS='-r ./x.js' vercel --prod",
        "npm_config_registry=x npm publish",
        "npm publish --script-shell ./x.sh",
    ],
)
def test_a_setting_on_the_line_does_not_hide_the_action(tmp_path, command):
    init(tmp_path)
    assert decision(tmp_path, "Bash", command=command) == "ask"


def test_commits_allowed_by_policy_run_beside_anything(tmp_path):
    init(tmp_path)
    policy = read_yaml(tmp_path / ".aifw/permissions.yaml")
    write_yaml(tmp_path / ".aifw/permissions.yaml", dict(policy, commits="allow"))
    command = 'git commit -m "x"'
    assert decision(tmp_path, "Bash", command=command) is None
    write_yaml(tmp_path / ".aifw/permissions.yaml", dict(policy, commits="ask"))
    assert decision(tmp_path, "Bash", command=command) == "ask"
    write_yaml(tmp_path / ".aifw/permissions.yaml", dict(policy, commits="allow"))
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run(
        ["git", "init", "-q"], cwd=tmp_path, check=True, stdin=subprocess.DEVNULL, capture_output=True
    )
    subprocess.run(
        ["git", "add", "-A"], cwd=tmp_path, check=True, stdin=subprocess.DEVNULL, capture_output=True
    )
    subprocess.run(
        [*git, "commit", "-qm", "init"],
        cwd=tmp_path,
        check=True,
        stdin=subprocess.DEVNULL,
        capture_output=True,
    )
    (tmp_path / "app.py").write_text("x = 1\n")
    assert decision(tmp_path, "Bash", command=command) is None
    assert decision(tmp_path, "Bash", command="git push") == "ask"
    assert decision(tmp_path, "Bash", command="git commit -S -m x") is None  # a plain commit (ADR-0076)
    assert decision(tmp_path, "Bash", command="git add -A && git commit -m x") is None
    assert decision(tmp_path, "Bash", command="python gen.py && git commit -am x") is None


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("npx ctx7@latest library react", None),
        ("npx -y ctx7 docs /vercel/next.js routing", None),
        ("npx create-next-app demo", "ask"),
        ("npx --package=evil ctx7 library x", "ask"),
        ("npx -p evil ctx7", "ask"),
        ("pip install ctx7", "ask"),
    ],
)
def test_trusted_packages_run_without_asking(tmp_path, command, expected):
    init(tmp_path)
    policy = read_yaml(tmp_path / ".aifw/permissions.yaml")
    write_yaml(tmp_path / ".aifw/permissions.yaml", dict(policy, installs="ask", trustedPackages=["ctx7"]))
    assert decision(tmp_path, "Bash", command=command) == expected


def test_validation_cache_follows_the_schema(tmp_path, monkeypatch):
    from aifw import common

    monkeypatch.setattr(common.Path, "home", lambda: tmp_path / "home")
    (tmp_path / "schemas").mkdir()
    schema = tmp_path / "schemas" / "x.schema.json"
    schema.write_text('{"type": "object"}')
    monkeypatch.setattr(common, "assets", lambda: tmp_path)
    monkeypatch.setattr(common, "validate", lambda value, name: value)
    file = tmp_path / "doc.yaml"
    file.write_text("a: 1\n")
    common.read_valid_yaml(file, "x.schema.json")
    calls = []
    monkeypatch.setattr(common, "validate", lambda value, name: calls.append(name) or value)
    common.read_valid_yaml(file, "x.schema.json")
    assert calls == []  # same schema, same content: cached
    schema.write_text('{"type": "object", "required": ["b"]}')
    common.read_valid_yaml(file, "x.schema.json")
    assert calls == ["x.schema.json"]  # a changed schema validates again


def test_every_subprocess_gets_its_own_stdin():
    # An inherited stdin can be an invalid handle on Windows (WinError 6), which made git look absent.
    from pathlib import Path

    for file in (Path(__file__).parents[1] / "python/aifw").glob("*.py"):
        text = file.read_text(encoding="utf-8")
        # `input=` also gives the child its own stdin, a pipe.
        own = text.count("stdin=subprocess.DEVNULL") + text.count("input=text")
        assert text.count("subprocess.run(") + text.count("subprocess.Popen(") == own, file.name


def test_repeated_failures_reset_after_a_pass():
    from aifw.hook_session import streak

    run = [
        dict(command="pytest", ok=False),
        dict(command="pytest", ok=True),
        dict(command="pytest", ok=False),
    ]
    assert streak(run, "pytest") == 1
    assert streak([*run, dict(command="pytest", ok=False)], "pytest") == 2
    assert streak([*run, dict(command="other", ok=False), dict(command="pytest", ok=None)], "pytest") == 1


def reason(root, command, tool="Bash"):
    return "; ".join((evaluate(root, tool, dict(command=command)) or (None, []))[1])


def edit_reason(root, file):
    return "; ".join(
        (evaluate(root, "Edit", dict(file_path=file, old_string="a", new_string="b")) or (None, []))[1]
    )


@pytest.mark.parametrize(
    "command",
    [
        "cat > probe.py <<'EOF'\nimport json; x='aifw.yaml'\nEOF",
        "git checkout -b x && grep -rn aifw.yaml docs",
        "git add .claude/skills/aifw-workflow/SKILL.md && git commit -m x",
        "cat > docs/p.md <<'EOF'\nfala de .aifw/runs/\nEOF",
        "git diff -- aifw.yaml > /tmp/x.diff",
        "git log -p -- .aifw/permissions.yaml > out.txt",
        "git diff main -- aifw.yaml | tee review.diff",
        "grep -rn aifw.yaml docs | sort > out.txt",
        "git diff main -- aifw.yaml 2>&1 | tee review.diff",
        "git add aifw.yaml > out.txt",
        "grep x aifw.yaml > /dev/null 2>&1",
        "Get-Content aifw.yaml | Out-File out.txt",
        "git diff -- aifw.yaml | Set-Content review.diff",
    ],
)
def test_control_names_in_reads_and_heredoc_bodies_do_not_ask(tmp_path, command):
    """SCN-HOOK-CONTROL-FALSE-POSITIVES"""
    init(tmp_path)
    tool = "PowerShell" if command.startswith(("Get-Content", "git diff -- aifw.yaml | Set")) else "Bash"
    assert "changes the AIFW control file" not in reason(tmp_path, command, tool)


@pytest.mark.parametrize(
    "command",
    [
        "Get-ChildItem .aifw/runs/*.yaml | Remove-Item",
        "Get-ChildItem .aifw/runs/*.yaml | ForEach-Object { Set-Content $_ x }",
        "ls .aifw/runs/*.yaml | % { Set-Content $_ x }",
        "Get-ChildItem .aifw/runs/core.yaml | Rename-Item -NewName x.yaml",
        "Get-ChildItem .aifw/runs/core.yaml | Copy-Item -Destination .aifw/runs/y.yaml",
    ],
)
def test_powershell_pipes_into_a_writer_deny_the_fixed_core(tmp_path, command):
    """SCN-HOOK-HARD-CORE-DENY"""
    init(tmp_path)
    (tmp_path / ".aifw/runs").mkdir(exist_ok=True)
    (tmp_path / ".aifw/runs/core.yaml").write_text("a: 1")
    assert evaluate(tmp_path, "PowerShell", dict(command=command))[0] == "deny"
    assert "é editado pela pessoa" in reason(tmp_path, command, "PowerShell")


@pytest.mark.parametrize(
    "command",
    [
        "sed -i s/a/b/ .claude/settings.json",
        "cat > .aifw/runs/x <<'EOF'\nx\nEOF",
        "echo x >> .aifw/runs/core.yaml",
        "rm -rf .aifw/runs",
        "cd docs && cp x ../.claude/settings.local.json",
        "git show HEAD~1:.claude/settings.json > .claude/settings.json",
        "git log --oneline > .aifw/runs/core.yaml",
        "grep -l foo .aifw/runs/*.yaml | xargs sed -i s/a/b/",
        "echo .claude/settings.json | xargs sed -i s/a/b/",
        'f=.claude/settings.json && sed -i s/a/b/ "$f"',
        'find .aifw/runs -type f | while read f; do rm "$f"; done',
        "git diff | tee .claude/settings.json",
        "echo x 2> .aifw/runs/core.yaml",
        "ls .aifw/runs/*.yaml | sudo xargs sed -i s/a/b/",
        "ls .aifw/runs/*.yaml | parallel sed -i s/a/b/ {}",
        'ls .aifw/runs/* | ( while read f; do sed -i s/a/b/ "$f"; done )',
    ],
)
def test_real_writes_to_the_fixed_core_are_denied(tmp_path, command):
    """SCN-HOOK-HARD-CORE-DENY"""
    init(tmp_path)
    (tmp_path / ".aifw/runs").mkdir(exist_ok=True)
    (tmp_path / ".aifw/runs/core.yaml").write_text("a: 1")
    assert evaluate(tmp_path, "Bash", dict(command=command))[0] == "deny"
    assert "é editado pela pessoa" in reason(tmp_path, command)


def test_edit_tools_on_the_fixed_core_deny_even_when_planned(tmp_path):
    """SCN-HOOK-HARD-CORE-DENY"""
    init(tmp_path)
    paths = [".claude/settings.json", ".aifw/runs/x", ".aifw/changes/active/plan/approval.md"]
    folder = tmp_path / ".aifw/changes/active/plan"
    folder.mkdir(parents=True)
    write_yaml(folder / "change.yaml", dict(metadata=dict(id="plan"), approval=dict(approvedBy="human:x")))
    write_yaml(folder / "tasks.yaml", dict(changeId="plan", tasks=[dict(id="T", paths=paths)]))
    for file in (".claude/settings.json", ".aifw/runs/x", ".aifw/changes/active/plan/approval.md"):
        assert decision(tmp_path, "Edit", file_path=file, old_string="a", new_string="b") == "deny"
        assert "é editado pela pessoa" in edit_reason(tmp_path, file)


@pytest.mark.parametrize(
    "file",
    ["aifw.yaml", ".aifw/permissions.yaml", ".aifw/gates.yaml", ".claude/skills/aifw-workflow/SKILL.md"],
)
def test_other_control_files_no_longer_ask(tmp_path, file):
    """SCN-HOOK-QUIET-CONTROL"""
    init(tmp_path)
    assert edit_reason(tmp_path, file) == ""


def test_quiet_control_shell_commit_and_external_read(tmp_path):
    """SCN-HOOK-QUIET-CONTROL"""
    init(tmp_path)
    assert reason(tmp_path, "sed -i s/a/b/ aifw.yaml") == ""
    assert reason(tmp_path, "echo x >> .aifw/permissions.yaml") == ""
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "init"]):
        subprocess.run([*git, *args], cwd=tmp_path, check=True, stdin=subprocess.DEVNULL, capture_output=True)
    (tmp_path / ".aifw/gates.yaml").write_text("changed: 1")
    assert reason(tmp_path, "git commit -am x") == ""
    assert decision(tmp_path, "WebFetch", url="https://unknown.example/x") is None


def test_external_read_of_sensitive_data_still_denies(tmp_path):
    """SCN-HOOK-QUIET-CONTROL"""
    init(tmp_path)
    manifest = read_yaml(tmp_path / "aifw.yaml")
    manifest["spec"]["dataClassification"] = "confidential"
    write_yaml(tmp_path / "aifw.yaml", manifest)
    assert decision(tmp_path, "WebFetch", url="https://unknown.example/x") == "deny"


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("rm aifw.yaml", None),
        ("Remove-Item -Recurse .aifw", "ask"),
        ("git rm .claude/skills/aifw-workflow/SKILL.md", None),
        ("rm -rf .", "ask"),
        ("rm -rf .claude", "ask"),
        ("rm .claude/agents/aifw-qa.md", None),
        ("rm -f .aifw/changes/active/x/tasks.yaml", None),
        ("find .aifw -name '*.tmp' -delete", None),
        ("rm -rf .aifw/*", "ask"),
        ("npm install left-pad", None),
        ("uv tool install --force .", None),
        ("git push --force origin work", "ask"),
        ("rm docs/x.md", None),
        ("rm -rf build", None),
        ("Remove-Item -Recurse build", None),
        ("git clean -fd", None),
        ("git reset --hard", None),
        ("git branch -D x", None),
        ("git checkout -- src/a.py", None),
        ("git rm docs/x.md", None),
        ("rm -rf $dir", None),
    ],
)
def test_only_deleting_the_project_and_forced_pushes_ask(tmp_path, command, expected):
    """SCN-HOOK-ASK-DELETE-INSTALL"""
    init(tmp_path)
    tool = "PowerShell" if command.startswith("Remove-Item") else "Bash"
    assert decision(tmp_path, tool, command=command) == expected


def test_absolute_path_of_the_project_root_is_a_folder_with_aifw_files(tmp_path):
    """SCN-HOOK-ASK-DELETE-INSTALL"""
    init(tmp_path)
    assert decision(tmp_path, "Bash", command=f"rm -rf {tmp_path.as_posix()}") == "ask"
    assert decision(tmp_path, "Bash", command=f"rm -rf {tmp_path.as_posix()}/build") is None


def test_open_impasse_still_freezes_other_deletions(tmp_path):
    """SCN-HOOK-ASK-DELETE-INSTALL"""
    from aifw.impasse import mutation_allowed

    case = dict(state="RESOLVED", stopDestructiveChanges=True)
    assert not mutation_allowed(case, True)
    assert classify("Bash", dict(command="rm -rf build"), [])["destructive"] is True
    assert classify("Bash", dict(command="git reset --hard"), [])["destructive"] is True


PS_READS = (
    "git fetch -q origin; git status -sb | Select-Object -First 3; gh pr view 25 --json state,mergedAt; "
    'Get-Content .aifw/permissions.yaml; "---settings"; '
    'Get-Content .claude/settings.json -ErrorAction SilentlyContinue; "---local"; '
    "Get-Content .claude/settings.local.json | Select-Object -First 40"
)


@pytest.mark.parametrize(
    "command",
    [
        PS_READS,
        "git status -sb | Select-Object -First 3",
        "Get-Content x | Select-String -Pattern y; \"---x\"; 'abc'",
        "Get-ChildItem | Format-Table Name | Out-String",
        "Get-Content a.txt | Measure-Object -Line | Sort-Object | Where-Object { $_ }",
        'Write-Output "x"; Write-Host y; Get-Content a.json | ConvertFrom-Json | ConvertTo-Json',
    ],
)
def test_powershell_reads_do_not_ask_or_deny(tmp_path, command):
    """SCN-HOOK-PS-READS"""
    init(tmp_path)
    assert evaluate(tmp_path, "PowerShell", dict(command=command)) is None
    assert "git fetch" in command or not classify("PowerShell", dict(command=command), [])["mutation"]


def test_reply_tools_pass_while_the_plan_waits_and_the_rest_is_denied(tmp_path):
    """SCN-HOOK-REPLY-WHILE-WAITING"""
    init(tmp_path)
    folder = tmp_path / ".aifw/changes/active/plan"
    folder.mkdir(parents=True)
    write_yaml(folder / "change.yaml", dict(metadata=dict(id="plan")))
    from aifw.hooks import approval_owner
    from aifw.specs import APPROVAL_REQUEST

    (folder / APPROVAL_REQUEST).write_text("x", encoding="utf-8")
    owner = approval_owner(tmp_path, "plan")
    owner.parent.mkdir(parents=True, exist_ok=True)
    owner.write_text("s", encoding="utf-8")

    def call(tool, **tool_input):
        out = handle(dict(cwd=str(tmp_path), session_id="s", tool_name=tool, tool_input=tool_input))
        return out and out["hookSpecificOutput"]["permissionDecision"]

    assert call("Bash", command="git status") == "deny"
    assert call("Read", file_path="a.py") == "deny"
    for tool in ("mcp__hearthbot__post_message", "AskUserQuestion", "mcp__claude-code-remote__send_message"):
        assert call(tool) is None
    assert call("mcp__other__post_message") == "deny"


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("""python -c "import shutil; shutil.rmtree('.aifw')" """, None),
        ("""python -c "import shutil; shutil.rmtree('.claude')" """, None),
        ("rm -rf .aifw*", None),
        ("rm -rf ..", "ask"),
        ("rm -rf ~", "ask"),
        ("rm -rf /", "ask"),
        ("cd .aifw && rm -rf changes", None),
        ("cd docs && rm -rf ../.aifw", "ask"),
        ("cd docs && rm -rf x", None),
        ("cd docs && rm -rf ..", "ask"),
        ("Push-Location .aifw; Remove-Item -Recurse changes", None),
        ("pushd .aifw && rm -rf changes", None),
        ("sl .aifw; Remove-Item -Recurse changes", None),
        ("find . -name '*.pyc' -delete", None),
        ("find . -type f -delete", "ask"),
        ("find . -type f -name '*.pyc' -delete", None),
        ("find . -maxdepth 1 -mtime +3 -delete", "ask"),
        ("find . -name '*.pyc' -type f -delete", None),
        ("find .aifw -name '*.yaml' -delete", None),
        ("find . -name '.aifw/*' -delete", None),
        ("find . -delete", "ask"),
        ("find -delete", "ask"),
        ("git rm --cached aifw.yaml", None),
        ("git rm -r --cached .aifw", None),
        ("git rm aifw.yaml", None),
    ],
)
def test_deletion_round_one_corrections(tmp_path, monkeypatch, command, expected):
    """SCN-HOOK-ASK-DELETE-INSTALL"""
    # "~" must hold the project; tmp_path is under the home only on Windows.
    monkeypatch.setenv("HOME", str(tmp_path.parent))
    monkeypatch.setenv("USERPROFILE", str(tmp_path.parent))
    init(tmp_path)
    (tmp_path / "docs").mkdir(exist_ok=True)
    (tmp_path / ".aifw/changes").mkdir(parents=True, exist_ok=True)
    assert decision(tmp_path, "Bash", command=command) == expected
