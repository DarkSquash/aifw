"""Diff floor for documentation, reviewer list by cascade, and the `auth` file-name trigger."""

import pytest

from aifw import assessment, routing, workspace

NONE = dict(security=[], ui=[])


def floor(monkeypatch, files):
    monkeypatch.setattr(routing, "changed_files", lambda root, base=None: files)
    monkeypatch.setattr(workspace, "load_catalog", lambda root: dict(entities=[]))
    return routing.derive_signals(".")["signals"]


# SCN-ASSESSOR-DOC-SIGNALS
@pytest.mark.parametrize(
    "files,level",
    [
        (["docs/security.md"], "L0"),
        (["docs/deploy/Dockerfile"], "L0"),
        (["auth/README.md"], "L0"),
        (["CONSTITUTION.md"], "L3"),
        (["policies/x.md"], "L3"),
        ([".github/workflows/x.yml"], "L2"),
        (["src/auth/login.py"], "L2"),
    ],
)
def test_doc_files_carry_no_auth_or_deploy_signal(monkeypatch, files, level):
    assert routing.classify_change(floor(monkeypatch, files))["level"] == level


def test_workflow_file_is_still_production(monkeypatch):
    assert floor(monkeypatch, [".github/workflows/x.yml"]).get("production") is True


def reviewers(text):
    return text.split("Revisores desta mudança: ")[1].split(" (")[0]


# SCN-ASSESSOR-REVIEW-LIST
@pytest.mark.parametrize(
    "complexity,level,triggers,expected",
    [
        ("L1", "CRITICAL", NONE, "aifw-security"),
        ("L3", "CRITICAL", NONE, "aifw-security, aifw-adversary, aifw-qa"),
        ("L2", "CRITICAL", NONE, "aifw-security, aifw-adversary, aifw-qa"),
        ("L3", "SAFE", dict(security=["a/hooks.py"], ui=[]), "aifw-security, aifw-adversary, aifw-qa"),
        ("L2", "SAFE", dict(security=["a/hooks.py"], ui=[]), "aifw-security, aifw-qa"),
        ("L3", "FAST", dict(security=[], ui=["a.tsx"]), "aifw-tester, aifw-qa"),
        ("L2", "FAST", dict(security=["a/hooks.py"], ui=["a.tsx"]), "aifw-security, aifw-tester"),
        ("L1", "SAFE", dict(security=[], ui=["a.tsx"]), "aifw-tester"),
    ],
)
def test_reviewer_list_follows_the_cascade(complexity, level, triggers, expected):
    text = assessment.review_extras(complexity, level, triggers)
    assert reviewers(text) == expected
    adversary = "aifw-adversary" in expected
    assert ("aifw-adversary" in text) == adversary
    assert ("em paralelo com o `aifw-adversary`" in text) == (adversary and "aifw-security" in expected)
    assert ("Rodada 1 em paralelo: security e adversary" in text) == (
        adversary and "aifw-security" in expected
    )


def test_no_trigger_means_no_extra_text():
    assert assessment.review_extras("L1", "FAST", NONE) == ""
    assert assessment.review_extras("L3", "SAFE", NONE) == ""


def test_path_context_lists_reviewers_by_class():
    def context(path):
        return assessment.path_context(
            dict(
                status="recorded",
                path=path,
                finalRisk="L2",
                risk=dict(value="L2"),
                complexity=dict(value="x"),
                importance=dict(value="x"),
                triggers=NONE,
            )
        )

    assert reviewers(context("L1-CRITICAL")) == "aifw-security"
    assert reviewers(context("L3-CRITICAL")) == "aifw-security, aifw-adversary, aifw-qa"


# SCN-ASSESSOR-AUTHOR
@pytest.mark.parametrize(
    "path,sensitive",
    [
        ("src/AuthorCard.tsx", False),
        ("app/authors.py", False),
        ("blog/authoring/editor.py", False),
        ("src/auth/login.py", True),
        ("src/authz/policy.py", True),
        ("src/authn.py", True),
        ("src/authentication/service.py", True),
        ("src/authorization/policy.py", True),
        ("src/authorize.py", True),
    ],
)
def test_author_is_not_auth(path, sensitive):
    assert bool(assessment.review_triggers([path], "")["security"]) == sensitive
