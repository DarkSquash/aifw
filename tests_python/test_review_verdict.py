"""TEST-REVIEW-LINE: the independent-review gate reads every real `Resultado:` line (REQ-AIFW-REVIEW-VERDICT-LINE)."""

import pytest

from aifw import gates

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
