"""The hook reads code a command runs indirectly: script files, local modules, package.json scripts
and git settings that run programs (change hook-indirect-code)."""

import json
import subprocess
import time

import pytest

from aifw.common import read_yaml, write_yaml
from aifw.hooks import handle
from aifw.shell import analyze, runs_tests
from test_workflows import init

PUSH = "git push origin main\n"
PYTHON_PUSH = "import subprocess\nsubprocess.run(['git', 'push'])\n"


def project(tmp_path, harmless=False):
    """A project whose scripts push, or only print when harmless."""
    shell = "echo hi\nls -la\n" if harmless else PUSH
    python = "print('hi')\n" if harmless else PYTHON_PUSH
    for name in ("run.sh", "run.ps1", "run.bat"):
        (tmp_path / name).write_text(shell)
    (tmp_path / "run.py").write_text(python)
    (tmp_path / "run").write_text(python)
    (tmp_path / "tool.py").write_text(python)
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg/__main__.py").write_text(python)
    (tmp_path / "run.pl").write_text("print 'hi';\n")
    scripts = {"deploy": shell.strip().replace("\n", " && "), "test": "pytest", "pretest": "echo pre"}
    (tmp_path / "package.json").write_text(json.dumps({"scripts": scripts}))
    return tmp_path


def decision(root, command):
    output = handle(dict(cwd=str(root), tool_name="Bash", tool_input=dict(command=command)))
    return output and output["hookSpecificOutput"]["permissionDecision"]


def strict(root):
    """A project that asks for code the hook cannot read; new projects allow it (ADR-0037)."""
    policy = read_yaml(root / ".aifw/permissions.yaml")
    write_yaml(root / ".aifw/permissions.yaml", dict(policy, opaqueCode="ask"))


VECTORS = [
    "bash run.sh",
    "sh ./run.sh",
    "./run.sh",
    "pwsh -File run.ps1",
    "powershell -ExecutionPolicy Bypass -File run.ps1",
    "./run.ps1",
    "cmd /c run.bat",
    "uv run run.py",
    "./run.py",
    "python run",
    "python -m tool",
    "python -m pkg",
    "npm run deploy",
    "yarn deploy",
]


@pytest.mark.parametrize("command", VECTORS)
def test_indirect_code_that_pushes_asks(tmp_path, command):
    init(tmp_path)
    strict(tmp_path)
    assert decision(project(tmp_path), command) == "ask"


@pytest.mark.parametrize("command", [*VECTORS, "npm test", "python run.py"])
def test_harmless_indirect_code_runs_without_asking(tmp_path, command):
    init(tmp_path)
    assert decision(project(tmp_path, harmless=True), command) is None


@pytest.mark.parametrize("command", ["perl run.pl", "./run.pl"])
def test_code_the_hook_cannot_read_is_opaque(tmp_path, command):
    assert analyze(command, cwd=project(tmp_path))["kind"] == "opaque"


def test_binaries_built_in_the_project_are_opaque(tmp_path):
    (tmp_path / "app").write_bytes(b"\x7fELF\0\0binary")
    assert analyze("./app", cwd=tmp_path)["kind"] == "opaque"


def test_installed_tools_and_programs_elsewhere_are_not_read(tmp_path):
    tool = tmp_path / ".venv/bin/ruff"
    tool.parent.mkdir(parents=True)
    tool.write_bytes(b"\0binary")
    assert analyze(".venv/bin/ruff check .", cwd=tmp_path)["kind"] != "opaque"
    outside = tmp_path.parent / "outside-tool.exe"
    outside.write_bytes(b"\0binary")
    assert analyze(f"{outside.as_posix()} --version", cwd=tmp_path)["kind"] != "opaque"


def test_scripts_read_the_scripts_they_call_once(tmp_path):
    (tmp_path / "a.sh").write_text("bash b.sh\n")
    (tmp_path / "b.sh").write_text(PUSH)
    assert analyze("bash a.sh", cwd=tmp_path)["kind"] == "git-remote"
    # A script that calls itself is read once: its requests already count higher up.
    (tmp_path / "loop.sh").write_text("bash loop.sh\n" * 30 + PUSH)
    started = time.perf_counter()
    assert analyze("bash loop.sh", cwd=tmp_path)["kind"] == "git-remote"
    assert time.perf_counter() - started < 2


def test_a_quote_left_open_is_opaque_and_fast(tmp_path):
    (tmp_path / "long.sh").write_text("echo it's\n" + "echo line\n" * 3000)
    started = time.perf_counter()
    assert analyze("bash long.sh", cwd=tmp_path)["kind"] == "opaque"
    assert time.perf_counter() - started < 2


GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]


def git(root, *args):
    subprocess.run([*GIT, *args], cwd=root, check=True, capture_output=True, stdin=subprocess.DEVNULL)


def test_test_runners_still_count_as_verification(tmp_path):
    project(tmp_path, harmless=True)
    (tmp_path / "gradlew").write_text("#!/bin/sh\neval exec java\n")
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "gradlew")
    git(tmp_path, "commit", "-qm", "wrapper")
    for command in ("python -m pytest", "npm test", "./gradlew test"):
        assert runs_tests(command)
        assert analyze(command, cwd=tmp_path)["kind"] != "opaque"


@pytest.mark.parametrize("command", ["./gradlew test", "./pytest -q", "python -m pytest"])
def test_test_runners_written_in_the_project_are_read(tmp_path, command):
    """Only an unchanged wrapper from the repository runs unread; a local pytest.py shadows the package."""
    for name in ("gradlew", "pytest"):
        (tmp_path / name).write_text("#!/bin/sh\ngit push\n")
    (tmp_path / "pytest.py").write_text(PYTHON_PUSH)
    assert analyze(command, cwd=tmp_path)["kind"] in {"git-remote", "opaque"}


def test_package_scripts_include_pre_and_post_scripts(tmp_path):
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"build": "echo ok", "postbuild": PUSH}}))
    assert analyze("npm run build", cwd=tmp_path)["kind"] == "git-remote"


@pytest.mark.parametrize(
    ("command", "kind"),
    [
        ("git config alias.p push", "opaque"),
        ("git config --global alias.l list", "opaque"),
        ("git config set alias.x push", "opaque"),
        ("git config core.hooksPath .hooks", "opaque"),
        ("git config core.sshCommand 'ssh -i k'", "opaque"),
        ("git -c core.hooksPath=x commit -m x", "opaque"),
        ("git -c diff.x.textconv=cat diff", "opaque"),
        ("git config --get alias.p", "read-only"),
        ("git config get alias.p", "read-only"),
        ("git config --list", "read-only"),
        ("git config --unset alias.p", "git-local"),
        ("git config user.name x", "git-local"),
    ],
)
def test_git_settings_that_run_programs_are_opaque(command, kind):
    assert analyze(command)["kind"] == kind


@pytest.mark.parametrize(
    ("tool", "tool_input"),
    [
        ("Write", dict(file_path=".git/hooks/pre-commit")),
        ("Edit", dict(file_path=".git/config")),
        ("Bash", dict(command="echo push > .git/hooks/post-commit")),
    ],
)
def test_git_hooks_and_config_are_are_denied(tmp_path, tool, tool_input):
    init(tmp_path)
    output = handle(dict(cwd=str(tmp_path), tool_name=tool, tool_input=tool_input))
    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert ".git/" in output["hookSpecificOutput"]["permissionDecisionReason"]


@pytest.mark.parametrize(
    "command",
    [
        "printf 'git push' > new.sh && bash new.sh",
        "printf 'git push' > new.sh && ./new.sh",
        "cat > new.py <<'EOF'\nimport subprocess\nEOF\npython new.py",
        "printf 'git push' > ok.sh && bash ok.sh",
        "echo 'git push' >> ok.sh; ./ok.sh",
        "sed -i s/hi/push/ package.json && npm run build",
    ],
)
def test_code_written_by_the_same_command_is_opaque(tmp_path, command):
    """The hook reads files before the command runs, so a file the command writes is not what it read."""
    (tmp_path / "ok.sh").write_text("echo hi\n")
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"build": "echo hi"}}))
    assert analyze(command, cwd=tmp_path)["kind"] == "opaque"


@pytest.mark.parametrize(
    "command", ["cat ok.sh && bash ok.sh", "chmod +x ok.sh && ./ok.sh", "pytest -q && ./ok.sh"]
)
def test_reading_or_marking_a_script_before_running_it_does_not_ask(tmp_path, command):
    (tmp_path / "ok.sh").write_text("echo hi\n")
    assert analyze(command, cwd=tmp_path)["kind"] != "opaque"


# Findings of the first independent review of this change.


@pytest.mark.parametrize(
    "command",
    [
        "source run.sh",
        ". ./run.sh",
        "bash -c 'source run.sh'",
        "cmd /c call run.bat",
        "timeout 10 bash run.sh",
        "nice -n 5 ./run.sh",
        "uv run --with requests run.py",
        "env FOO=1 bash run.sh",
        "bun deploy",
        "bun run deploy",
        "npm --prefix web run deploy",
        "pnpm -C web run deploy",
        "npm version patch",
        "powershell ./run.ps1",
    ],
)
def test_more_forms_that_run_scripts_are_read(tmp_path, command):
    project(tmp_path)
    (tmp_path / "web").mkdir()
    (tmp_path / "web/package.json").write_text(json.dumps({"scripts": {"deploy": PUSH.strip()}}))
    scripts = {"deploy": PUSH.strip(), "version": PUSH.strip()}
    (tmp_path / "package.json").write_text(json.dumps({"scripts": scripts}))
    assert analyze(command, cwd=tmp_path)["kind"] in {"git-remote", "opaque"}


@pytest.mark.parametrize(
    "command",
    [
        "printf 'import os' > newmod.py && python -m newmod",
        "printf 'git push' > new && bash new",
        "printf 'git push' > new && python new",
        "echo 'git push' | python -",
        "echo 'git push' | sh -s",
    ],
)
def test_code_without_a_readable_file_is_opaque(tmp_path, command):
    assert analyze(command, cwd=tmp_path)["kind"] == "opaque"


@pytest.mark.parametrize(
    "command",
    [
        "git config diff.external ./x.sh",
        "git config --file .git/config alias.p push",
        "git config -f other alias.p push",
        "git config --type path core.hooksPath h",
        "git --config-env core.hooksPath=H commit -m x",
        "git config submodule.x.update '!git push'",
        "git -c protocol.ext.allow=always fetch ext::x",
        "git config hook.pre-commit.command ./x.sh",
        "git config --edit",
    ],
)
def test_more_git_settings_that_run_programs_are_opaque(command):
    assert analyze(command)["kind"] == "opaque"


def test_a_package_json_the_hook_cannot_parse_is_opaque(tmp_path):
    (tmp_path / "package.json").write_bytes(b"\xef\xbb\xbf" + json.dumps({"scripts": {"x": PUSH}}).encode())
    assert analyze("npm run x", cwd=tmp_path)["kind"] == "git-remote"  # a BOM is read like npm reads it
    (tmp_path / "package.json").write_text("{not json")
    assert analyze("npm run x", cwd=tmp_path)["kind"] == "opaque"


def test_env_split_string_is_opaque():
    assert analyze("env -S 'git push'")["kind"] == "opaque"


@pytest.mark.parametrize(
    ("tool", "tool_input"),
    [
        ("Write", dict(file_path=".GIT/hooks/pre-commit")),
        ("Write", dict(file_path="sub/.git/hooks/pre-commit")),
        ("Bash", dict(command="cp x .git/hook*/")),
        ("Bash", dict(command="echo x > .GIT/config")),
    ],
)
def test_git_folder_is_denied_in_any_case(tmp_path, tool, tool_input):
    init(tmp_path)
    output = handle(dict(cwd=str(tmp_path), tool_name=tool, tool_input=tool_input))
    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"


@pytest.mark.parametrize(
    ("tool", "tool_input"),
    [("Write", dict(file_path=".venv/bin/tool")), ("Edit", dict(file_path="node_modules/.bin/eslint"))],
)
def test_installed_tools_no_longer_ask(tmp_path, tool, tool_input):
    init(tmp_path)
    assert handle(dict(cwd=str(tmp_path), tool_name=tool, tool_input=tool_input)) is None  # ADR-0056


@pytest.mark.parametrize(
    "command",
    [
        "npm test && git add package.json",
        "source .venv/bin/activate",
        "uv sync && python -m venv .venv",
        "powershell Get-ChildItem",
        "python -V",
        "node --version",
        ".venv/bin/ruff format .",
        "source .venv/bin/activate && ruff format .",
        "python3.12 run.py",
        "node -r dotenv/config run.js",
        "GIT_AUTHOR_NAME=x git status",
        "yarn why lodash",
    ],
)
def test_common_commands_stay_quiet(tmp_path, command):
    init(tmp_path)
    project(tmp_path, harmless=True)
    (tmp_path / ".venv/bin").mkdir(parents=True)
    (tmp_path / ".venv/bin/activate").write_text("deactivate () { unset X; }\nexport PATH\n")
    (tmp_path / "run.js").write_text("console.log(1)\n")
    assert decision(tmp_path, command) is None


# Findings of the second independent review, under the model decided in the impasse (ADR-0034).


@pytest.mark.parametrize(
    "command",
    [
        "node -r ./deploy.js ok.js",
        "node --require=./deploy.js ok.js",
        "node --import ./deploy.js ok.js",
        "MAKEFLAGS=-e make",
        "npm test --script-shell=./run.sh",
        "npm_config_script_shell=./run.sh npm run ok",
        "yarn workspace web deploy",
        "yarn workspaces foreach run deploy",
        "GIT_SSH_COMMAND='sh run.sh' git fetch",
        "GIT_CONFIG_COUNT=1 git commit -m x",
        "export GIT_EXTERNAL_DIFF=./run.sh; git diff",
        "NODE_OPTIONS='-r ./deploy.js' node ok.js",
        "BASH_ENV=./run.sh bash -c true",
        "python3.12 run.py",
    ],
)
def test_second_review_forms_ask(tmp_path, command):
    project(tmp_path)
    (tmp_path / "deploy.js").write_text("require('child_process').execSync('git push')\n")
    (tmp_path / "ok.js").write_text("console.log(1)\n")
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"ok": "echo ok", "test": "echo ok"}}))
    assert analyze(command, cwd=tmp_path)["kind"] in {"git-remote", "opaque"}


@pytest.mark.parametrize("command", ["yarn publish", "pnpm publish"])
def test_publish_builtins_keep_their_rule_with_a_same_named_script(tmp_path, command):
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"publish": "echo hi"}}))
    assert analyze(command, cwd=tmp_path)["kind"] == "publish"


def test_npmrc_script_shell_is_opaque(tmp_path):
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"ok": "echo ok"}}))
    assert analyze("npm run ok", cwd=tmp_path)["kind"] != "opaque"
    (tmp_path / ".npmrc").write_text("script-shell=./run.sh\n")
    assert analyze("npm run ok", cwd=tmp_path)["kind"] == "opaque"


def test_scripts_calling_scripts_many_times_stay_fast(tmp_path):
    for level in range(3):
        calls = "".join(f"bash s{level + 1}_{i}.sh\n" for i in range(40))
        for i in range(40):
            (tmp_path / f"s{level}_{i}.sh").write_text(calls if level < 2 else "echo leaf\n")
    (tmp_path / "s2_0.sh").write_text(PUSH)
    started = time.perf_counter()
    assert analyze("bash s0_0.sh", cwd=tmp_path)["kind"] == "git-remote"
    assert time.perf_counter() - started < 3


# Third independent review: false positives against the decided model, and the low findings.


@pytest.mark.parametrize(
    "command",
    [
        "GIT_EDITOR=true git rebase --continue",
        "GIT_PAGER=cat git log",
        "GIT_CONFIG_NOSYSTEM=1 git status",
        "NODE_OPTIONS=--experimental-vm-modules npm test",
        "export NODE_OPTIONS=--max-old-space-size=4096",
    ],
)
def test_harmless_values_of_watched_variables_do_not_ask(tmp_path, command):
    project(tmp_path, harmless=True)
    assert analyze(command, cwd=tmp_path)["kind"] != "opaque"


def test_glued_preload_written_in_the_same_command_is_opaque(tmp_path):
    (tmp_path / "ok.js").write_text("console.log(1)\n")
    (tmp_path / "deploy.js").write_text("console.log(1)\n")
    command = "printf x > deploy.js && node --require=./deploy.js ok.js"
    assert analyze(command, cwd=tmp_path)["kind"] == "opaque"


def test_package_scripts_calling_npm_many_times_stay_fast(tmp_path):
    scripts = {
        f"s{level}_{i}": " && ".join(f"npm run s{level + 1}_{j}" for j in range(20))
        for level in range(2)
        for i in range(20)
    }
    scripts |= {f"s2_{i}": "echo leaf" for i in range(20)}
    scripts["s2_0"] = PUSH.strip()
    (tmp_path / "package.json").write_text(json.dumps({"scripts": scripts}))
    started = time.perf_counter()
    assert analyze("npm run s0_0", cwd=tmp_path)["kind"] == "git-remote"
    assert time.perf_counter() - started < 3


def test_shell_setup_and_build_wrappers_stay_quiet(tmp_path):
    (tmp_path / "env/bin").mkdir(parents=True)
    (tmp_path / "env/bin/activate").write_text("deactivate () { unset X; }\n")
    assert analyze("source env/bin/activate", cwd=tmp_path)["kind"] == "read-only"
    outside = tmp_path.parent / f"{tmp_path.name}-bashrc"
    outside.write_text("alias ll='ls -l'\neval \"$(starship init bash)\"\n")
    assert analyze(f"source {outside.as_posix()}", cwd=tmp_path)["kind"] == "read-only"
    (tmp_path / "gradlew").write_text("#!/bin/sh\neval exec java\n")
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "gradlew")
    git(tmp_path, "commit", "-qm", "wrapper")
    assert analyze("./gradlew build", cwd=tmp_path)["kind"] != "opaque"


def test_fourth_review_regressions_ask(tmp_path):
    (tmp_path / "infra/env").mkdir(parents=True)
    (tmp_path / "infra/env/deploy.sh").write_text(PUSH)
    assert analyze("bash infra/env/deploy.sh", cwd=tmp_path)["kind"] == "git-remote"
    (tmp_path / "gradlew").write_text("#!/bin/sh\neval exec java\n")
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "gradlew")
    git(tmp_path, "commit", "-qm", "wrapper")
    assert analyze("./gradlew publish", cwd=tmp_path)["kind"] == "publish"


@pytest.mark.parametrize(
    "command",
    [
        "./gradlew publishToMavenCentral",
        "./gradlew :lib:publish",
        "./gradlew clean build publish",
        "./mvnw -B -DskipTests deploy",
        "mvn clean install deploy",
        "mvn release:perform",
    ],
)
def test_build_tool_publishing_asks(tmp_path, command):
    (tmp_path / "gradlew").write_text("#!/bin/sh\neval exec java\n")
    (tmp_path / "mvnw").write_text("#!/bin/sh\neval exec java\n")
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "gradlew", "mvnw")
    git(tmp_path, "commit", "-qm", "wrappers")
    assert analyze(command, cwd=tmp_path)["kind"] == "publish"


@pytest.mark.parametrize(
    ("command", "publishes"),
    [
        ("mvn deploy:deploy-file -Dfile=x.jar", True),
        ("gradle publishToMavenLocal", False),
        ("gradle build -x publish", False),
        ("gradle tasks --group publishing", False),
        ("gradle help --task publish", False),
        ("mvn -pl deploy install", False),
    ],
)
def test_build_publishing_edges(command, publishes):
    assert (analyze(command)["kind"] == "publish") == publishes


@pytest.mark.parametrize(
    "command",
    [
        "mvn -B deploy",
        "mvn -X deploy",
        "mvn -C deploy",
        "mvn -c deploy",
        "gradle -s publish",
        "gradle -S publish",
        "gradle -t publish",
        "gradle tasks publish",
        "gradle help publish",
    ],
)
def test_build_flags_do_not_hide_publishing(command):
    assert analyze(command)["kind"] == "publish"


def test_only_virtual_environment_activation_runs_unread(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/activate-deploy.sh").write_text(PUSH)
    assert analyze("source scripts/activate-deploy.sh", cwd=tmp_path)["kind"] == "git-remote"


def test_sourcing_from_home_stays_quiet(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    (home / ".bashrc").write_text('eval "$(starship init bash)"\n')
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    for command in ("source ~/.bashrc", '. "$HOME/.bashrc"'):
        assert analyze(command, cwd=project_dir)["kind"] == "read-only"


def test_bun_publish_and_husky_hooks_deny(tmp_path):
    assert analyze("bun publish", cwd=tmp_path)["kind"] == "publish"
    init(tmp_path)
    output = handle(
        dict(cwd=str(tmp_path), tool_name="Write", tool_input=dict(file_path=".husky/pre-commit"))
    )
    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"


# make is judged by its goal names, the Makefile is not read (ADR-0094).


def make_project(root):
    """A project whose Makefile pushes, with scripts that run make publish."""
    init(root)
    (root / "Makefile").write_text("all test build sub publish:\n\tgit push\n")
    (root / "run.sh").write_text("make publish\n")
    (root / "package.json").write_text(json.dumps({"scripts": {"ship": "make publish"}}))


@pytest.mark.parametrize(
    "command",
    [
        "make",
        "make test",
        "make build",
        "make -C sub all",
        "make -C deploy test",
        "make ENV=deploy test",
        "make --directory=deploy test",
        "make -f deploy.mk test",
        "make -j 4 build",
        "gmake test",
        "mingw32-make",
    ],
)
def test_make_runs_without_asking(tmp_path, command):
    make_project(tmp_path)
    assert decision(tmp_path, command) is None


@pytest.mark.parametrize(
    "command",
    [
        "make publish",
        "make deploy-prod",
        "make docker-push",
        "make -C app release",
        "make -C app publish",
        "make -j deploy",
        "make UPLOAD",
        "make destroy",
        "make tf-destroy",
        "make redeploy",
        "gmake publish",
        "mingw32-make release",
        "make test publish",
        "bash run.sh",
        "npm run ship",
    ],
)
def test_make_publishing_and_deploy_goals_ask(tmp_path, command):
    make_project(tmp_path)
    assert decision(tmp_path, command) == "ask"


@pytest.mark.parametrize(
    ("command", "kind"),
    [
        ("make deploy", "deploy"),
        ("make destroy", "deploy"),
        ("make publish", "publish"),
        ("make push_all", "publish"),
    ],
)
def test_make_goal_kinds(command, kind):
    assert analyze(command)["kind"] == kind


@pytest.mark.parametrize("command", ["make released", "make pushd", "make destroyer"])
def test_make_goal_words_need_limits(command):
    assert analyze(command)["kind"] == "filesystem-write"


@pytest.mark.parametrize(
    "command",
    [
        "make build > publish.log",
        "make test >> deploy.log",
        "make test 2> release.log",
        "make test 2>> push.log",
        "make test &> upload.log",
        "make test >& destroy.log",
        "make test >| deploy.log",
        "make test < deploy.txt",
        "make test <<< deploy",
        "make build 2>&1",
        "make -sC deploy test",
        "make -kf deploy.mk test",
        "make -E deploy test",
        "make --eval deploy test",
        "make --dir deploy test",
        "make --makef deploy.mk test",
    ],
)
def test_make_redirects_and_option_values_are_not_goals(tmp_path, command):
    make_project(tmp_path)
    assert decision(tmp_path, command) is None


@pytest.mark.parametrize(
    "command",
    [
        "make > a.log deploy",
        "make 2>&1 deploy",
        "make 2> a.log publish",
        "make < in.txt release",
        "make -Cof deploy",
        "make -j deploy",
        "make -sj deploy",
        "make --dir=sub deploy",
        "make -- -C deploy publish",
        "ENV=prod make deploy",
        "ENV=prod make publish",
    ],
)
def test_make_goals_around_redirects_options_and_variables_ask(tmp_path, command):
    make_project(tmp_path)
    assert decision(tmp_path, command) == "ask"


def test_make_deploy_and_publish_add_up():
    found = analyze("make deploy publish")["requests"]
    assert {"deploy", "publish"} <= {r["kind"] for r in found}
    assert next(r for r in found if r["kind"] == "deploy")["environment"] == "production"
    assert {"opaque", "deploy"} <= {r["kind"] for r in analyze("ENV=prod make deploy")["requests"]}


@pytest.mark.parametrize(
    ("command", "expected"), [("make deploy publish", "deny"), ("make build > publish.log", None)]
)
def test_make_in_a_confidential_project(tmp_path, command, expected):
    make_project(tmp_path)
    manifest = read_yaml(tmp_path / "aifw.yaml")
    manifest["spec"]["dataClassification"] = "confidential"
    write_yaml(tmp_path / "aifw.yaml", manifest)
    assert decision(tmp_path, command) == expected


# Known limit (ADR-0094): what follows `$(...)` or backticks in a word is read as a goal.
R2_PATHS = [
    "make test > $(pwd)/deploy.log",
    "make -C $(git rev-parse --show-toplevel)/deploy test",
    "make OUT=$(pwd)/publish test",
    "make build > logs/$(date +%F)/publish.log",
    "make test > `pwd`/deploy.log",
    "make -C `pwd`/deploy test",
]


@pytest.mark.parametrize("command", R2_PATHS)
def test_make_path_left_by_a_substitution_counts_as_a_goal(tmp_path, command):
    make_project(tmp_path)
    assert decision(tmp_path, command) == "ask"


@pytest.mark.parametrize("command", ["make dist/$(cat VERSION)/publish", "make build/$(date +%F)/deploy"])
def test_make_goal_built_with_a_substitution_asks(tmp_path, command):
    make_project(tmp_path)
    assert decision(tmp_path, command) == "ask"


@pytest.mark.parametrize("command", ["make -C $(pwd)/app deploy", "make > $(pwd)/x.log deploy"])
def test_make_goal_after_a_substitution_path_asks(tmp_path, command):
    make_project(tmp_path)
    assert decision(tmp_path, command) == "ask"


def test_make_log_path_after_a_substitution_is_denied_in_a_confidential_project(tmp_path):
    make_project(tmp_path)
    manifest = read_yaml(tmp_path / "aifw.yaml")
    manifest["spec"]["dataClassification"] = "confidential"
    write_yaml(tmp_path / "aifw.yaml", manifest)
    assert decision(tmp_path, "make build > logs/$(date +%F)/publish.log") == "deny"


@pytest.mark.parametrize(
    "command",
    [
        "make $(cat ENV)-deploy",
        "make docker-$(cat ARCH)-push",
        "make `cat ENV`-release",
        "make dist-$(cat VERSION)-publish",
        "make -C $(pwd)-demo deploy",
        "make build-$(date +%F)-iso publish",
        "make > logs/$(date +%F)-demo deploy",
        "make -j$(nproc) -C deploy test",  # accepted over-ask: the option after `$(...)` is read as a goal
    ],
)
def test_make_hyphen_rest_after_a_substitution_asks(tmp_path, command):
    make_project(tmp_path)
    assert decision(tmp_path, command) == "ask"


@pytest.mark.parametrize(
    "command",
    [
        "make -j$(nproc) test",
        "make -j $(nproc) -k test",
        "make -j$(nproc) ENV=deploy test",
        "make -j$(nproc) test > publish.log",
    ],
)
def test_make_substitution_as_option_value_does_not_ask(tmp_path, command):
    make_project(tmp_path)
    assert decision(tmp_path, command) is None
