"""As cópias versionadas em .claude/ precisam ser exatamente o que `aifw claude enable` escreve, senão o enable suja a árvore (hash velho vira .bak)."""

from pathlib import Path

from aifw.claude import AGENTS, install_template

REPO = Path(__file__).resolve().parents[1]


def _cases():
    yield "templates/claude/skills/aifw-workflow/SKILL.md", ".claude/skills/aifw-workflow/SKILL.md"
    for name in AGENTS:
        yield f"templates/claude/agents/{name}.md", f".claude/agents/{name}.md"


def test_committed_claude_copies_match_enable_output(tmp_path):
    for template, target in _cases():
        assert install_template(tmp_path, template, target) is None
        generated = (tmp_path / target).read_bytes()
        committed = (REPO / target).read_bytes()
        assert generated == committed, target
