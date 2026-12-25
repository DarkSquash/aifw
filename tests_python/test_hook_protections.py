"""The hook protections of the change `hook-protections` (PRAC-59): one test per acceptance criterion."""

import shutil

import pytest

from test_agent_autonomy import git
from test_ask_only_what_matters import configure
from test_hooks import decision


@pytest.fixture
def repo(tmp_path, repo_template):
    """A project in feat/x, its main folder's twin on main (`main`) and a worktree in feat/z (`wt`)."""
    root = tmp_path / "project"
    shutil.copytree(repo_template, root)
    configure(root, opaqueCode="allow")
    git(root, "worktree", "add", "-q", "-b", "feat/z", str(tmp_path / "wt"))
    git(root, "worktree", "add", "-q", str(tmp_path / "main"), "main")
    git(root, "branch", "topic")
    (root / "notes.txt").write_text("x", encoding="utf-8")
    return root


def ask(root, command, tool="Bash", cwd=None):
    if cwd is None:
        return decision(root, tool, command=command)
    from aifw.hooks import handle

    output = handle(dict(cwd=str(cwd), tool_name=tool, tool_input=dict(command=command)))
    return output and output["hookSpecificOutput"]["permissionDecision"]


def paths(root, command):
    return command.format(main=(root.parent / "main").as_posix(), wt=(root.parent / "wt").as_posix())


@pytest.mark.parametrize(
    "command",
    [
        "git checkout main && git push",
        "git switch main && git merge x && git push",
        "git checkout main; git push origin HEAD",
        "git checkout main\ngit push",
        "(cd {main} && git push)",
        "cd {main} && git push",
        "git -C {main} push",
        "git -C .. -C main push",
        "cd .. && git -C main push",
        "cd {main} && bash -c 'git push'",
        "git checkout main; if ($?) {{ git push }}",
        "git checkout -B main && git push",
        "git checkout main && git checkout -- notes.txt && git push",
        "git checkout v1.0 && git push",
    ],
)
def test_1_push_is_judged_by_the_branch_and_folder_it_runs_in(repo, command):
    assert ask(repo, paths(repo, command)) == "ask"


def test_1_from_a_worktree(repo):
    wt = repo.parent / "wt"
    for command in ["git -C {main} push", "cd {main} && git push"]:
        assert ask(repo, paths(repo, command), cwd=wt) == "ask"


@pytest.mark.parametrize(
    "command",
    [
        "git checkout -b y && git push -u origin y",
        "git switch -c y && git push",
        "git switch topic && git push",
        "git checkout topic && git push origin HEAD",
        "cd {wt} && git push",
        "git -C {wt} push origin feat",
        "git -C {main} push origin feat",
        "git checkout -- notes.txt && git push",
        "git checkout notes.txt && git push",
        "git -C {main} checkout -b y && git -C {main} push",
        "git -C {wt} checkout main && git push",
        "(cd {main} && git status); git push",
    ],
)
def test_2_work_branch_pushes_gain_no_prompt(repo, command):
    assert ask(repo, paths(repo, command)) is None


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("git checkout -b y; git push", "ask"),
        ("git checkout -b y\ngit push", "ask"),
        ("git switch -c y || git push", "ask"),
        ("git switch topic; git push origin HEAD", "ask"),
        ("cd {wt}; git push", "ask"),
        ("cd {wt} || exit 1; git push", "ask"),
        ("git checkout -b y && git push", None),
        ("git add .; git switch -c y && git push", None),
        ("git checkout -b y 2>/dev/null || git checkout topic && git push", None),
        ("cd {wt} && git push", None),
        ("git checkout -b y; git push origin y", None),
        ("cd {wt}; git push origin feat/z", None),
    ],
)
def test_2_only_and_proves_the_change_on_the_default_branch(repo, command, expected):
    assert ask(repo, paths(repo, command), cwd=repo.parent / "main") == expected


@pytest.mark.parametrize(
    "command",
    [
        "git switch topic; git push",
        "git checkout topic\ngit push",
        "cd {wt}; git push",
        "cd {wt} || true; git push",
    ],
)
def test_2_both_places_being_work_branches_runs(repo, command):
    assert ask(repo, paths(repo, command)) is None


def test_2_from_the_main_folder_on_main(repo):
    main = repo.parent / "main"
    assert ask(repo, "git push", cwd=main) == "ask"
    assert ask(repo, paths(repo, "cd {wt} && git push"), cwd=main) is None


@pytest.mark.parametrize(
    "start",
    [
        'cd "$DIR" &&',
        "git checkout - &&",
        "git switch --detach &&",
        "git checkout $BRANCH &&",
        "cd nowhere &&",
    ],
)
def test_3_unresolved_folder_or_branch(repo, start):
    assert ask(repo, f"{start} git push origin feat/x") is None
    assert ask(repo, f"{start} git push origin main") == "ask"
    assert ask(repo, f"{start} git push") == "ask"
    assert ask(repo, f"{start} git push origin HEAD") == "ask"


@pytest.mark.parametrize(
    "path",
    [
        "~/.netrc",
        "~/_netrc",
        "~/.pypirc",
        "~/.git-credentials",
        "~/.aws/credentials",
        "~/.claude/.credentials.json",
        "~/.docker/config.json",
        "~/.npmrc",
        "$HOME/.npmrc",
        "%USERPROFILE%\\.npmrc",
        "$env:USERPROFILE\\.npmrc",
        "{outside}/.npmrc",
    ],
)
def test_4_secret_files_are_denied(repo, path):
    path = path.replace("{outside}", repo.parent.as_posix())
    assert ask(repo, f"cat {path}") == "deny"
    assert decision(repo, "Read", file_path=path) == "deny"


def test_4_project_npmrc_runs(repo):
    for path in [".npmrc", (repo / ".npmrc").as_posix(), "config/credentials", "app/config.json"]:
        assert ask(repo, f"cat {path}") is None
        assert decision(repo, "Read", file_path=path) is None
    # naming a secret file asks, as for .env; it is not denied
    assert ask(repo, "git add .docker/config.json") == ask(repo, "git add .env") == "ask"
    assert ask(repo, "grep -r .netrc docs") is None


@pytest.mark.parametrize(
    ("tool", "command"),
    [
        ("Bash", "echo $OPENROUTER_API_KEY"),
        ("Bash", 'echo "key: ${GH_TOKEN}"'),
        ("Bash", "printf '%s\\n' \"$DB_PASSWORD\""),
        ("Bash", "echo ${APP_SECRET:-none}"),
        ("Bash", "bash -c 'echo $AWS_SECRET_ACCESS_KEY'"),
        ("PowerShell", "$env:OPENROUTER_API_KEY"),
        ("PowerShell", '"$env:OPENROUTER_API_KEY"'),
        ("PowerShell", "Write-Output $env:openrouter_api_key"),
        ("PowerShell", "Write-Host $env:GH_TOKEN"),
    ],
)
def test_5_printing_a_secret_variable_is_denied(repo, tool, command):
    assert ask(repo, command, tool) == "deny"


@pytest.mark.parametrize(
    "command",
    [
        "echo ${OPENROUTER_API_KEY:+sim}",
        "echo ${#OPENROUTER_API_KEY}",
        'printf %s "$GH_TOKEN" | gh auth login --with-token',
        "echo $CACHE_KEY",
        "echo $TOKENIZER",
        "echo '$GH_TOKEN'",
        "echo \\$GH_TOKEN",
        'x=$(echo "$GH_TOKEN")',
        'curl -H "Authorization: Bearer $($env:API_TOKEN)" http://localhost/a',
    ],
)
def test_5_other_uses_of_the_variable_are_not_denied(repo, command):
    assert ask(repo, command) != "deny"


@pytest.mark.parametrize(
    "command",
    [
        "wrangler deploy",
        "npx wrangler deploy",
        "wrangler pages deploy dist",
        "wrangler secret put KEY",
        "wrangler d1 migrations apply db --remote",
        "railway up",
        "npx @railway/cli up",
        "supabase db push",
        "npx supabase functions deploy f",
        "supabase db reset --linked",
        "prisma migrate deploy",
        "npx prisma migrate deploy",
        "aws s3 rm s3://b/x --recursive",
        "aws --profile p s3 sync dist s3://b",
        "aws cloudformation deploy --stack-name s",
        "aws lambda update-function-code --function-name f",
        "aws ec2 terminate-instances --instance-ids i",
        "az webapp deploy --name a",
        "az group delete -n g",
        "heroku apps:destroy a",
        "heroku config:set A=1",
        "eas submit",
        "npx eas-cli update",
        "pulumi up",
        "cdk deploy",
        "npx aws-cdk destroy",
        "serverless deploy",
        "npx serverless remove",
    ],
)
def test_6_deploys_ask(repo, command):
    assert ask(repo, command) == "ask"


@pytest.mark.parametrize(
    "command",
    [
        "wrangler deploy --dry-run",
        "npx wrangler deploy --dry-run",
        "wrangler dev",
        "wrangler d1 execute db --command x",
        "railway logs",
        "supabase db reset",
        "supabase db push --local",
        "supabase db push --dry-run",
        "prisma migrate dev",
        "aws s3 ls",
        "aws s3 cp s3://b/x .",
        "aws s3 sync s3://b dist",
        "aws ec2 describe-instances",
        "aws eks update-kubeconfig --name c",
        "aws lambda get-function --function-name f",
        "az webapp list",
        "az group show -n g",
        "az login",
        "heroku logs --tail",
        "heroku config",
        "eas build:list",
        "pulumi preview",
        "cdk diff",
        "serverless offline",
        "aws s3 rm s3://b/x --dryrun",
    ],
)
def test_6_local_simulated_and_reads_gain_no_deploy_prompt(repo, command):
    from aifw.shell import analyze

    assert not [r for r in analyze(command)["requests"] if r["kind"] == "deploy"]


@pytest.mark.parametrize(
    "command",
    [
        "ls # a\\\ngit push origin main",
        "# it's a note\\\ngit push origin main",
        "git \\\npush origin main",
        'echo "a # b" \\\n; git push origin main',
        "echo a#b \\\n; git push origin main",
    ],
)
def test_7_backslash_at_the_end_of_a_comment_does_not_join(repo, command):
    assert ask(repo, command) == "ask"


def test_7_the_same_joining_serves_the_reference_reader():
    from aifw.shell import simple_commands

    assert [n for n, _ in simple_commands("ls # a\\\ngh pr create")] == ["ls", "gh"]
    assert [n for n, _ in simple_commands("ls a\\\ngh pr create")] == ["ls"]
