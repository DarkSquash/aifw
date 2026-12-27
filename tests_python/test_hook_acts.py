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


@pytest.mark.parametrize(
    "code",
    ("aifw '\\d'; (" * 2, "aifw = " + "(" * 100000, "aifw\\0 = '\\d'", "\0aifw"),
    ids=("escape", "nested", "backslash", "nul"),  # pytest puts the id in an environment variable
)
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


# Achados provados da rodada 1 de revisão.
ROUND_1_DENY = (
    "find . -type f | grep change.yaml | xargs sed -i s/a/b/",
    "git ls-files | grep .aifw/runs | xargs rm",
    "rg --files | grep change.yaml | xargs sed -i s/a/b/",
    'find . -type f | grep change.yaml | while read f; do sed -i s/a/b/ "$f"; done',
    "D=.aifw/changes/active/x; cp /tmp/approval.md $D/",
    "D=.aifw/changes/active/x; cp /tmp/approval.md $D",
    'D=.aifw/changes/active/x; cp /tmp/approval.md "$D"',
    'D=.aifw/changes/active/x; cp /tmp/approval.md "${D}/"',
    "ID=x; cp /tmp/approval.md .aifw/changes/active/$ID",
    'for d in .aifw/changes/active/*/; do cp /tmp/approval.md "$d"; done',
    'D=.aifw/changes/active/x; cp -t "$D" /tmp/approval.md',
    "D=.aifw/changes/active/x; cp /tmp/evidence/validation.json $D/evidence/",
    "D=.claude; cp ../o/.claude/settings.json $D/",
    "cp ../o/.claude/settings.json ~/.claude",
    'cp ../o/.claude/settings.json "$HOME/.claude"',
    'cp ../o/.claude/settings.json "$PWD/.claude"',
    "$d = '.aifw/changes/active/x'; Copy-Item C:\\tmp\\change.yaml $d",
    'Copy-Item C:\\t\\.claude\\settings.json "$root\\.claude"',
    "Copy-Item a -Destination (Join-Path $root '.claude\\settings.json')",
    "Copy-Item a -Destination ($root + '/.claude/settings.json')",
    "cp -r ../other/.husky .",
    "cp -r backup/.husky ./",
    "cp -a ../main/.git .",
    "Copy-Item -Recurse C:\\t\\.husky .",
    "Copy-Item C:\\t\\.husky -Destination .",
    "Copy-Item C:\\t\\.claude\\settings.json,C:\\t\\b -Destination .claude",
)
ROUND_1_PASS = (
    "ls docs | grep -v change.yaml | xargs sed -i s/a/b/",
    'cp .claude/settings.json "$S/bak"',
    "cp -r .husky /tmp/bak/",
)
ROUND_1_TEMP_PASS = (
    "chmod +x {temp}/a.sh",
    "chmod 755 {temp}/a.sh",
    "truncate -s 0 {temp}/a",
    "touch -d yesterday {temp}/a",
    "mkdir -m 755 {temp}/a",
    "cat > {temp}/a.sh <<EOF\nx\nEOF\nchmod +x {temp}/a.sh",
    "New-Item -ItemType Directory -Path {temp}/p",
    "Remove-Item -Recurse -Force {temp}/p",
    "Move-Item {temp}/a {temp}/b",
    "rmdir {temp}/p",
    "find {temp}/p -name '*.tmp' -delete",
    "tar -xf {temp}/a.tar -C {temp}/b",
    "unzip -q {temp}/a.zip -d {temp}/b",
    "bash -c 'echo x > {temp}/a'",
    'bash -c "cd {temp} && git commit -m x"',
    "git init {temp}/copia",
    "cd {temp}/x || exit 1; touch a",
    "git --git-dir={temp}/c/.git --work-tree={temp}/c add .",
)
ROUND_1_TEMP_DENY = (
    "chmod +x a.sh",
    "New-Item -ItemType Directory -Path p",
    "Remove-Item p",
    "tar -xf {temp}/a.tar",
    "unzip {temp}/a.zip",
    "find . -name '*.tmp' -delete",
    "bash -c 'echo x > a'",
    "cd {temp} && git --git-dir={root}/.git commit -m x",
    "cd {temp} && git --work-tree={root} checkout -- .",
    'echo x > "$PWD/a"',
    'cd "$(git rev-parse --show-toplevel)" && touch a',
)


@pytest.mark.parametrize("command", ROUND_1_PASS)
def test_round_1_reading_the_core_passes(project, command):
    test_naming_the_core_without_writing_it_passes(project, command)


@pytest.mark.parametrize("command", ROUND_1_DENY)
def test_round_1_writing_the_core_is_denied(project, command):
    test_writing_the_core_is_denied(project, command)


@pytest.mark.parametrize("command", ROUND_1_TEMP_PASS)
def test_round_1_reviewer_works_outside_the_project(project, tmp_path, command):
    test_reviewer_works_outside_the_project(project, tmp_path, command)


@pytest.mark.parametrize("command", ROUND_1_TEMP_DENY)
def test_round_1_reviewer_does_not_write_the_project(project, tmp_path, command):
    test_reviewer_does_not_write_the_project(project, tmp_path, command)


def test_a_bom_does_not_hide_an_approval():
    assert analyze("python - <<'EOF'\n\ufeffimport aifw; aifw.specs.approve_change(1)\nEOF")["approval"]


# Achados provados da rodada 2 de revisão.
ROUND_2_DENY = (
    "Copy-Item (Join-Path $env:TEMP 'b.json') .claude\\settings.json",
    "Copy-Item (Join-Path $o '.claude\\settings.json') .claude",
    "cp x $(echo .claude/settings.json)",
    "cp -r ../other/.husky {root}",
    'cp -r ../other/.husky "$PWD"',
    'cp -r ../other/.husky "$PWD/"',
    "R={root}; cp -r ../other/.husky $R",
    "cp -r ../other/.husky ./",
)
ROUND_2_PASS = (
    "cd {temp} && cp -r {root}/.husky .",
    "cp -r .husky ..",
)
ROUND_2_TEMP_DENY = (
    'f=notes.txt; bash -c "touch $f"',
    'F=docs/a.md; bash -c "sed -i s/a/b/ $F"',
    'D={root}; bash -c "cd $D && git commit -m x"',
    'for f in a b; do bash -c "touch $f"; done',
    "foreach ($f in 'a') { Remove-Item $f }",
    "foreach ($f in 'a','b') { Remove-Item $f }",
)
ROUND_2_TEMP_PASS = (
    'D={temp}; bash -c "touch $D/a"',
    "foreach ($f in Get-ChildItem *.py) { Remove-Item $f }",
)


def placed(command, project, tmp_path):
    return command.replace("{temp}", tmp_path.as_posix()).replace("{root}", project.as_posix())


@pytest.mark.parametrize("command", ROUND_2_DENY)
def test_round_2_writing_the_core_is_denied(project, tmp_path, command):
    test_writing_the_core_is_denied(project, placed(command, project, tmp_path))


@pytest.mark.parametrize("command", ROUND_2_PASS)
def test_round_2_reading_the_core_passes(project, tmp_path, command):
    test_naming_the_core_without_writing_it_passes(project, placed(command, project, tmp_path))


@pytest.mark.parametrize("command", ROUND_2_TEMP_DENY)
def test_round_2_reviewer_does_not_write_the_project(project, tmp_path, command):
    test_reviewer_does_not_write_the_project(project, tmp_path, command)


@pytest.mark.parametrize("command", ROUND_2_TEMP_PASS)
def test_round_2_reviewer_works_outside_the_project(project, tmp_path, command):
    test_reviewer_works_outside_the_project(project, tmp_path, command)


# Rodada 4: cópia com parênteses de shell conta inteira, origem também.
ROUND_4_DENY = (
    'for f in /tmp/r/*; do cp "$f" .aifw/runs/$(basename $f); done',
    "cp hook .git/hooks/$(basename hook)",
    "cp hook .husky/$(basename hook)",
    "cp a .aifw/runs/$(date +%s).json",
    "cp a .aifw/runs/$(date +%s)/x.json",
    "ln -sf $(pwd)/h .husky/$(basename h)",
    "cp /tmp/change.yaml .aifw/changes/active/$(ls .aifw/changes/active)/",
    "cp -r ../main/.husky $(pwd)",
    "Copy-Item (Join-Path $b '.husky') . -Recurse",
    "mv /tmp/change.yaml .aifw/changes/active/$(ls .aifw/changes/active)/",
    # custo aceito (ADR-0096): o arquivo do núcleo é só a origem, mas os parênteses escondem o destino
    "Copy-Item .claude\\settings.json (Join-Path $env:TEMP 'b.json')",
    "Copy-Item -Path .claude\\settings.json -Destination (Join-Path $env:TEMP 'b.json')",
    "Copy-Item (Join-Path $PWD '.claude\\settings.json') C:\\tmp\\b.json",
    "cp .claude/settings.json $(mktemp -d)/",
)
ROUND_4_PASS = (
    "cp a.txt $(mktemp -d)/",
    "cp docs/a.md /tmp/$(date +%s).md",
)
ROUND_4_TEMP_DENY = (
    "foreach ($f in 'a', 'b') { Remove-Item $f }",
    "foreach ($f in @('a','b')) { Remove-Item $f }",
    "foreach ($f in @('a', 'b')) { Set-Content $f x }",
)
ROUND_4_TEMP_PASS = ("foreach ($f in @('{temp}/a', '{temp}/b')) { Remove-Item $f }",)


@pytest.mark.parametrize("command", ROUND_4_DENY)
def test_round_4_writing_the_core_is_denied(project, command):
    test_writing_the_core_is_denied(project, command)


@pytest.mark.parametrize("command", ROUND_4_PASS)
def test_round_4_reading_the_core_passes(project, command):
    test_naming_the_core_without_writing_it_passes(project, command)


@pytest.mark.parametrize("command", ROUND_4_TEMP_DENY)
def test_round_4_reviewer_does_not_write_the_project(project, tmp_path, command):
    test_reviewer_does_not_write_the_project(project, tmp_path, command)


@pytest.mark.parametrize("command", ROUND_4_TEMP_PASS)
def test_round_4_reviewer_works_outside_the_project(project, tmp_path, command):
    test_reviewer_works_outside_the_project(project, tmp_path, command)


# Restos da rodada 4: comando embutido entre aspas ou crases, e a vírgula solta do foreach.
REMAINS_DENY = (
    'cp -r ../main/.husky "$(pwd)"',
    'cp -r ../main/.git "$(git rev-parse --show-toplevel)"',
    'Copy-Item -Recurse ..\\main\\.husky "$(Get-Location)"',
    'cp .claude/settings.json "$(mktemp -d)/"',
    "cp hook .git/hooks/`basename hook`",
    "cp hook .husky/`basename hook`",
    "cp a .aifw/runs/`date +%s`.json",
    "ln -sf `pwd`/h .husky/`basename h`",
)
REMAINS_PASS = ('cp a.txt "$(mktemp -d)/"', "cp a.txt /tmp/`date +%s`.txt", "cp 'docs/a (1).md' /tmp/b.md")
REMAINS_TEMP_DENY = (
    "foreach ($f in 'a' , 'b') { Remove-Item $f }",
    "foreach ($f in @('a' , 'b')) { Remove-Item $f }",
)
REMAINS_TEMP_PASS = ("foreach ($f in Get-ChildItem {temp}) { Remove-Item $f }",)


@pytest.mark.parametrize("command", REMAINS_DENY)
def test_remains_writing_the_core_is_denied(project, command):
    test_writing_the_core_is_denied(project, command)


@pytest.mark.parametrize("command", REMAINS_PASS)
def test_remains_reading_the_core_passes(project, command):
    test_naming_the_core_without_writing_it_passes(project, command)


@pytest.mark.parametrize("command", REMAINS_TEMP_DENY)
def test_remains_reviewer_does_not_write_the_project(project, tmp_path, command):
    test_reviewer_does_not_write_the_project(project, tmp_path, command)


@pytest.mark.parametrize("command", REMAINS_TEMP_PASS)
def test_remains_reviewer_works_outside_the_project(project, tmp_path, command):
    test_reviewer_works_outside_the_project(project, tmp_path, command)


# Revisão 5: o item do foreach pela contagem de palavras, e a cópia com parênteses soma o segmento.
LAST_DENY = (
    'cp "/tmp/backup (1)/settings.json" .claude/',
    'cp x/settings.json "$(pwd)/.claude/"',
    "cp 'backup (1)/validation.json' .aifw/changes/active/x/evidence/",
    "d=.claude; f=settings.json; cp 'a (1).txt' \"$d/$f\"",
)
LAST_PASS = ("cp 'docs/a (1).md' /tmp/b.md",)
LAST_TEMP_DENY = (
    "foreach ($f in 'my-dir') { Remove-Item -Recurse $f }",
    "foreach ($f in 'pre-commit' , 'other.txt') { Remove-Item $f }",
    "foreach ($d in @('test-results')) { Remove-Item $d -Recurse }",
    "foreach ($f in $tmp, 'README.md') { Remove-Item $f }",
    "foreach ($f in 'a b.txt') { Remove-Item $f }",
)
LAST_TEMP_PASS = (
    "foreach ($f in Get-ChildItem {temp}) { Remove-Item $f }",
    "foreach ($f in gci {temp}) { Remove-Item $f }",
)


@pytest.mark.parametrize("command", LAST_DENY)
def test_last_writing_the_core_is_denied(project, command):
    test_writing_the_core_is_denied(project, command)


@pytest.mark.parametrize("command", LAST_PASS)
def test_last_reading_the_core_passes(project, command):
    test_naming_the_core_without_writing_it_passes(project, command)


@pytest.mark.parametrize("command", LAST_TEMP_DENY)
def test_last_reviewer_does_not_write_the_project(project, tmp_path, command):
    test_reviewer_does_not_write_the_project(project, tmp_path, command)


@pytest.mark.parametrize("command", LAST_TEMP_PASS)
def test_last_reviewer_works_outside_the_project(project, tmp_path, command):
    test_reviewer_works_outside_the_project(project, tmp_path, command)


# Achados do QA: o PowerShell não diferencia maiúsculas.
CASE_TEMP_DENY = (
    "ForEach ($f in 'README.md') { Remove-Item $f }",
    "Foreach ($f in 'README.md') { Remove-Item $f }",
    "foreach ($f In 'README.md') { Remove-Item $f }",
    "FOREACH ($F IN 'README.md') { Remove-Item $f }",
)
CASE_TEMP_PASS = (
    "ForEach ($f in Get-ChildItem {temp}) { Remove-Item $f }",
    "cd {temp}/x || Exit 1; touch a",
)


@pytest.mark.parametrize("command", CASE_TEMP_DENY)
def test_case_reviewer_does_not_write_the_project(project, tmp_path, command):
    test_reviewer_does_not_write_the_project(project, tmp_path, command)


@pytest.mark.parametrize("command", CASE_TEMP_PASS)
def test_case_reviewer_works_outside_the_project(project, tmp_path, command):
    test_reviewer_works_outside_the_project(project, tmp_path, command)


# Recusa do Merger no PR 85: scripts do sed que gravam, git por variável, fetch, cd incerto e Test-Path.
MERGER_DENY = (
    "sed -i '1w .claude/settings.json' docs/a.md",
    "sed -i -e 'w .claude/settings.json' docs/a.md",
    "sed -i -e'$W .claude/settings.json' docs/a.md",
    "sed -i --expression='$w .claude/settings.json' docs/a.md",
    "sed -i --expression '/x/w .claude/settings.json' docs/a.md",
    "sed -i '1e rm .claude/settings.json' docs/a.md",
    "sed -i 's/a/b/w .claude/settings.json' docs/a.md",
    "sed -i 's|a|b|gw .claude/settings.json' docs/a.md",
    "sed -i -f .claude/settings.json docs/a.md",
    "Test-Path (Remove-Item .claude/settings.json)",
    "[ $(rm .claude/settings.json) ]",
)
MERGER_PASS = (
    "sed -i 's/we/ew/g' docs/a.md",
    "sed -i '/we/s/a/b/;$a new line' docs/a.md",
    "[ -f .claude/settings.json ] && echo x > out.txt",
)
MERGER_TEMP_DENY = (
    "cd {temp} && GIT_DIR={root}/.git git commit -m x",
    "cd {temp} && env GIT_DIR={root}/.git git commit -m x",
    "cd {temp} && export GIT_DIR={root}/.git; git commit -m x",
    "cd {temp} && export GIT_WORK_TREE={root} && git checkout -- .",
    "cd {temp} && GIT_DIR=$OTHER git commit -m x",
    "cd {temp} && env GIT_DIR={root}/.git bash -c 'git commit -m x'",
    "git fetch origin main:main",
    "git fetch origin +main:main",
    "git fetch -f . HEAD:refs/heads/x",
    "git fetch --prune-tags origin",
    "git fetch -P origin",
    "git fetch --depth=1 origin",
    "git fetch --deepen 1",
    "git fetch --unshallow",
    "git fetch --shallow-since=2020-01-01",
    "git fetch --shallow-exclude=x origin",
    "git fetch -u origin",
    "git fetch --update-head-ok origin",
    "git fetch --refmap= origin main",
    "git -c remote.origin.fetch=+main:main fetch origin",
    "cd {temp}; echo x > notes.txt",
    "cd {temp}\necho x > notes.txt",
    "[ -d {temp} ] && cd {temp}; git diff > code.diff",
    "[ -d {temp} ] && cd {temp}\ngit diff > code.diff",
    "cd {temp} && ls; echo x > notes.txt",
    "false || cd {temp} && echo x > notes.txt",
    "Test-Path $(Remove-Item notes.txt)",
    "Test-Path (Remove-Item .claude/settings.json)",
)
MERGER_TEMP_PASS = (
    "git fetch",
    "git fetch -q origin main",
    "git fetch --prune origin",
    "git fetch https://github.com/o/r main",
    "cd {temp} && git fetch origin main:main",
    "cd {temp} && echo x > a.txt",
    "mkdir -p {temp}/p && cd {temp}/p && touch a",
    "cd {temp}/x || exit 1; touch a",
    "GIT_DIR={temp}/c/.git GIT_WORK_TREE={temp}/c git add .",
    "cd {temp} && GIT_DIR={temp}/c/.git git commit -m x",
)


@pytest.mark.parametrize("command", MERGER_DENY)
def test_merger_writing_the_core_is_denied(project, command):
    test_writing_the_core_is_denied(project, command)


@pytest.mark.parametrize("command", MERGER_PASS)
def test_merger_reading_the_core_passes(project, command):
    test_naming_the_core_without_writing_it_passes(project, command)


@pytest.mark.parametrize("command", MERGER_TEMP_DENY)
def test_merger_reviewer_does_not_write_the_project(project, tmp_path, command):
    test_reviewer_does_not_write_the_project(project, tmp_path, command)


@pytest.mark.parametrize("command", MERGER_TEMP_PASS)
def test_merger_reviewer_works_outside_the_project(project, tmp_path, command):
    test_reviewer_works_outside_the_project(project, tmp_path, command)
