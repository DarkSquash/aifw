"""TEST-REVIEW-LINE: the independent-review gate reads every real `Resultado:` line (REQ-AIFW-REVIEW-VERDICT-LINE)."""

import pytest

from aifw import gates
from test_cuts_decisions import ID, l2_change, passing
from test_workflows import init, write_blueprint

FENCE = "```"


@pytest.mark.parametrize(
    ("text", "status"),
    [
        (f"## QA\n\nFormato:\n\n{FENCE}\nResultado: aprovado\n{FENCE}\n", "fail"),  # an example, no verdict
        (f"{FENCE}md\nResultado: aprovado\n{FENCE}\n\nResultado: reprovado\n", "fail"),
        ("## Adversário\n\nResultado: reprovado\n\n## QA\n\nResultado: aprovado\n", "fail"),
        ("## QA\n\nResultado: aprovado\n\n## Tester\n\nResultado: reprovado\n", "fail"),
        ("> Resultado: aprovado\n", "fail"),  # a quote is no verdict
        ("Resultado: aprovado | aprovado com ressalvas | reprovado\n", "fail"),  # the gate's own hint
        ("Resultado: aprovado somente depois de corrigir o achado 2\n", "fail"),
        ("## QA\n\nResultado: aprovado com ressalvas\n", "pass"),
        ("Resultado: aprovado.\n", "pass"),
        ("**Resultado:** aprovado\n", "pass"),
        (f"{FENCE}\nResultado: reprovado\n{FENCE}\n\nResultado: aprovado\n", "pass"),
    ],
)
def test_the_gate_reads_every_real_result_line(tmp_path, text, status):
    (tmp_path / "independent-review.md").write_text(text, encoding="utf-8")
    assert gates.review_result(tmp_path, "independent-review.md")["status"] == status


@pytest.mark.parametrize(
    ("lines", "status"),
    [
        ("", "fail"),
        ("Mapa: desatualizado", "fail"),
        ("Mapa: atualizado\n\nMapa: desatualizado (falta a tabela)", "fail"),
        ("> Mapa: atualizado", "fail"),
        (f"{FENCE}\nMapa: atualizado\n{FENCE}", "fail"),
        ("Mapa: atualizado | sem efeito | desatualizado", "fail"),
        ("Mapa: atualizado somente depois de corrigir", "fail"),
        ("Mapa: atualizado", "pass"),
        ("**Mapa:** Sem Efeito.", "pass"),
        ("Mapa: sem efeito (só testes)", "pass"),
        ("Mapa: sem efeito, só testes", "pass"),
    ],
)
def test_the_gate_asks_about_the_blueprint(tmp_path, lines, status):  # SCN-AIFW-BLUEPRINT-LINE
    write_blueprint(tmp_path)
    text = f"Resultado: aprovado\n\n{lines}\n"
    (tmp_path / "independent-review.md").write_text(text, encoding="utf-8")
    result = gates.review_result(tmp_path, "independent-review.md")
    assert result["status"] == status
    assert ("Mapa" in result["summary"]) == (status == "fail")


def test_the_map_line_does_not_replace_the_verdict(tmp_path):  # SCN-AIFW-BLUEPRINT-LINE
    write_blueprint(tmp_path)
    (tmp_path / "independent-review.md").write_text(
        "Resultado: reprovado\nMapa: atualizado\n", encoding="utf-8"
    )
    result = gates.review_result(tmp_path, "independent-review.md")
    assert result["status"] == "fail" and result["summary"] == "Independent review: reprovado."


@pytest.mark.parametrize("blueprint", [False, True])
def test_validate_asks_the_map_line_only_with_a_blueprint(tmp_path, blueprint):  # SCN-AIFW-BLUEPRINT-LINE
    init(tmp_path)
    l2_change(tmp_path, "aprovado")
    if blueprint:
        write_blueprint(tmp_path)
    report = gates.validate_change_workspace(tmp_path, ID, run=passing)
    assert ("independent-review" in [b["gateId"] for b in report["blockers"]]) == blueprint
