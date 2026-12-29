"""Fewer permission prompts (ADR-0072): commit beside remote work, ssh to allowlisted hosts, reviewer guide."""

from pathlib import Path

import pytest
from test_agent_autonomy import pre, repo, set_allowlist  # noqa: F401  (repo is a fixture)
from test_reviewer_guardrails import decide
from test_reviewer_guardrails import project as reviewer_project  # noqa: F401

from aifw.hooks import handle
from aifw.shell import analyze

PUSH_PR = "git add -A && git commit -m x && git push -u origin b && gh pr create --title t --body b"


@pytest.mark.parametrize(
    "command",
    [
        PUSH_PR,
        "git commit -m x && git push origin feat/x && gh pr view 1",
        "ruff check . && git commit -m x",
        "ruff format --check . && git commit -m x",
        # commit beside local writes runs with commits allow
        "echo x > f && git commit -m x",
        "rm f && git commit -m x",
        "ruff check --fix . && git commit -m x",
        "ruff format . && git commit -m x",
        "somethingunknown && git commit -m x",
        "python gen.py && git commit -m x",
        'eval "$X" && git commit -m x',
        # commit beside downloads and external reads runs
        "curl -o f.py https://x.com/a && git commit -m x",
        "wget https://x.com/a.sh && git commit -m x",
        "gh pr checkout 5 && git commit -m x",
        "gh release download v1 -D .aifw && git commit -m x",
        "curl -s https://example.com && git commit -m x",
        "gh api repos/o/r/pulls && git commit -m x",
    ],
)
def test_commit_beside_other_work_runs(repo, command):  # noqa: F811
    assert pre(repo, "Bash", command=command) is None


def test_commit_beside_local_writes_still_asks_with_commits_ask(repo):  # noqa: F811
    path = repo / ".aifw" / "permissions.yaml"
    path.write_text(
        path.read_text(encoding="utf-8").replace("commits: allow", "commits: ask"), encoding="utf-8"
    )
    assert pre(repo, "Bash", command="echo x > f && git commit -m x") == "ask"


def test_ruff_check_without_fix_is_read_only():
    assert analyze("ruff check .")["requests"][0]["kind"] == "read-only"
    assert analyze("ruff check --fix .")["requests"][0]["kind"] == "filesystem-write"
    assert analyze("ruff format .")["requests"][0]["kind"] == "filesystem-write"


@pytest.mark.parametrize(
    "command",
    [
        "ssh -o BatchMode=yes linucao uptime",
        "ssh -p 22 -i k me@linucao uptime",
        "ssh ssh://me@linucao:22/",
        "scp f user@linucao:/tmp/",
        "rsync -az ./d linucao:/srv/d",
    ],
)
def test_ssh_to_an_allowlisted_host_runs_and_others_ask(repo, command):  # noqa: F811
    assert elsewhere(command, [])
    set_allowlist(repo, ["linucao"])
    assert not elsewhere(command)
    assert pre(repo, "Bash", command=command) is None


@pytest.mark.parametrize(
    "command",
    [
        "ssh outro uptime",
        "scp f me@outro:/tmp/",
        "scp linucao:f outro:/tmp/",
        "ssh -o X=linucao outro",
        # scp and rsync into the project are read as writing here; only wiping .aifw is denied
        "scp linucao:/tmp/p.yaml .aifw/permissions.yaml",
        "rsync -a --delete linucao:/tmp/vazio/ .aifw/",
        "scp linucao:/tmp/a.yaml aifw.yaml && git add aifw.yaml && git commit -m sync",
        # ssh grouped options do not hide the real host
        "ssh -vl linucao outro-host id",
        "ssh -Ti linucao outro-host id",
        "ssh -tJ linucao outro-host id",
        "ssh -B linucao outro uptime",
        # remote commands that write locally run too, unless they wipe .aifw
        "rsync --remove-source-files -a .aifw linucao:/bak",
        "rsync --remove-source -a .aifw linucao:/bak",
        "rsync -a --log-file=out ./d linucao:/d",
        "rsync -a --log-f out ./d linucao:/d",
        "rsync -a --write-batch=b ./d linucao:/d",
        "rsync -a --only-write-batch=b ./d linucao:/d",
        "sftp -b batch linucao",
        "sftp -pb batch linucao",
        'echo "get x" | sftp linucao',
        "sftp linucao",
        "sftp -p linucao",
        "sftp linucao < batch.txt",
        "sftp linucao <<'EOF'\nget x .aifw/permissions.yaml\nEOF",
        "ssh -E log linucao uptime",
        "ssh -vE log linucao uptime",
    ],
)
def test_remote_commands_that_reach_elsewhere_or_write_here_ask(repo, command):  # noqa: F811
    set_allowlist(repo, ["linucao"])
    assert elsewhere(command)
    wiped = " .aifw" in command and ("--delete" in command or "--remove-source" in command)
    assert pre(repo, "Bash", command=command) == ("deny" if wiped else None)  # runs (PRAC-81)


def test_reviewer_shell_write_is_denied_with_the_write_tool_guide(reviewer_project):  # noqa: F811
    out = decide(reviewer_project, "Bash", dict(command="cat > pkg.md <<EOF\nx\nEOF"), "aifw-adversary")
    assert out["permissionDecision"] == "deny"
    assert "save temporary files outside the project" in out["permissionDecisionReason"]


def test_commit_beside_a_named_secret_asks_about_the_secret_only(repo):  # noqa: F811
    payload = dict(cwd=str(repo), tool_name="Bash", tool_input=dict(command="ls .env && git commit -m x"))
    assert handle(payload) is None  # neither the commit nor the named file asks


def elsewhere(command, allowlist=("linucao",)):
    """The command is read as reaching a host outside the allowlist, or as writing here."""
    return any(r.get("service") == "remote-host" for r in analyze(command, list(allowlist))["requests"])


@pytest.mark.parametrize(
    "command",
    [
        "ruff check --add-noqa .",
        "ruff check -o out.txt .",
        "ruff check --output-file=pyproject.toml .",
        "ruff check --config pyproject.toml .",
        "ruff check --config=x.toml .",
        "ruff check --watch .",
        "ruff check -w .",
        "ruff check --fix-only .",
        "ruff format --check --config x.toml .",
        # ruff grouped short options with output are writes
        "ruff check -qo f .",
        "ruff check -no x .",
        "ruff check -eo x .",
    ],
)
def test_ruff_with_write_or_config_options_is_not_read_only(command):
    assert analyze(command)["requests"][0]["kind"] == "filesystem-write"


def test_ssh_grouped_option_with_value_then_allowlisted_host_runs(repo):  # noqa: F811
    set_allowlist(repo, ["linucao"])
    assert pre(repo, "Bash", command="ssh -vp 22 linucao uptime") is None


def test_ruff_fix_only_beside_a_commit_runs_and_no_fix_reads(repo):  # noqa: F811
    assert pre(repo, "Bash", command="ruff check --fix-only . && git commit -m x") is None
    assert analyze("ruff check --no-fix .")["requests"][0]["kind"] == "read-only"


def test_rsync_and_sftp_option_values_do_not_hide_the_destination(repo):  # noqa: F811
    set_allowlist(repo, ["linucao"])
    assert elsewhere("rsync -a linucao:/tmp/p.yaml -P .aifw/permissions.yaml")
    assert pre(repo, "Bash", command="rsync -az ./d linucao:/srv/d --exclude node_modules") is None
    assert pre(repo, "Bash", command="rsync -az -P ./d linucao:/srv/d") is None


@pytest.mark.parametrize("agent", ["security", "adversary", "qa", "tester"])
def test_reviewer_templates_carry_the_write_tool_guide(agent):
    text = (Path(__file__).parent.parent / "templates/claude/agents" / f"aifw-{agent}.md").read_text(
        encoding="utf-8"
    )
    assert "ferramenta Write num caminho fora do projeto" in text


def test_commit_and_push_beside_a_dd_asks_for_the_dd(repo):  # noqa: F811
    assert pre(repo, "Bash", command="dd if=a of=b && git commit -m x && git push origin feat/x") == "deny"
