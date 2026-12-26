"""O hook nega a ação, não a menção: destino de escrita, chamada de aprovação, revisor (ADR-0096)."""

import warnings

import pytest

from aifw.shell import analyze
from test_reviewer_guardrails import decide
from test_workflows import init

CONTROL_PASS = (
    # SCN-HOOK-CONTROL-MENTIONS
    "for f in change.yaml tasks.yaml; do cat .aifw/changes/archive/x/$f; done > out.txt",
    "cp .claude/settings.json backup.json",
    "sed -i 's/a/evidence\\/validation.json/' docs/x.md",
    "printf 'cita .claude/settings.json' > notes.md",
    "grep -rl x . --exclude-dir=.git | xargs sed -i s/a/b/",
    "sed -i -e s/change.yaml/x/ docs/x.md",
    "sed -i --expression=s/approval.md/x/ docs/x.md",
    "Copy-Item .claude/settings.json backup.json",
    "Copy-Item -Destination backup.json -Path .claude/settings.json",
    "cp -t backup .claude/settings.json",
    "cp .aifw/changes/active/x/change.yaml /tmp/scratch/",
    "f=.claude/settings.json; cat $f > out.txt",
    "cat .claude/settings.json | tee out.json",
    "grep -rn 'a|b' . --exclude-dir=.git; echo x > out.txt",
    "grep -l approval.md docs | xargs sed -i s/a/b/",
    "find . -not -path './.git/*' -name '*.py' | xargs sed -i s/a/b/",
)
CONTROL_DENY = (
    # SCN-HOOK-CONTROL-MENTIONS, o segundo grupo, e SCN-HOOK-CONTROL-REAL-WRITES
    "for f in change.yaml; do echo x > .aifw/changes/active/x/$f; done",
    "f=.claude/settings.json; echo x > $f",
    "f=.claude/settings.json; echo x > ${f}",
    'D=.claude; f=$D/settings.json; echo x > "$f"',
    'D=.claude; f=settings.json; echo x > "$D/$f"',
    "$f = '.claude/settings.json'; Set-Content $f x",
    '$f = ".claude/settings.json"; echo x > $f',
    "ls .claude/settings* | while read f; do echo x > $f; done",
    'ls .aifw/runs/* | while read -r f; do rm "$f"; done',
    "Get-ChildItem .aifw/runs | Remove-Item",
    "cp backup.json .claude/settings.json",
    "mv .claude/settings.json x.json",
    "ls .aifw/runs/* | xargs rm",
    "find . -name change.yaml | xargs rm",
    "rm .aifw/changes/active/x/evidence/validation.json",
    "cp -t .claude/settings.d a",
    "cp /tmp/settings.json .claude/",
    "cd .claude && cp /tmp/settings.json .",
    "cp /tmp/change.yaml .aifw/changes/active/x/",
    "mv /tmp/settings.json .claude/",
    "cp --target-directory=.aifw/changes/active/x /tmp/approval.md",
    "Copy-Item -Destination .claude/settings.json backup.json",
    "Copy-Item backup.json .claude/settings.json -Force",
    "sed -i -e s/a/b/ .claude/settings.json",
    "sed --expression=s/a/b/ -i .claude/settings.json",
    "sed -Ei s/a/b/ .claude/settings.json",
    "ln -s x .claude/settings.json",
    "cat > .aifw/runs/x <<EOF\nx\nEOF",
    "echo x >> .claude/settings.json",
    "echo $(rm .claude/settings.json) > a",
    "x=1 && rm $(echo .claude/settings.json)",
    "touch -- .claude/settings.json",
)
APPROVAL_PASS = (
    # SCN-HOOK-APPROVAL-MENTIONS
    "python - <<'EOF'\nimport pathlib\ns = \"aifw spec approve; record_chat_approval( UserPromptSubmit\"\n"
    "pathlib.Path('docs/a.md').write_text(s)\nEOF",
    'python -c "import time; t = time.time(); import aifw.hooks; print(time.time() - t)"',
    'python -c "# aifw: approve_change(x)"',
    'python -c "from aifw.specs import approve_change"',
    'python -c "import aifw; approve_change("',
    'node -e "aifw.approve_change(1)"',
)
APPROVAL_DENY = (
    "python -c \"import aifw; aifw.specs.approve_change('.', 'x')\"",
    "python - <<'EOF'\nfrom aifw.hook_session import record_chat_approval\nrecord_chat_approval(1)\nEOF",
    'python -c "from aifw.impasse import apply_human_decision as f; import aifw; apply_human_decision(1)"',
    "echo '{}' | aifw-hook",
    "aifw spec approve mudanca",
)


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    root = tmp_path_factory.mktemp("p")
    init(root)
    (root / ".claude").mkdir(exist_ok=True)
    (root / ".aifw/changes/active/x").mkdir(parents=True, exist_ok=True)
    return root


def decision(root, command, agent=None):
    out = decide(root, "Bash", dict(command=command.replace("{", "{{").replace("}", "}}")), agent)
    return out and (out["permissionDecision"], out["permissionDecisionReason"])


@pytest.mark.parametrize("command", CONTROL_PASS)
def test_naming_the_core_without_writing_it_passes(project, command):
    out = decision(project, command)
    assert out is None or ("control file" not in out[1] and "núcleo fixo" not in out[1])


@pytest.mark.parametrize("command", CONTROL_DENY)
def test_writing_the_core_is_denied(project, command):
    level, reason = decision(project, command)
    assert level == "deny" and "núcleo fixo" in reason


# SCN-HOOK-APPROVAL-MENTIONS
@pytest.mark.parametrize("command", APPROVAL_PASS)
def test_naming_an_approval_is_not_one(command):
    assert not analyze(command)["approval"]


@pytest.mark.parametrize("command", APPROVAL_DENY)
def test_calling_an_approval_is_one(command):
    assert analyze(command)["approval"]


@pytest.mark.parametrize("code", ("aifw '\\d'; (" * 2, "aifw = " + "(" * 100000, "aifw\\0 = '\\d'", "\0aifw"))
def test_code_that_does_not_compile_is_quiet(code):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert not analyze(f"python - <<'EOF'\n{code}\nEOF")["approval"]


TEMP_PASS = (
    # SCN-SUBAGENTS-REVIEWER-TEMP e SCN-HOOK-REVIEWER-TEMP-GUIDE
    "git diff > {temp}/code.diff",
    "mkdir -p {temp}/probe",
    "cd {temp} && echo x > a.txt",
    "cd {temp} && git init",
    "cd {temp} && git commit -m x",
    "git -C {temp} commit -m x",
    "git fetch origin",
    "python -c \"print('requests')\"",
    "cat > /tmp/pkg.md <<EOF\nx\nEOF",
    "D={temp}; echo x > $D/a.txt",
    "D=$(mktemp -d); echo x > $D/a.txt",
    "cp notes.txt {temp}/copy.txt",
    "rm -rf {temp}/probe",
    "git diff | Out-File {temp}/code.diff",
    "(cd {temp} && touch a)",
    "python -c \"open('a', 'w').write('x')\"",
)
TEMP_DENY = (
    "cd {temp}; cd - && echo x > notes.txt",
    "git diff > code.diff",
    "sed -i s/a/b/ python/aifw/claude.py",
    "echo x > notes.txt",
    "(cd {temp} && touch a); echo x > notes.txt",
    "cd {temp} || echo x > notes.txt",
    "f=notes.txt; echo x > $f",
    "for f in a b; do touch $f; done",
    "D={temp}; cp $D/a notes.txt",
    "git -C . commit -m x",
    "cd {temp} && git push origin main",
    "cd {temp} && pip install x",
    "gh pr merge 1",
    "bash -c 'git commit -m x'",
    "echo x > {temp}/a; y=$(rm notes.txt)",
    "rm -rf {root}",
)


@pytest.mark.parametrize("command", TEMP_PASS)
def test_reviewer_works_outside_the_project(project, tmp_path, command):
    out = decision(project, command.replace("{temp}", tmp_path.as_posix()), "aifw-adversary")
    assert out is None or out[0] != "deny", out


@pytest.mark.parametrize("command", TEMP_DENY)
def test_reviewer_does_not_write_the_project(project, tmp_path, command):
    command = command.replace("{temp}", tmp_path.as_posix()).replace("{root}", project.as_posix())
    level, reason = decision(project, command, "aifw-adversary")
    assert level == "deny" and reason.startswith("AIFW: ")


# SCN-HOOK-REVIEWER-TEMP-GUIDE
def test_reviewer_denial_says_where_to_write(project):
    assert "outside the project" in decision(project, "echo x > notes.txt", "aifw-qa")[1]
