"""The aifw-workflow skill is a short SKILL.md plus four reference files, installed together (PRAC-30)."""

from pathlib import Path

import pytest

from aifw import __version__, claude
from aifw.claude import STAMP, check_project, disable_project, enable_project
from test_workflows import init

SKILL_FOLDER = Path(__file__).resolve().parents[1] / "templates/claude/skills/aifw-workflow"
REFERENCES = ("revisao.md", "mudancas.md", "multica.md", "intake-impasse.md")
FILES = ("SKILL.md", *(f"references/{name}" for name in REFERENCES))
ROWS = (
    "L1 FAST",
    "L1 SAFE",
    "L1 CRITICAL",
    "L2 FAST",
    "L2 SAFE",
    "L2 CRITICAL",
    "L3 FAST",
    "L3 SAFE",
    "L3 CRITICAL",
)


def whole_skill(folder=SKILL_FOLDER):
    """The text of the skill, SKILL.md and the reference files together."""
    return "\n".join((Path(folder) / name).read_text(encoding="utf-8") for name in FILES)


@pytest.fixture
def project(tmp_path):
    init(tmp_path)
    return tmp_path


def installed(root, name):
    return Path(root) / ".claude/skills/aifw-workflow" / name


# SCN-SUBAGENTS-SKILL-SIZE
def test_skill_is_short_and_names_the_four_files(project):
    skill = (SKILL_FOLDER / "SKILL.md").read_text(encoding="utf-8")
    assert len(skill) <= 11_700  # the installed copy adds the stamp and must stay under 12.000
    enable_project(project, graphify=False)
    assert len(installed(project, "SKILL.md").read_text(encoding="utf-8")) <= 12_000
    for row in ROWS:
        assert f"| {row} |" in skill, row
    for name in REFERENCES:
        assert f"`{name}`" in skill, name
        reference = (SKILL_FOLDER / "references" / name).read_text(encoding="utf-8")
        assert reference.startswith("# ") and not reference.startswith("---"), name
    phrases = (
        "sem `offset` nem `limit`",
        "aifw claude enable",
        "`gh pr create`",
        "`aifw impasse open`",
        "Nunca remova um gate",
        "Um comando que falhou não é evidência de aprovação",
        "`aifw-explorer`",
        "`aifw-quick`",
        "a leitura nos demais casos é obrigação sua",
    )
    for phrase in phrases:
        assert phrase in skill, phrase
    index = skill.split("## Arquivos de apoio")[1].split("## Entrada")[0]
    assert "Antes de implementar, validar ou concluir qualquer mudança" in index
    assert "Antes de qualquer `aifw impasse`" in index


# SCN-SUBAGENTS-SKILL-INSTALL
def test_enable_installs_the_five_files_and_check_reports_the_gaps(project):
    result = enable_project(project, graphify=False)
    assert result["skillBackup"] is None and result["referenceBackups"] == []
    for name in FILES:
        text = installed(project, name).read_text(encoding="utf-8")
        assert STAMP.format(__version__) in text and "aifw-sha256: " in text, name
    home = project / "home"
    assert not [f for f in check_project(project, home)["findings"] if "aifw-workflow" in f]

    installed(project, "references/multica.md").unlink()
    edited = installed(project, "references/revisao.md")
    original = edited.read_text(encoding="utf-8")
    edited.write_text(original + "\nlocal rule\n", encoding="utf-8", newline="\n")
    findings = check_project(project, home)["findings"]
    assert any("references/multica.md" in f and "missing" in f for f in findings), findings
    assert any("references/revisao.md" in f and "differs" in f for f in findings), findings
    assert not any("references/mudancas.md" in f for f in findings)

    result = enable_project(project, graphify=False)
    assert result["referenceBackups"] == [".claude/skills/aifw-workflow/references/revisao.md.bak"]
    assert (
        installed(project, "references/revisao.md.bak").read_text(encoding="utf-8").endswith("local rule\n")
    )
    assert installed(project, "references/revisao.md").read_text(encoding="utf-8") == original
    assert not [f for f in check_project(project, home)["findings"] if "aifw-workflow" in f]


def test_check_flags_a_reference_from_another_version(project):
    enable_project(project, graphify=False)
    path = installed(project, "references/intake-impasse.md")
    stale = path.read_text(encoding="utf-8").replace(STAMP.format(__version__), STAMP.format("0.0.0"))
    path.write_text(stale, encoding="utf-8", newline="\n")
    findings = check_project(project, project / "home")["findings"]
    assert any("references/intake-impasse.md" in f and "not from aifw" in f for f in findings), findings


def test_disable_removes_untouched_files_and_folders_and_keeps_an_edited_one(project):
    enable_project(project, graphify=False)
    disable_project(project)
    assert not (project / ".claude/skills/aifw-workflow").exists()

    enable_project(project, graphify=False)
    edited = installed(project, "references/mudancas.md")
    edited.write_text(edited.read_text(encoding="utf-8") + "\nmy note\n", encoding="utf-8", newline="\n")
    result = disable_project(project)
    assert result["kept"] == [".claude/skills/aifw-workflow/references/mudancas.md"]
    assert ".claude/skills/aifw-workflow/SKILL.md" in result["removed"]
    assert ".claude/skills/aifw-workflow/references/revisao.md" in result["removed"]
    assert [p.name for p in installed(project, "references").iterdir()] == ["mudancas.md"]
    assert not installed(project, "SKILL.md").exists()


def test_the_installer_lists_exactly_the_template_files():
    listed = {f.split("aifw-workflow/")[1] for f in claude.SKILL_FILES}
    found = {p.relative_to(SKILL_FOLDER).as_posix() for p in SKILL_FOLDER.rglob("*") if p.is_file()}
    assert listed == found == set(FILES)
