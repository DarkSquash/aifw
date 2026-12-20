import pytest

from aifw import impasse
from aifw.common import AifwError


def attempt(number, outcome):
    return dict(
        id=f"a{number}",
        hypothesis="Cache stale",
        intervention="Clear cache",
        evidence=["log"],
        outcome=outcome,
        occurredAt="2026-12-19T16:42:32Z",
    )


def test_repeating_the_strategy_with_success_resolves_the_case():
    case = impasse.record_attempt(impasse.create_impasse_case("impasse:x", "L3"), attempt(1, "inconclusive"))
    resolved = impasse.record_attempt(case, attempt(2, "success"))
    assert resolved["state"] == "RESOLVED" and not resolved["stopDestructiveChanges"]
    assert [a["id"] for a in resolved["attempts"]] == ["a1", "a2"]
    with pytest.raises(AifwError) as error:
        impasse.record_attempt(resolved, dict(attempt(3, "failure"), hypothesis="Other"))
    assert error.value.code == "NOT_READY" and "resolved" in str(error.value).lower()


def test_repeating_a_failed_strategy_still_opens_the_case():
    case = impasse.record_attempt(impasse.create_impasse_case("impasse:x", "L3"), attempt(1, "inconclusive"))
    repeated = impasse.record_attempt(case, attempt(2, "failure"))
    assert repeated["state"] == "OPEN" and repeated["openReason"] == "repeated-strategy"
    with pytest.raises(AifwError) as error:
        impasse.record_attempt(repeated, dict(attempt(3, "failure"), hypothesis="Other"))
    assert error.value.code == "IMPASSE_OPEN"
