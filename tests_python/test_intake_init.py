"""Intake text fields and init/enable on existing projects (audit stage 2)."""

import pytest

from aifw import workspace
from aifw.claude import enable_project
from aifw.cli import create_parser, execute
from aifw.common import AifwError, read_yaml


def run(root, *args):
    return execute(create_parser().parse_args(args), root)


def init(root):
    workspace.initialize_project(root, dict(id="sample", name="Sample", projectType="existing"))


@pytest.mark.parametrize(
    "text",
    [
        "ver issue #123: reduzir de 3 dias para 1 hora",
        "Objetivo: reduzir o tempo de resposta",
        "2026",
        "[rascunho] revisar",
    ],
)
def test_text_field_is_recorded_as_written(tmp_path, text):  # SCN-AIFW-INTAKE-TEXT
    init(tmp_path)
    run(tmp_path, "intake", "set", "--field", "problem", "--value", text)
    assert read_yaml(tmp_path / ".aifw/charter.yaml")["problem"] == text


def test_list_field_keeps_yaml_and_wraps_a_single_text(tmp_path):
    init(tmp_path)
    run(tmp_path, "intake", "set", "--field", "audiences", "--value", "[Lojistas, Clientes]")
    assert read_yaml(tmp_path / ".aifw/charter.yaml")["audiences"] == ["Lojistas", "Clientes"]
    run(tmp_path, "intake", "set", "--field", "scope.in", "--value", "Pedidos online")
    assert read_yaml(tmp_path / ".aifw/charter.yaml")["scope"]["in"] == ["Pedidos online"]


@pytest.mark.parametrize("text", ["Fechar a issue #123 em 1 hora", "Objetivo: reduzir o tempo"])
def test_list_field_wraps_the_raw_text(tmp_path, text):  # SCN-AIFW-INTAKE-TEXT
    init(tmp_path)
    run(tmp_path, "intake", "set", "--field", "outcomes", "--value", text)
    assert read_yaml(tmp_path / ".aifw/charter.yaml")["outcomes"] == [text]


@pytest.mark.parametrize("readme", ["docs/adr/README.md", "contracts/README.md", "docs/runbooks/README.md"])
def test_init_existing_keeps_folder_readmes(tmp_path, readme):  # SCN-AIFW-INIT-EXISTING
    (tmp_path / readme).parent.mkdir(parents=True)
    (tmp_path / readme).write_text("# Ours\n", encoding="utf-8")
    value = workspace.initialize_project(tmp_path, dict(id="app", name="App", projectType="existing"))
    assert (tmp_path / readme).read_text(encoding="utf-8") == "# Ours\n"
    assert readme not in value["createdFiles"]


def test_init_still_refuses_framework_files(tmp_path):
    (tmp_path / "PROJECT_MAP.md").write_text("# Map\n", encoding="utf-8")
    with pytest.raises(AifwError) as error:
        init(tmp_path)
    assert error.value.code == "POLICY_CONFLICT"


def test_utf16_gitignore_fails_init_before_writing(tmp_path):  # SCN-AIFW-INIT-EXISTING
    (tmp_path / ".gitignore").write_text("node_modules/\n", encoding="utf-16")
    with pytest.raises(AifwError) as error:
        init(tmp_path)
    assert ".gitignore" in str(error.value) and "UTF-8" in str(error.value)
    assert sorted(p.name for p in tmp_path.iterdir()) == [".gitignore"]


def test_utf16_gitignore_fails_enable_before_writing(tmp_path):  # SCN-AIFW-INIT-EXISTING
    init(tmp_path)
    (tmp_path / ".gitignore").write_text("node_modules/\n", encoding="utf-16")
    with pytest.raises(AifwError) as error:
        enable_project(tmp_path)
    assert ".gitignore" in str(error.value)
    assert not (tmp_path / ".claude").exists()
