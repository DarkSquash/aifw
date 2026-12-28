"""The intake is complete, and the Charter approvable, only with the project blueprint filled."""

import re

import pytest

from aifw import brownfield, intake, specs
from aifw.common import AifwError, assets, read_yaml, write_yaml
from test_intake_documents import answered
from test_workflows import AT, init, write_blueprint, write_review

SECTIONS = [
    "Produto",
    "Funcionalidades e ordem de entrega",
    "Dados",
    "Tecnologia e arquitetura",
    "Padrões",
    "Integrações, ambientes e publicação",
    "Riscos e dúvidas em aberto",
]


def assessment(root):
    agents = intake.assess_intake(root)["agentAssessments"]
    (found,) = [a for a in agents if a["id"] == "project-blueprint"]
    return found


def missing(root):
    return [s for s in SECTIONS if s in assessment(root)["reason"]]


def test_the_template_has_the_seven_sections_with_only_comments():
    template = (assets() / "templates/project-blueprint.md").read_text(encoding="utf-8")
    assert re.findall(r"^## (.+)$", template, re.MULTILINE) == SECTIONS
    left = re.sub(r"<!--.*?-->", "", template, flags=re.DOTALL)
    assert [line for line in left.splitlines() if line.strip() and not line.startswith("#")] == []
    assert "project-blueprint.md" in specs.list_templates()


@pytest.mark.parametrize("existing", [False, True])
def test_status_names_the_missing_sections(tmp_path, existing):  # SCN-AIFW-INTAKE-BLUEPRINT-STATUS
    init(tmp_path, existing=existing)
    answered(tmp_path, documents=[])
    found = assessment(tmp_path)
    assert found["status"] == "pending" and found["owner"] == "agent" and found["blockingHumanApproval"]
    assert "aifw template copy --name project-blueprint.md" in found["nextAction"]
    assert "nextAction" not in intake.assess_intake(tmp_path)
    specs.copy_template(tmp_path, "project-blueprint.md", output=intake.BLUEPRINT)
    assert assessment(tmp_path)["status"] == "invalid" and missing(tmp_path) == SECTIONS
    write_blueprint(tmp_path, empty="Dados")
    assert assessment(tmp_path)["status"] == "invalid" and missing(tmp_path) == ["Dados"]
    write_blueprint(tmp_path)
    assert assessment(tmp_path)["status"] == "current"
    status = intake.assess_intake(tmp_path)
    assert "aifw-qa" in status["nextAction"] and intake.INTAKE_REVIEW in status["nextAction"]
    write_review(tmp_path)
    # an existing project still has its discovery to apply before anything can be requested
    expected = "aifw adopt analyze" if existing else "aifw intake request-approval"
    assert intake.assess_intake(tmp_path)["nextAction"].startswith(expected)


@pytest.mark.parametrize("body", ["", "### Subtítulo\n#### Outro\n", "<!--\nainda\na responder\n-->\n"])
def test_a_section_without_text_is_empty(tmp_path, body):
    init(tmp_path)
    write_blueprint(tmp_path, empty="Dados", body=body)
    assert missing(tmp_path) == ["Dados"]


@pytest.mark.parametrize(
    "body",
    [
        "```\n## Outra\n```\n",
        "~~~md\n# Título\n```\n~~~\n",
        "#42 decidir antes da v1\n",
        "#0055FF é a cor principal.\n",
    ],
)
def test_code_and_a_hash_without_space_are_text(tmp_path, body):
    init(tmp_path)
    write_blueprint(tmp_path, empty="Dados", body=body)
    assert assessment(tmp_path)["status"] == "current"


@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_a_heading_inside_a_fence_is_no_section(tmp_path, fence):
    init(tmp_path)
    write_blueprint(tmp_path)
    path = tmp_path / intake.BLUEPRINT
    text = path.read_text(encoding="utf-8").replace("## Dados\n", f"{fence}\n## Dados\n{fence}\n")
    path.write_text(text, encoding="utf-8")
    assert missing(tmp_path) == ["Dados"]


def test_a_level_one_title_ends_the_section(tmp_path):
    init(tmp_path)
    write_blueprint(tmp_path, empty=SECTIONS[-1], body="# Anexo\ntexto do anexo\n")
    assert missing(tmp_path) == [SECTIONS[-1]]


def test_a_closed_heading_counts(tmp_path):
    init(tmp_path)
    write_blueprint(tmp_path)
    path = tmp_path / intake.BLUEPRINT
    path.write_text(path.read_text(encoding="utf-8").replace("## Dados\n", "## Dados ##\n"), encoding="utf-8")
    assert assessment(tmp_path)["status"] == "current"


def test_a_subtitle_with_a_section_name_does_not_count(tmp_path):
    init(tmp_path)
    write_blueprint(tmp_path)
    path = tmp_path / intake.BLUEPRINT
    path.write_text(path.read_text(encoding="utf-8").replace("## Dados\n", "### Dados\n"), encoding="utf-8")
    assert missing(tmp_path) == ["Dados"]


def test_headings_ignore_case_and_a_bom(tmp_path):
    init(tmp_path)
    (tmp_path / "docs").mkdir(exist_ok=True)
    text = "".join(f"## {s.upper()}\nNão se aplica.\n" for s in SECTIONS)
    (tmp_path / intake.BLUEPRINT).write_text(text, encoding="utf-8-sig")
    assert assessment(tmp_path)["status"] == "current"


@pytest.mark.parametrize("content", [None, b"\xff\xfe\x00"])
def test_an_unreadable_blueprint_is_invalid_not_an_error(tmp_path, content):
    init(tmp_path)
    path = tmp_path / intake.BLUEPRINT
    path.parent.mkdir(exist_ok=True)
    if content is None:
        path.mkdir()
    else:
        path.write_bytes(content)
    assert assessment(tmp_path)["status"] == "invalid"


@pytest.mark.parametrize("empty, reason", [(None, "does not exist"), ("Padrões", "Padrões")])
def test_approval_needs_the_blueprint(tmp_path, empty, reason):  # SCN-AIFW-INTAKE-BLUEPRINT-APPROVE
    init(tmp_path)
    answered(tmp_path, documents=[])
    if empty:
        write_blueprint(tmp_path, empty=empty)
    before = (tmp_path / ".aifw/charter.yaml").read_bytes()
    with pytest.raises(AifwError, match=reason) as error:
        intake.approve_workspace(tmp_path, "human:me", AT)
    assert error.value.code == "NOT_READY"
    assert (tmp_path / ".aifw/charter.yaml").read_bytes() == before
    write_blueprint(tmp_path)
    write_review(tmp_path)
    intake.approve_workspace(tmp_path, "human:me", AT)
    assert intake.assess_intake(tmp_path)["complete"]


def test_a_project_approved_before_keeps_its_approvals(tmp_path):  # SCN-AIFW-INTAKE-BLUEPRINT-LEGACY
    (tmp_path / "pyproject.toml").write_text('[project]\nname="x"\nversion="1"\n', encoding="utf-8")
    init(tmp_path, "python", True)
    brownfield.write_analysis(tmp_path, AT)
    brownfield.apply_mapping(tmp_path, AT)
    brownfield.approve_mapping(tmp_path, "human:me", AT)
    # approved as before this rule: the Charter alone
    charter = intake.approve_charter(answered(tmp_path, documents=[]), "human:me", AT)
    write_yaml(tmp_path / ".aifw/charter.yaml", charter)
    status = intake.assess_intake(tmp_path)
    assert status["charterApproved"] and not status["complete"]
    assert [a["id"] for a in status["agentAssessments"] if a["status"] != "current"] == ["project-blueprint"]
    write_blueprint(tmp_path)
    assert brownfield.assess_adoption(tmp_path)["status"] == "current"
    assert intake.assess_intake(tmp_path)["complete"]
    assert read_yaml(tmp_path / ".aifw/charter.yaml") == charter


def ready(tmp_path):
    init(tmp_path)
    answered(tmp_path, documents=[])
    write_blueprint(tmp_path)


def edit_blueprint(root):
    path = root / intake.BLUEPRINT
    path.write_text(path.read_text(encoding="utf-8") + "Mais uma linha.\n", encoding="utf-8")


def edit_charter(root):
    intake.set_charter_field(root, "problem", "Outro problema")


def write(text):
    def change(root):
        current = assessment(root)["reviewDigest"]
        (root / intake.INTAKE_REVIEW).write_text(text.format(digest=current), encoding="utf-8")

    return change


@pytest.mark.parametrize(
    "spoil, reason",
    [
        (lambda root: (root / intake.INTAKE_REVIEW).unlink(), "does not exist"),
        (write("Digest: {digest}\nResultado: reprovado\n"), "reprovado"),
        (write("Digest: {digest}\n"), "Resultado"),
        (write("Resultado: aprovado\n"), "Digest"),
        (write("```\nDigest: {digest}\n```\nResultado: aprovado\n"), "Digest"),
        (edit_blueprint, "Digest"),
        (edit_charter, "Digest"),
    ],
)
def test_approval_needs_the_content_check(tmp_path, spoil, reason):  # SCN-AIFW-INTAKE-REVIEW-REQUIRED
    ready(tmp_path)
    write_review(tmp_path)
    spoil(tmp_path)
    before = (tmp_path / ".aifw/charter.yaml").read_bytes()
    assert "aifw-qa" in intake.assess_intake(tmp_path)["nextAction"]
    with pytest.raises(AifwError, match=reason) as error:
        intake.approve_workspace(tmp_path, "human:me", AT)
    assert error.value.code == "NOT_READY"
    assert (tmp_path / ".aifw/charter.yaml").read_bytes() == before


def test_an_unreadable_content_check_is_no_error_in_status(tmp_path):  # SCN-AIFW-INTAKE-REVIEW-REQUIRED
    ready(tmp_path)
    (tmp_path / intake.INTAKE_REVIEW).write_bytes(b"\xff\xfe\x00")
    assert "cannot be read" in intake.assess_intake(tmp_path)["nextAction"]


@pytest.mark.parametrize("verdict", ["aprovado", "aprovado com ressalvas"])
def test_a_checked_project_is_approved(tmp_path, verdict):  # SCN-AIFW-INTAKE-REVIEW-APPROVED
    ready(tmp_path)
    write_review(tmp_path, verdict)
    # line endings are not content
    path = tmp_path / intake.BLUEPRINT
    path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
    intake.approve_workspace(tmp_path, "human:me", AT)
    edit_blueprint(tmp_path)
    status = intake.assess_intake(tmp_path)
    assert status["complete"] and "nextAction" not in status
    assert "reviewDigest" not in assessment(tmp_path)
