"""New cascade roles: aifw-security and aifw-adversary on the external model via agy, aifw-tester (ADR-0069)."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest
import yaml

from aifw import assessment
from aifw.claude import AGENTS
from aifw.hook_roles import FREE_AGENTS, REVIEWERS
from aifw.hooks import handle
from aifw.shell import analyze
from test_skill_references import whole_skill
from test_workflows import init

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates/claude"
SCREEN = ".aifw/changes/active/x/evidence/screens/login.png"


def template(name):
    return (TEMPLATES / "agents" / f"{name}.md").read_text(encoding="utf-8")


def meta(name):
    return yaml.safe_load(template(name).split("---")[1])


def context(path, triggers=None):
    level = path.split("-")[1]
    final = {"FAST": "L0", "SAFE": "L1", "CRITICAL": "L2"}[level]
    return assessment.path_context(
        dict(
            status="recorded",
            risk=dict(value=final),
            finalRisk=final,
            importance=dict(value="média"),
            complexity=dict(value="moderada"),
            path=path,
            triggers=triggers,
        )
    )


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, stdin=subprocess.DEVNULL)


@pytest.fixture
def repo(tmp_path):
    for name in ("python/aifw/hooks.py", "docs/guide.md", "app/LoginForm.tsx", "python/aifw/common.py"):
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("x = 1\n", encoding="utf-8")
    git(tmp_path, "init", "-q")
    git(tmp_path, "-c", "user.email=t@t", "-c", "user.name=t", "add", ".")
    git(tmp_path, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base")
    return tmp_path


def edit(root, name, text="y = 2\n"):
    (root / name).write_text(text, encoding="utf-8")


# SCN-ROLES-SECURITY-TRIGGER
def test_security_runs_for_a_hook_diff_and_not_for_docs(repo):
    edit(repo, "python/aifw/hooks.py")
    hook = assessment.diff_triggers(repo)
    assert hook["security"] == ["python/aifw/hooks.py"]
    assert "`aifw-security`" in context("L2-SAFE", hook)
    git(repo, "checkout", "--", ".")
    edit(repo, "docs/guide.md", "password token cookie localStorage\n")
    docs = assessment.diff_triggers(repo)
    assert docs == dict(security=[], ui=[])
    assert "aifw-security" not in context("L2-SAFE", docs)


def test_sensitive_content_triggers_security(repo):
    edit(repo, "python/aifw/common.py", "localStorage.setItem('token', jwt)\n")
    assert assessment.diff_triggers(repo)["security"] == ["conteúdo do diff"]


def test_untracked_sensitive_file_triggers_security(repo):
    (repo / "api").mkdir()
    edit(repo, "api/routes.py", "")
    assert assessment.diff_triggers(repo)["security"] == ["api/routes.py"]


def test_the_critical_level_always_calls_security():
    assert "`aifw-security`" in context("L1-CRITICAL", dict(security=[], ui=[]))
    assert "`aifw-security`" in context("L3-CRITICAL")
    assert "aifw-security" not in context("L3-SAFE", dict(security=[], ui=[]))


@pytest.mark.parametrize(
    "path,sensitive",
    [
        ("src/auth/service.ts", True),
        ("app/LoginForm.tsx", True),
        ("server/routes.py", True),
        ("lib/sql_query.py", True),
        ("python/aifw/hooks.py", True),
        (".aifw/permissions.yaml", True),
        ("python/aifw/shell.py", True),
        ("app/permissions.py", True),
        ("app/userPermission.ts", True),
        ("lib/oauth2.py", True),
        ("python/aifw/format.py", False),
        ("src/capability.py", False),
        ("README.md", False),
    ],
)
def test_sensitive_paths(path, sensitive):
    assert bool(assessment.review_triggers([path], "")["security"]) == sensitive


def test_tester_runs_only_with_ui_in_the_diff(repo):
    edit(repo, "app/LoginForm.tsx")
    ui = assessment.diff_triggers(repo)
    assert ui["ui"] == ["app/LoginForm.tsx"]
    text = context("L2-CRITICAL", ui)
    assert "`aifw-tester`" in text
    assert "em paralelo" in text and "antes de tudo" not in text
    order = text[text.index("Rodada 1 em paralelo") :]
    assert order.index("aifw-security") < order.index("aifw-adversary") < order.index("aifw-tester")
    assert order.index("aifw-tester") < order.index("aifw-qa")
    assert "aifw-tester" not in context("L2-CRITICAL", dict(security=[], ui=[]))


def test_assess_records_the_triggers(repo, monkeypatch):
    shutil.copy(ROOT / "aifw.yaml", repo / "aifw.yaml")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")
    monkeypatch.setattr(assessment, "diff_floor", lambda root, base=None: (None, []))
    edit(repo, "python/aifw/hooks.py")
    answers = dict(
        risk=dict(choice="L1", confidence=0.9),
        importance=dict(score=0.5, probabilities=dict(a=0.1, b=0.8, c=0.05, d=0.05)),
        complexity=dict(score=0.5, probabilities=dict(a=0.1, b=0.1, c=0.7, d=0.1)),
    )
    result = assessment.assess(
        repo, "uma tarefa qualquer de teste", True, call=lambda m, s, k: (answers[k], 0)
    )
    assert result["triggers"]["security"] == ["python/aifw/hooks.py"]
    assert "`aifw-security`" in assessment.path_context(result)


# SCN-ROLES-TESTER-GUARD and SCN-ROLES-AGY-PLAN
@pytest.fixture
def project(tmp_path):
    init(tmp_path)
    return tmp_path


def decide(root, tool, tool_input, agent):
    payload = dict(cwd=str(root), session_id="s", tool_name=tool, tool_input=tool_input, agent_type=agent)
    output = handle(payload)
    return output and output["hookSpecificOutput"]


def test_new_roles_are_reviewers_free_of_the_cascade():
    assert {"aifw-security", "aifw-tester"} <= REVIEWERS & FREE_AGENTS


def test_tester_writes_screens_and_not_the_code(project):
    denied = decide(project, "Write", dict(file_path=f"{project}/python/x.py", content="x"), "aifw-tester")
    assert denied["permissionDecision"] == "deny"
    allowed = decide(project, "Write", dict(file_path=f"{project}/{SCREEN}", content="x"), "aifw-tester")
    assert allowed is None or allowed["permissionDecision"] != "deny"
    review = ".aifw/changes/active/x/independent-review.md"
    allowed = decide(project, "Write", dict(file_path=f"{project}/{review}", content="x"), "aifw-tester")
    assert allowed is None or allowed["permissionDecision"] != "deny"


def test_only_the_tester_writes_screens(project):
    out = decide(project, "Write", dict(file_path=f"{project}/{SCREEN}", content="x"), "aifw-security")
    assert out["permissionDecision"] == "deny"


@pytest.mark.parametrize(
    "command,agent,denied",
    [
        ("mkdir -p .aifw/changes/active/x/evidence/screens", "aifw-tester", False),
        ('mkdir ".aifw/changes/active/x/evidence/screens/login"', "aifw-tester", False),
        ("mkdir -p .aifw/changes/active/x/evidence/screens", "aifw-security", True),
        ("mkdir -p .aifw/changes/active/x/evidence", "aifw-tester", True),
        ("mkdir -p python/novo", "aifw-tester", True),
        ("mkdir -p .aifw/changes/active/x/evidence/screens/../../../../../python", "aifw-tester", True),
        ("mkdir -p .aifw/changes/active/x/evidence/screens && touch python/a.py", "aifw-tester", True),
        ("npx playwright-cli screenshot --filename=a.png", "aifw-tester", False),
        ("npx --no-install playwright cli snapshot", "aifw-tester", False),
        ("playwright-cli open http://localhost:3000", "aifw-tester", False),
        ("npx playwright-cli screenshot", "aifw-adversary", True),
        ("npx cowsay oi", "aifw-tester", True),
        ("npx playwright-cli screenshot && rm -rf python", "aifw-tester", True),
    ],
)
def test_tester_creates_screens_and_runs_playwright(project, command, agent, denied):
    out = decide(project, "Bash", dict(command=command), agent)
    assert bool(out and out["permissionDecision"] == "deny") == denied


PLAN = 'agy -p "Leia /tmp/pacote.md" --model gemini-4-neon-medium --mode plan --output-format json'


@pytest.mark.parametrize(
    "command,kind",
    [
        (PLAN, "external-read"),
        ('agy -p "x" --mode=plan --output-format json', "external-read"),
        ('agy -p "x" --model gemini-4-neon-medium --output-format json', "filesystem-write"),
        ('agy -p "x" --mode agent', "filesystem-write"),
        ('agy -p "x" --mode plan --mode agent', "filesystem-write"),
        ("agy", "filesystem-write"),
        ('agy -p "x" -m plan', "external-read"),
        ('agy -p "x" --mode plan -m agent', "filesystem-write"),
        ('agy -p "x" --mode plan -m accept-edits', "filesystem-write"),
        ('agy -p "x" --mode plan --mode=auto', "filesystem-write"),
        ('agy -p "x" --mode plan --dangerously-skip-permissions', "filesystem-write"),
        ('agy -p "x" --mode plan --yolo', "filesystem-write"),
        ('agy -p "x" --mode plan --approval-mode yolo', "filesystem-write"),
        ('agy -p "x" --mode plan --approval-mode=auto-edit', "filesystem-write"),
    ],
)
def test_agy_is_a_read_only_in_plan_mode(command, kind):
    assert [r["kind"] for r in analyze(command)["requests"]] == [kind]


@pytest.mark.parametrize("agent", ["aifw-adversary", "aifw-security"])
def test_reviewer_runs_agy_only_in_plan_mode(project, agent):
    ok = decide(project, "Bash", dict(command=PLAN), agent)
    assert ok is None or ok["permissionDecision"] != "deny"
    out = decide(project, "Bash", dict(command='agy -p "x" --model gemini-4-neon-medium'), agent)
    assert out["permissionDecision"] == "deny"
    assert "reviewer subagent" in out["permissionDecisionReason"]


# SCN-ROLES-NEON-OK and SCN-ROLES-NEON-DOWN: the wrapper's command against a stand-in agy.
def wrapper_command(name):
    """The agy command the wrapper template tells the subagent to run."""
    block = re.search(r"```bash\n(timeout 1200 agy [^\n]+)\n```", template(name))
    assert block, f"{name} has no agy command block"
    return block.group(1)


def run_wrapper(command, path):
    bash = shutil.which("bash")
    if not bash:
        pytest.skip("bash not available")
    filled = command.replace("<pacote>", "pacote.md").replace("<modelo>", "gemini-4-neon-medium")
    env = dict(os.environ, PATH=path)
    return subprocess.run(
        [bash, "-c", filled], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL
    )


@pytest.fixture
def stand_in(tmp_path):
    folder = tmp_path / "bin"
    folder.mkdir()
    fake = folder / "agy_fake.py"
    fake.write_text(
        "import json, sys\n"
        "args = sys.argv[1:]\n"
        "assert args[args.index('--mode') + 1] == 'plan' and '-p' in args\n"
        "print(json.dumps(dict(conversation_id='conv-123', status='SUCCESS',"
        " response='Sem achado provado.', usage={}, model=args[args.index('--model') + 1])))\n",
        encoding="utf-8",
    )
    python = Path(sys.executable).as_posix()
    script = folder / "agy"
    script.write_text(
        f'#!/bin/sh\nexec "{python}" "{fake.as_posix()}" "$@"\n', encoding="utf-8", newline="\n"
    )
    script.chmod(0o755)
    return folder


@pytest.mark.parametrize("name", ["aifw-adversary", "aifw-security"])
def test_wrapper_command_reaches_a_stand_in_agy(name, stand_in):
    bash_dir = str(Path(shutil.which("bash") or "/bin/bash").parent)
    result = run_wrapper(wrapper_command(name), os.pathsep.join([str(stand_in), bash_dir]))
    assert result.returncode == 0, result.stderr
    envelope = json.loads(result.stdout)
    assert envelope["status"] == "SUCCESS" and envelope["conversation_id"] == "conv-123"
    text = template(name)
    assert "conversation_id" in text and "status" in text


@pytest.mark.parametrize("name", ["aifw-adversary", "aifw-security"])
def test_wrapper_without_agy_is_unavailable(name, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    bash_dir = Path(shutil.which("bash") or "/bin/bash").parent
    if (bash_dir / "agy").exists() or (bash_dir / "agy.exe").exists():
        pytest.skip("a real agy sits next to bash")
    result = run_wrapper(wrapper_command(name), os.pathsep.join([str(empty), str(bash_dir)]))
    assert result.returncode != 0
    text = template(name)
    assert "Neon indisponível" in text
    at = text.index("## Neon indisponível")
    rule = text[at : at + 800]
    assert "sem linha `Resultado" in rule or "sem nenhuma linha `Resultado" in rule


# Agent and skill content
@pytest.mark.parametrize(
    "name,model,effort,section",
    [
        ("aifw-adversary", "sonnet", "high", "## Adversário"),
        ("aifw-security", "sonnet", "high", "## Security"),
        ("aifw-tester", "sonnet", "high", "## Tester"),
    ],
)
def test_new_role_templates(name, model, effort, section):
    data, text = meta(name), template(name)
    assert name in AGENTS
    assert (data["model"], data["effort"]) == (model, effort)
    assert section in text
    tools = [t.strip() for t in data["tools"].split(",")]
    assert "Agent" not in tools and "Edit" not in tools


@pytest.mark.parametrize("name", ["aifw-adversary", "aifw-security"])
def test_neon_wrappers_keep_the_rules(name):
    text = template(name)
    for item in ("--mode plan", "review.externalModel", "gemini-4-neon-medium", "conversation_id",
                 "Ônus da prova", "Resultado: reprovado", "model: opus", "revise você mesmo"):  # fmt: skip
        assert item in text, item


@pytest.mark.parametrize("name", ["aifw-qa", "aifw-adversary", "aifw-security", "aifw-tester"])
def test_reviewers_write_the_review_file_with_write_tool(name):
    text = template(name)
    assert "só com a ferramenta Write, já na primeira tentativa, nunca pelo Bash" in text
    assert "leia-o com Read e escreva-o inteiro" in text


def test_security_covers_back_and_front():
    text = template("aifw-security")
    for item in ("OWASP", "ASVS", "CSRF", "CORS", "XSS", "localStorage", "HttpOnly", "SameSite", "hash",
                 "força bruta", "login", "hook"):  # fmt: skip
        assert item in text, item


def test_tester_template():
    data, text = meta("aifw-tester"), template("aifw-tester")
    assert [t.strip() for t in data["tools"].split(",")] == ["Read", "Grep", "Glob", "Bash", "Skill", "Write"]
    for item in ("`run`", "`playwright-cli`", "evidence/screens/", "print"):
        assert item in text, item


def test_skill_documents_the_new_roles():
    skill = whole_skill()
    for item in ("aifw-security", "aifw-tester", "Neon indisponível", "Merger", "docs/merger.md", "AIFW: "):
        assert item in skill, item


def test_merger_instructions():
    text = (ROOT / "docs/merger.md").read_text(encoding="utf-8")
    for item in ("Merger: recusado", "Merger: aprovado", "Merger: fica com o usuário", "gh pr merge --squash", "change.yaml", "L3 CRITICAL", "checks", "Opus", ".aifw/changes/archive/",
                 "AIFW: ", "gh pr diff --name-only", "metadata.level: L3",
                 "issue status <ISSUE> in_review --no-start", "issue status <ISSUE> in_progress --no-start", "issue status <ISSUE> done --no-start"):  # fmt: skip
        assert item in text, item


def test_external_model_is_a_valid_manifest_field(tmp_path):
    from aifw.common import AifwError
    from aifw.workspace import load_manifest

    shutil.copy(ROOT / "aifw.yaml", tmp_path / "aifw.yaml")
    data = yaml.safe_load((tmp_path / "aifw.yaml").read_text(encoding="utf-8"))
    assert data["spec"]["review"]["externalModel"] == "gemini-4-neon-medium"
    load_manifest(tmp_path)
    data["spec"]["review"]["externalModel"] = ""
    (tmp_path / "aifw.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    with pytest.raises(AifwError):
        load_manifest(tmp_path)


# SCN-ROLES-NEON-PACKAGE and SCN-SUBAGENTS-QA-ONE-RUN (review-delays, ADR-0078)
def wait_loop(name):
    found = re.search(r"`(for i in \$\(seq 1 33\); do [^`]+; done)`", template(name))
    assert found, f"{name} has no wait loop"
    return found.group(1)


@pytest.mark.parametrize("name", ["aifw-adversary", "aifw-security"])
def test_wrapper_package_lists_exact_paths_and_forbids_commands(name):
    text = template(name)
    assert "caminho absoluto exato" in text and "Glob" in text and "nunca escreva padrão" in text
    assert (
        "Regras de leitura" in text
        and "não rode comando" in text
        and "não chame subagente" in text
        and "não busque na web" in text
    )
    assert "timeout 1200 agy" in text and "timeout 300" not in text and "320000" not in text
    assert "timeout: 175000" in text and "código 124" not in text
    assert "`exited with code 124`) não ganha nova tentativa" in text
    limit = int(re.search(r"timeout (\d+) agy", text).group(1))
    repeats = int(re.search(r"até (\d+) vezes", text).group(1))
    rounds = int(re.search(r"seq 1 (\d+)", wait_loop(name)).group(1))
    assert repeats * rounds * int(re.search(r"sleep (\d+); done", wait_loop(name)).group(1)) >= limit


@pytest.mark.parametrize("name", ["aifw-adversary", "aifw-security", "aifw-qa"])
def test_wait_loop_ends_when_the_process_exits_without_an_envelope(name, tmp_path):
    bash = shutil.which("bash")
    if not bash:
        pytest.skip("bash not available")
    out = tmp_path / "out.txt"
    out.write_text("[exited with code 124]\n", encoding="utf-8")
    loop = wait_loop(name).replace("<arquivo de saída>", out.as_posix())
    assert f'"{out.as_posix()}"' in loop and "^\\[exited" in loop
    result = subprocess.run([bash, "-c", loop], capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr  # a miss would sleep 33 x 5 s and hit the timeout


def test_qa_waits_for_validate_and_never_runs_the_suite_alone():
    text = template("aifw-qa")
    assert "sleep` fixo" in text and "nem se o brief pedir" in text and "exited with code" in text


# PRAC-38: the QA searches the whole project for in-force text the change made false
def test_qa_searches_outside_the_diff_and_a_qa_failure_goes_back_to_the_qa():
    text = template("aifw-qa")
    assert "Grep no projeto todo" in text and "defeito provado e reprova" in text
    assert "`## QA`, registre os termos procurados" in text and "Atenção ao atualizar" in text
    rounds = (TEMPLATES / "skills/aifw-workflow/references/revisao.md").read_text(encoding="utf-8")
    assert "a correção volta só a ele, e no perfil leve o `aifw-qa` é o único" in rounds


# PRAC-75: only the tests tied to the change run until the final validate
def test_only_related_tests_run_while_implementing():
    for name in ("aifw-executor", "aifw-quick"):
        assert "só os ligados à mudança" in template(name) and "`aifw validate`" in template(name)
    refs = TEMPLATES / "skills/aifw-workflow/references"
    changes = (refs / "mudancas.md").read_text(encoding="utf-8")
    assert "Testes localizados" in changes and "o `validate` final é a sessão principal" in changes
    assert "só os testes ligados à correção" in (refs / "revisao.md").read_text(encoding="utf-8")


def test_without_the_tests_gate_the_suite_belongs_to_the_pr_ci():
    refs = TEMPLATES / "skills/aifw-workflow/references"
    for text in (template("aifw-qa"), (refs / "mudancas.md").read_text(encoding="utf-8")):
        assert "sem o gate `tests`" in text and "CI obrigatório do PR" in text
    rounds = (refs / "revisao.md").read_text(encoding="utf-8")
    later = rounds.split("da rodada 2 em diante")[1]
    assert "em classe com `aifw-qa`: chame na mesma mensagem quem reprovou e o `aifw-qa`" in later
    assert "Só o `aifw-security` ou só o `aifw-tester` reprovou: volta só ele" in later
    assert "qualquer um dos que voltaram reprovar" in later
    assert "em paralelo" not in template("aifw-tester")
    gates = yaml.safe_load((TEMPLATES.parent.parent / ".aifw/gates.yaml").read_text(encoding="utf-8"))
    assert "tests" not in [gate["id"] for gate in gates["gates"]]


def test_skill_briefs_exact_paths_and_not_the_suite():
    text = whole_skill()
    assert "caminho absoluto exato de cada arquivo" in text
    assert "o brief não pede a suíte" in text
