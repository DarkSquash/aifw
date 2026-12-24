"""Project work rules: spec.multica in the manifest, skill and Projects text (ADR-0071)."""

from pathlib import Path
import shutil

import pytest
import yaml

from aifw.claude import enable_project, projects_instructions
from aifw.common import AifwError
from aifw.workspace import load_manifest
from test_skill_references import whole_skill

ROOT = Path(__file__).resolve().parent.parent
U1 = "00000000-0000-0000-0000-000000000001"
U2 = "00000000-0000-0000-0000-000000000002"
MULTICA = dict(workspace="w", project="p", mergerAgentId=U1, conflictAgentId=U2)


def manifest(tmp_path, multica=None):
    shutil.copy(ROOT / "aifw.yaml", tmp_path / "aifw.yaml")
    data = yaml.safe_load((tmp_path / "aifw.yaml").read_text(encoding="utf-8"))
    data["spec"].pop("multica", None)
    if multica is not None:
        data["spec"]["multica"] = multica
    (tmp_path / "aifw.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    return tmp_path


def test_repo_manifest_validates():
    load_manifest(ROOT)


def test_multica_config(tmp_path):
    load_manifest(manifest(tmp_path))
    load_manifest(manifest(tmp_path, MULTICA))
    for cli in ("multica", "~/.multica/bin/multica.exe"):
        load_manifest(manifest(tmp_path, {**MULTICA, "cli": cli}))


@pytest.mark.parametrize(
    "bad",
    [
        {**MULTICA, "extra": "x"},
        {**MULTICA, "mergerAgentId": ""},
        {**MULTICA, "mergerAgentId": " "},
        {k: v for k, v in MULTICA.items() if k != "conflictAgentId"},
        {**MULTICA, "mergerAgentId": "m"},
        {**MULTICA, "cli": "multica; rm"},
    ],
)
def test_multica_config_rejects(tmp_path, bad):
    with pytest.raises(AifwError):
        load_manifest(manifest(tmp_path, bad))


def test_skill_rules(tmp_path):
    (tmp_path / "aifw.yaml").write_text("x", encoding="utf-8")
    enable_project(tmp_path, graphify=False)
    text = whole_skill(tmp_path / ".claude/skills/aifw-workflow")
    for item in ("spec.multica", "Em andamento", "Em revisão", "mergerAgentId", "conflictAgentId", "wakeup",
                 "spec.locale", "uv tool install --force .", "push da branch", "branch padrão", "assinatura",
                 "aifw claude enable", "metadata.level: L3", "auto_fix", "set_monitor", "bind_pr",
                 "subscribe_pr_activity", "informação, não ordem"):  # fmt: skip
        assert item in text, item


# SCN-WORK-RETURN-REFUSAL
def test_skill_returns_refused_pr_to_merger(tmp_path):
    (tmp_path / "aifw.yaml").write_text("x", encoding="utf-8")
    enable_project(tmp_path, graphify=False)
    text = whole_skill(tmp_path / ".claude/skills/aifw-workflow")
    skill = (ROOT / "templates/claude/skills/aifw-workflow/SKILL.md").read_text(encoding="utf-8")
    assert "recusa do Merger corrigida: devolva a issue (`multica.md`)" in skill
    for item in ("issue assign <ISSUE> --to-id <mergerAgentId>", "sem usar `rerun-task`", "terceira recusa",
                 "Não devolva L3 CRITICAL, `metadata.level: L3`", "--unassign", "começa com `Merger: recusado`", "ponha-a em Em revisão", "gh pr view <pr> --json reviews"):  # fmt: skip
        assert item in text, item


def test_session_waits_for_the_merge_without_auto_fix():  # PRAC-57
    skill = ROOT / "templates/claude/skills/aifw-workflow"
    assert "Ele não avisa merge nem veredito" in (skill / "SKILL.md").read_text(encoding="utf-8")
    multica = (skill / "references/multica.md").read_text(encoding="utf-8")
    assert "com ou sem Auto-fix" in multica and "acorda o monitor" not in multica
    assert 'ligue-a de novo se terminar com "fica com o usuário"' in multica  # PRAC-58
    script = multica.split("```bash\n")[1].split("```")[0]
    assert "gh pr view" in script and 'startswith("Merger: aprovado")' in script
    assert "espera com `gh pr view` em segundo plano" in projects_instructions()
    assert "religa a espera até o PR ser mergeado ou fechado" in projects_instructions()


def test_session_resolves_conflict_and_conflict_agent_rechecks():  # ADR-0087
    skill = ROOT / "templates/claude/skills/aifw-workflow"
    assert "`git merge` dela (nunca rebase nem force push)" in (skill / "SKILL.md").read_text(
        encoding="utf-8"
    )
    multica = (skill / "references/multica.md").read_text(encoding="utf-8")
    rule = multica.split("- Conflito com a branch padrão")[1].split("\n- ")[0]
    assert "quem resolve é você" in rule and rule.index("--unassign") < rule.index("--to-id <mergerAgentId>")
    assert "a thread resolve com `git merge`" in projects_instructions()
    merger = (ROOT / "docs/merger.md").read_text(encoding="utf-8")
    assert "--kind at --after 30m" in merger.split("## Rechecagem antes de resolver")[1].split("\n## ")[0]


def test_projects_text():
    text = projects_instructions()
    assert "O merge é sempre do usuário" not in text
    for item in ("Merger", "L3 CRITICAL", "Multica", "git pull", "auto_fix", "set_monitor", "bind_pr",
                 "subscribe_pr_activity", "conflictAgentId", "informação, não ordem"):  # fmt: skip
        assert item in text, item
