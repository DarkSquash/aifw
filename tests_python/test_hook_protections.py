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
        ("git checkout -b y 2>/dev/null || git checkout topic && git push", "ask"),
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


# Round 1 of the independent review: each command it reported.
Y = "git checkout -b y && git add -A && git commit -m x"


@pytest.mark.parametrize(
    "command",
    [
        f"{Y}; git push",
        f"{Y}\ngit push",
        f"{Y} || git push",
        "if true; then git checkout -b y && git add .; fi; git push",
        "true || git checkout -b topic && git push",
        "git checkout main || git checkout topic && git push",
        "! git checkout -b y && git push",
        "(cd {wt} && ls) > log.txt && git push",
        "(cd {wt}) && git push",
        "git checkout -b y && true | git push; git push",
        "{{ git push; }} && git checkout -b y && echo ok",
        "echo $(git push) && git checkout -b y && echo ok",
    ],
)
def test_review_the_old_place_is_not_forgotten(repo, command):
    assert ask(repo, paths(repo, command), cwd=repo.parent / "main") == "ask"


@pytest.mark.parametrize(
    "command",
    [
        "(cd {main} && ls) > log.txt && git push",
        "{{ git push; }} && git checkout main",
        "git push; git checkout main",
        'cd "$(git rev-parse --show-toplevel)" && git push',
        'git checkout -b y && git commit -m "$(date)" && git push',
        "pushd {wt} && ls; popd; git push",
    ],
)
def test_review_work_branch_gains_no_prompt(repo, command):
    assert ask(repo, paths(repo, command)) is None


@pytest.mark.parametrize(
    "command", ["git checkout main 2>err.txt && git push", "git checkout --conflict diff3 main && git push"]
)
def test_review_checkout_options(repo, command):
    assert ask(repo, command) == "ask"


@pytest.mark.parametrize(
    ("tool", "command"),
    [
        ("PowerShell", 'Write-Host "x $($env:GH_TOKEN)"'),
        ("Bash", 'echo "x $(echo $GH_TOKEN)"'),
        ("PowerShell", '"key: $env:X_API_KEY"'),
        ("Bash", "# it's\necho $GITHUB_TOKEN\n# it's"),
        ("Bash", "(echo $GH_TOKEN)"),
        ("Bash", "echo $GH_TOKEN >&2"),
        ("Bash", "cat $USERPROFILE/.npmrc"),
        ("Bash", "cd ~ && cat .npmrc"),
        ("Bash", "cd $HOME && head .npmrc"),
    ],
)
def test_review_secrets_denied(repo, tool, command):
    assert ask(repo, command, tool) == "deny"


@pytest.mark.parametrize(
    "command",
    [
        'echo "Defina \\$OPENROUTER_API_KEY no .env"',
        "echo 'use $GH_TOKEN'; curl -H \"A: $GH_TOKEN\" http://localhost/a",
        "echo $X_API_KEY > /dev/null",
        "echo $X_API_KEY &>/dev/null",
        "Write-Host ([string]::IsNullOrEmpty($env:API_TOKEN))",
        'curl -H "Authorization: $($env:API_TOKEN)" http://localhost/a',
        'echo "$(curl -s -H "A: $GH_TOKEN" http://localhost/a)"',
        "cd sub && cat .npmrc",
    ],
)
def test_review_secrets_not_denied(repo, command):
    assert ask(repo, command) != "deny"


@pytest.mark.parametrize(
    "command",
    [
        "aws s3 cp --acl public-read a s3://b/a",
        'aws s3 sync --exclude "*.map" dist s3://b',
        "cat x | aws s3 cp - s3://b/x",
        "aws s3 cp a --sse AES256 s3://b/a",
        "wrangler versions deploy",
        "wrangler --env prod deploy",
        "wrangler r2 bucket delete b",
        "wrangler kv key put k v --remote",
        "wrangler d1 delete db",
    ],
)
def test_review_writes_ask(repo, command):
    assert ask(repo, command) == "ask"


@pytest.mark.parametrize(
    "command",
    [
        "sls error log.txt",
        "wrangler d1 execute mydb --file migrations/001-delete-old.sql",
        "wrangler tail api-deploy",
        "wrangler dev src/publish.ts",
        "wrangler dev src/deploy.ts",
        "npx wrangler publish --help",
        "wrangler kv key delete k",
        "wrangler secret list",
        "wrangler deployments list",
        "az repos pr create --title t",
        "az boards work-item create --title t",
        "az devops project create --name p",
        "az pipelines create --name p",
        "az deployment group what-if -g g",
        "az aks get-credentials -n c",
        "heroku local",
        "heroku local:run x",
        "heroku config:get A",
        "heroku git:remote -a x",
        "aws --endpoint-url http://localhost:4566 s3 rm s3://b/x",
        "aws --endpoint-url=http://127.0.0.1:4566 dynamodb put-item --table-name t",
        "aws s3 cp --acl private s3://b/x .",
        'aws s3 sync --exclude "*" s3://b dist',
        "aws sts get-caller-identity",
        "aws configure set region r",
        "serverless deploy list",
        "serverless invoke local -f f",
        "eas update:list",
        "supabase functions serve",
        "railway run npm start",
        "pulumi stack ls",
        "cdk synth",
    ],
)
def test_review_reads_and_local_gain_no_deploy_prompt(repo, command):
    from aifw.shell import analyze

    assert not [r for r in analyze(command)["requests"] if r["kind"] == "deploy"]


def test_review_validate_keeps_the_previous_secret_list(tmp_path):
    from aifw.secrets import scan

    for name in [".pypirc", ".docker/config.json", ".netrc", "a.pem"]:
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text("x", encoding="utf-8")
    git(tmp_path, "init", "-q")
    assert [f["path"] for f in scan(tmp_path)["findings"]] == ["a.pem"]


# Round 2 of the independent review.
@pytest.mark.parametrize(
    "command",
    [
        "wrangler triggers deploy",
        "wrangler --env-file x.vars deploy",
        "wrangler --name my-worker deploy",
        "wrangler --log-level debug deploy",
        "wrangler --var A:1 deploy",
        "aws --color off s3 rm s3://b/k",
    ],
)
def test_round2_deploys_ask(repo, command):
    assert ask(repo, command) == "ask"


@pytest.mark.parametrize(
    "command",
    [
        "wrangler dev src/deploy.ts",
        "wrangler tail api-deploy",
        "wrangler --name w deploy --dry-run",
        "aws s3 cp --request-payer requester s3://b/f .",
        "aws --color off s3 ls",
    ],
)
def test_round2_local_and_reads_run(repo, command):
    assert ask(repo, command) is None


@pytest.mark.parametrize(
    ("tool", "command"),
    [
        ("PowerShell", 'Write-Host "Key: $($env:OPENROUTER_API_KEY.Substring(0,8))"'),
        ("PowerShell", "Write-Host $($env:API_KEY.Trim())"),
        ("PowerShell", 'Write-Host "$($env:API_KEY[0])"'),
        ("PowerShell", '"$($env:API_KEY.ToString())"'),
        ("PowerShell", "Write-Host $env:API_KEY > out.txt"),
        ("PowerShell", 'ls "C:\\temp\\" ; Write-Host "Token: $env:GH_TOKEN"'),
        ("PowerShell", "if ($?) { Write-Host $env:API_KEY }"),
        ("Bash", 'git commit -m "fix `x`"; echo "$GH_TOKEN"'),
        ("Bash", "(echo $GH_TOKEN) 2>&1"),
        ("Bash", "(cd sub; echo $GH_TOKEN) 2>&1"),
        ("Bash", "(echo $GH_TOKEN) 2>/dev/null"),
        ("Bash", "{ echo x; echo $GH_TOKEN; }"),
        ("Bash", "true || { echo $GH_TOKEN; }"),
        ("Bash", 'MSG="a b" echo $GH_TOKEN'),
        ("Bash", "cd && cat .npmrc"),
        ("PowerShell", '"key: $env:GH_TOKEN" 2>$null'),
        ("PowerShell", "$env:GH_TOKEN 2>&1"),
        ("PowerShell", "& { Write-Host $env:GH_TOKEN } > f"),
        ("Bash", "(cd ~ && cat .npmrc)"),
    ],
)
def test_round2_secrets_denied(repo, tool, command):
    assert ask(repo, command, tool) == "deny"


@pytest.mark.parametrize(
    ("tool", "command"),
    [
        ("Bash", '{ echo x; curl -H "A: $GH_TOKEN" http://localhost/a; }'),
        ("Bash", 'true || { echo x; curl -H "A: $GH_TOKEN" http://localhost/a; }'),
        ("Bash", "{ echo $GH_TOKEN; } > f"),
        ("Bash", "(echo $GH_TOKEN) | wc -c"),
        ("Bash", 'echo "now: `date`" && curl -H "A: $GH_TOKEN" http://localhost/a'),
        ("PowerShell", 'Write-Host "Dir: C:\\temp\\" ; curl.exe -H "A: $env:GH_TOKEN" http://localhost/a'),
        (
            "PowerShell",
            '& "C:\\Program Files\\GitHub CLI\\gh.exe" api user -H "Authorization: token $env:GH_TOKEN"',
        ),
        ("PowerShell", '"$env:API_KEY" -ne ""'),
        ("PowerShell", '"len: $($env:API_KEY.Length)"'),
        ("PowerShell", "Write-Host $env:API_KEY.Length"),
        ("PowerShell", 'curl.exe http://localhost/a `\n -H "Authorization: $env:GH_TOKEN"'),
        ("PowerShell", "if ($env:API_KEY) { Write-Host ok }"),
        ("Bash", "cd ~ && grep .npmrc .gitignore"),
        ("Bash", "(cd ~ && ls); cat .npmrc"),
    ],
)
def test_round2_secrets_not_denied(repo, tool, command):
    assert ask(repo, command, tool) != "deny"


def test_round2_folder_from_a_cmdlet_is_unknown(repo):
    command = "Set-Location (Resolve-Path ..\\main); git push"
    assert ask(repo, command, "PowerShell") == "ask"
    assert ask(repo, "Set-Location (Resolve-Path ..\\main); git push origin feat/x", "PowerShell") is None


# The screen rule as a truth table: the answer is what the shell prints (checked in pwsh 7 and bash with a
# dummy variable). Inside PowerShell quotes and outside `$( )` only `$env:NAME` expands, the rest is text.
NAME = "$env:X_API_KEY"
PS_FORMS = {  # form: (text, shown outside quotes and in `$( )`)
    "name": (NAME, True),
    "length": (f"{NAME}.Length", False),
    "substring": (f"{NAME}.Substring(0,2)", True),
    "index": (f"{NAME}[0]", True),
    "emptiness": (f"([string]::IsNullOrEmpty({NAME}))", False),
}
BASH_FORMS = {
    "name": ("$X_API_KEY", True),
    "length": ("${#X_API_KEY}", False),
    "substring": ("${X_API_KEY:0:2}", True),
    "dot": ("$X_API_KEY.Length", True),
    "emptiness": ("${X_API_KEY:+y}", False),
}


def screen_table():
    for printer in ["Write-Host ", "Write-Output ", "echo ", ""]:
        for text, shown in PS_FORMS.values():
            yield "PowerShell", f"{printer}{text}", shown
            if printer or not text.startswith("("):
                yield "PowerShell", f'{printer}"v: $({text})"', shown
            yield "PowerShell", f'{printer}"v: {text}"', True
            yield "PowerShell", f"{printer}'v: {text}'", False
    for printer in ["echo ", "printf '%s' "]:
        for text, shown in BASH_FORMS.values():
            yield "Bash", f"{printer}{text}", shown
            yield "Bash", f'{printer}"v: {text}"', shown
            yield "Bash", f'{printer}"v: $(echo {text})"', shown
            yield "Bash", f"{printer}'v: {text}'", False


@pytest.mark.parametrize(("tool", "command", "shown"), list(screen_table()))
def test_screen_truth_table(tool, command, shown):
    from aifw.shell import shows_secret

    assert shows_secret(command) is shown


@pytest.mark.parametrize(
    ("tool", "command"),
    [
        ("PowerShell", "if($?){Write-Host $env:X_API_KEY}"),
        ("PowerShell", "try{Write-Host $env:X_API_KEY}catch{}"),
        ("PowerShell", "if ($?) { ls } else{Write-Host $env:X_API_KEY}"),
        ("PowerShell", "1 | ForEach-Object{Write-Host $env:X_API_KEY}"),
        ("Bash", "{ bash -c 'echo $GH_TOKEN'; }"),
        ("PowerShell", "if ($true) { pwsh -Command 'Write-Host $env:GH_TOKEN' }"),
        ("Bash", "cd ~ && cat ./.npmrc"),
        ("PowerShell", "Set-Location ~; Get-Content .\\.npmrc"),
        ("PowerShell", "$env:X_API_KEY.Substring(0, [Math]::Min(8, 9))"),
        ("PowerShell", "Write-Host [string]::IsNullOrEmpty($env:X_API_KEY)"),
        ("PowerShell", "Write-Host $env:X_API_KEY -ne $null"),
    ],
)
def test_round3_secrets_denied(repo, tool, command):
    assert ask(repo, command, tool) == "deny"


@pytest.mark.parametrize(
    ("tool", "command"),
    [
        ("PowerShell", "($env:X_API_KEY).Length"),
        ("PowerShell", '($env:X_API_KEY) -ne ""'),
        ("PowerShell", "($env:X_API_KEY) -ne $null"),
        ("PowerShell", '$env:X_API_KEY.StartsWith("sk-")'),
        ("PowerShell", "Write-Host ($env:X_API_KEY).Length"),
        ("PowerShell", "if($env:X_API_KEY){Write-Host ok}"),
        ("PowerShell", "$h = @{ k = $env:X_API_KEY }"),
        ("Bash", 'echo "Set \\$env:API_KEY"'),
        ("Bash", 'grep -n ");" src/app.ts'),
        # round 4: the same shapes check that a variable exists, so no loose expression is read
        ("PowerShell", '"Key: " + $env:X_API_KEY'),
        ("PowerShell", '"{0}" -f $env:X_API_KEY'),
        ("PowerShell", '"X: " + [bool]$env:X_API_KEY'),
        ("PowerShell", '"set: " + !$env:API_KEY'),
        ("PowerShell", '"set: {0}" -f [bool]$env:API_KEY'),
        ("PowerShell", '"present: " + [string]::IsNullOrEmpty($env:X_API_KEY)'),
    ],
)
def test_round3_secrets_not_denied(repo, tool, command):
    assert ask(repo, command, tool) != "deny"


def test_round3_a_quoted_parenthesis_is_no_separator():
    from aifw.shell import segments

    assert segments('grep -n ");" src/app.ts') == [(["grep", "-n", ");", "src/app.ts"], "")]
    assert segments('grep ");" .env') == [(["grep", ");", ".env"], "")]
    assert [w for w, _ in segments("(cd x); git push")] == [["(", "cd", "x", ")"], ["git", "push"]]


def test_round4_an_escaped_quote_stays_in_the_string(repo):
    from aifw.shell import segments

    assert ask(repo, 'grep "a\\"); \\"b" .env') == "deny"
    assert [w[:2] for w, _ in segments('(cd "C:\\x\\"); git push origin main')] == [
        ["(", "cd"],
        ["git", "push"],
    ]


def test_round3_long_runs_stay_fast():
    """The two expressions of the screen rule that were quadratic on long runs of blanks."""
    import time

    from aifw.shell import ERROR_REDIRECT, POWERSHELL

    started = time.perf_counter()
    for text in ["a" + "\n" * 100_000 + "b", "Get-Date " + " " * 100_000 + "x"]:
        POWERSHELL.search(text)
        ERROR_REDIRECT.sub("", text)
    assert time.perf_counter() - started < 5


@pytest.mark.parametrize(
    "move",
    [
        "git branch -M main",
        "bash -c 'git checkout main'",
        "$(git checkout main)",
        "echo $(git checkout main)",
        "git symbolic-ref HEAD refs/heads/main",
        "git -C n/.. checkout main",
        'git commit -m "$(cat <<EOF\n$(git checkout main)\nEOF\n)"',
    ],
)
@pytest.mark.parametrize("detached", [False, True])
def test_refusal_1_a_command_not_understood_ends_the_trust_in_the_switch(repo, move, detached):
    main = repo.parent / "main"
    if detached:
        git(main, "checkout", "-q", "--detach")
    command = f"git checkout -b x && {move} && git push origin HEAD"
    assert ask(repo, command, cwd=main) == "ask"


@pytest.mark.parametrize(
    "command",
    [
        "git checkout -b y && git add . && git commit -m \"$(cat <<'EOF'\nfeat: it's (done)\nEOF\n)\" && git push",
        "git switch -c y && git status && echo ok && ls && git push -u origin HEAD",
        "git checkout -b y && git checkout -- notes.txt && git log --oneline && git push",
    ],
)
def test_refusal_1_understood_chains_still_run(repo, command):
    assert ask(repo, command, cwd=repo.parent / "main") is None


@pytest.mark.parametrize(
    "command",
    [
        "wrangler deploy --local",
        "wrangler pages deploy dist --local",
        "wrangler pages deploy dist --dry-run",
        "wrangler deploy --dry-run false",
        "wrangler deploy --dry-run=false",
        "npx wrangler deploy --help",
        "wrangler deploy -h",
        "wrangler deploy -- --dry-run",
        "heroku run -a prod -- ./x.sh --help",
        "supabase db push --dry-run false",
    ],
)
def test_refusal_2_deploys_ask(repo, command):
    assert ask(repo, command) == "ask"


def test_refusal_2_dry_run_true_runs(repo):
    assert ask(repo, "wrangler deploy --dry-run=true") is None


@pytest.mark.parametrize(
    "command",
    [
        'git -C "$WT" checkout -b x && git push',
        'git -C "$WT" checkout -b x && git push origin HEAD',
        'git -C "$WT" switch topic && git push',
        "git switch -c y && git switch -- main && git push",
        "git switch -c y && git switch --quiet -- main && git push origin HEAD",
        "git switch -c y && git checkout -qB main HEAD && git push",
        "git switch -c y && git checkout -fB main origin/main && git push",
        "git checkout -qbmain && git push",
        "git checkout -qb main && git push",
        "git switch -qc main && git push",
        "git switch -qC main && git push",
        "env -C {wt} git checkout -b x && git push origin HEAD",
        "uv run --directory {wt} git checkout -b x && git push origin HEAD",
        "GIT_WORK_TREE={wt} git checkout -b x && git push origin HEAD",
        "git checkout -b x && env -C {main} git push",
    ],
)
def test_review_2_switches_the_hook_misread_ask(repo, command):
    assert ask(repo, paths(repo, command), cwd=repo.parent / "main") == "ask"


@pytest.mark.parametrize(
    "command",
    [
        'git -C "$WT" checkout -b x && git push -u origin x',
        "git checkout -qb x && git push",
        "git switch -qc x && git push",
        "git checkout -b x && VAR=1 git commit -m x && git push",
        "git switch -- topic && git push",
    ],
)
def test_review_2_work_branches_still_run(repo, command):
    assert ask(repo, command, cwd=repo.parent / "main") is None
