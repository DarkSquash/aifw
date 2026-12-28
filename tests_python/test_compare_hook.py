import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("compare_hook", REPO / "scripts/compare_hook.py")
compare_hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare_hook)

ALLOW, ASK, DENY = ["allow", False], ["ask", False], ["deny", False]


def report(base, new, command="ls"):
    return compare_hook.report([("Bash", command)], [base], [new])


def test_no_difference_exits_0():
    text, code = report(DENY, DENY)
    assert code == 0
    assert "1 comandos" in text and "Sessão: 0 mais livres, 0 mais rígidos" in text


def test_stricter_exits_0_and_freer_exits_1():
    text, code = report(ALLOW, DENY)
    assert code == 0 and "Sessão: 0 mais livres, 1 mais rígidos" in text
    text, code = report(DENY, ASK)
    assert code == 1 and "Sessão: 1 mais livres, 0 mais rígidos" in text
    assert "sessão deny -> ask" in text


def test_freer_on_one_axis_counts_as_freer_and_comes_first():
    cases = [("Bash", "rigido"), ("Bash", "misto")]
    text, code = compare_hook.report(cases, [ALLOW, ["deny", False]], [ASK, ["allow", True]])
    assert code == 1
    assert "Revisor: 0 mais livres, 1 mais rígidos" in text
    assert text.index("misto") < text.index("rigido")
    assert "[mais livre] Bash | sessão deny -> allow, revisor liberado -> negado | misto" in text


def test_command_is_redacted_before_cut_and_has_no_newlines():
    secret = "token=" + "a" * 40
    text, _ = report(DENY, ALLOW, "x" * 190 + "\n" + secret + "\necho fim")
    line = text.splitlines()[-1]
    assert "aaaa" not in line and "echo fim" not in line
    assert len(line.split(" | ")[-1]) <= 200


def test_evaluation_error_exits_2_and_names_the_command():
    failed = ["error", "KeyError: 'x'"]
    text, code = report(ALLOW, failed, "rm  coisa")
    assert code == 2
    assert "rm coisa" in text and "KeyError" in text


def test_corpus_reads_distinct_shell_commands_and_skips_bad_lines(tmp_path):
    def use(name, command):
        block = {"type": "tool_use", "name": name, "input": {"command": command}}
        return json.dumps({"message": {"content": [block]}})

    session = tmp_path / "x-aifw-y/sub/a.jsonl"
    session.parent.mkdir(parents=True)
    lines = [use("Bash", "ls"), '{"tool_use" "command"', use("Bash", "ls"), use("PowerShell", "dir")]
    session.write_text("\n".join([*lines, use("Read", "nao")]), encoding="utf-8")
    other = tmp_path / "outro/b.jsonl"
    other.parent.mkdir()
    other.write_text(use("Bash", "fora"), encoding="utf-8")
    assert compare_hook.corpus(tmp_path) == [("Bash", "ls"), ("PowerShell", "dir")]


@pytest.mark.parametrize("content", ["{", '{"a": 1}', '[["Read", "x"]]', '[["Bash", 1]]'])
def test_invalid_extra_exits_2(tmp_path, capsys, content):
    extra = tmp_path / "extra.json"
    extra.write_text(content, encoding="utf-8")
    assert compare_hook.main(["--extra", str(extra)], projects=tmp_path) == 2
    assert "--extra" in capsys.readouterr().err


def test_base_that_is_not_a_tree_exits_2(tmp_path, capsys):
    extra = tmp_path / "extra.json"
    extra.write_text('[["Bash", "ls"]]', encoding="utf-8")
    assert compare_hook.main(["--base=--list", "--extra", str(extra)], projects=tmp_path) == 2
    assert "erro:" in capsys.readouterr().err


def test_empty_history_exits_2(tmp_path, capsys):
    assert compare_hook.main([], projects=tmp_path) == 2
    assert "histórico" in capsys.readouterr().err


def test_side_that_imports_another_aifw_aborts(tmp_path, monkeypatch):
    monkeypatch.setattr(compare_hook, "JUDGE", "print('[\"/outro/aifw/__init__.py\", []]')")
    with pytest.raises(compare_hook.Failure, match="importou outro"):
        compare_hook.judge(tmp_path, tmp_path, [("Bash", "ls")])


def test_end_to_end_against_a_stricter_base(tmp_path, capsys):
    root = tmp_path / "repo"
    shutil.copytree(REPO / "python/aifw", root / "python/aifw", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(REPO / "schemas", root / "schemas")
    (root / ".aifw").mkdir()
    for name in ("aifw.yaml", ".aifw/permissions.yaml"):
        shutil.copy(REPO / name, root / name)

    def git(*args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", *identity, *args], cwd=root, check=True, capture_output=True)

    hooks = root / "python/aifw/hooks.py"
    original = hooks.read_text(encoding="utf-8")
    hooks.write_text(original + '\ndef evaluate(*args):\n    return "deny", []\n', encoding="utf-8")
    git("init")
    git("add", ".")
    git("commit", "-m", "base")
    extra = tmp_path / "extra.json"
    extra.write_text('[["Bash", "echo oi"]]', encoding="utf-8")

    def run(base):
        return compare_hook.main(["--base", base, "--extra", str(extra)], root=root, projects=tmp_path)

    assert run("HEAD") == 0
    hooks.write_text(original, encoding="utf-8")
    assert run("HEAD") == 1
    assert "sessão deny -> allow" in capsys.readouterr().out
    assert run("nao-existe") == 2
    assert "nao-existe" in capsys.readouterr().err
