"""Impact classification and risk signals derived from the diff."""

import re
import subprocess

from .common import AifwError


def classify_change(signals):
    l3 = [
        ("frameworkCore", "framework-core"),
        ("constitution", "constitution"),
        ("securityBoundary", "security-boundary"),
        ("destructiveMigration", "destructive-migration"),
        ("breakingContract", "breaking-contract"),
        ("irreversibleProduction", "irreversible-production"),
    ]
    l2 = [
        ("crossModule", "cross-module"),
        ("sharedContract", "shared-contract"),
        ("sensitiveData", "sensitive-data"),
        ("globalDesignSystem", "global-design-system"),
        ("externalCost", "external-cost"),
        ("production", "production"),
        ("touchesAuth", "authorization"),
    ]
    reasons3 = [reason for key, reason in l3 if signals.get(key) is True]
    reasons2 = [reason for key, reason in l2 if signals.get(key) is True]
    if reasons3:
        level, reasons, approval = "L3", reasons3, "required"
        artifacts = [
            "change-case",
            "rfc",
            "spec",
            "technical-plan",
            "adr",
            "threat-model",
            "migration",
            "rollback",
            "independent-review",
            "human-approval",
        ]
    elif reasons2:
        level, reasons = "L2", reasons2
        approval = "required" if any(r != "cross-module" for r in reasons) else "conditional"
        artifacts = ["change-case", "spec", "technical-plan", "tests", "rollback", "independent-review"]
    elif signals.get("behaviorChange"):
        level, reasons, approval = (
            "L1",
            ["local-behavior" if signals.get("localOnly") else "behavior"],
            "none",
        )
        artifacts = ["change-case", "tests", "rollback"]
    else:
        level, reasons, approval = "L0", ["documentation" if signals.get("docsOnly") else "read-only"], "none"
        artifacts = ["change-record", "evidence"]
    route = signals.get(
        "semanticComplexity", "brain" if level == "L3" else "fast" if level == "L0" else "work"
    ).upper()
    return dict(
        level=level,
        humanApproval=approval,
        reasons=reasons,
        requiredArtifacts=artifacts,
        suggestedRoute=route,
    )


AUTH_PATH = re.compile(
    r"(^|/)(auth|security|permissions?|crypto|secrets?|oauth|login|sessions?)(/|\.|_|-|$)", re.I
)
DEPLOY_PATH = re.compile(
    r"(^|/)(\.github/workflows/|Dockerfile|docker-compose|vercel\.json|netlify\.toml|firebase\.json|fly\.toml"
    r"|k8s/|helm/)|\.tf$",
    re.I,
)
CONTROL_PATH = re.compile(r"^(aifw\.yaml|\.aifw/(permissions|routing|gates|project-rules)\.yaml)$")


def changed_files(root, base=None):
    """Files changed against base (default HEAD), plus untracked ones; all files before the first commit."""

    def git(*args):
        return subprocess.run(
            ["git", *args], cwd=root, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True
        ).stdout

    try:
        untracked = git("ls-files", "--others", "--exclude-standard").splitlines()
        try:
            tracked = git("diff", "--name-only", base or "HEAD").splitlines()
        except subprocess.CalledProcessError:
            tracked = git("ls-files").splitlines()
    except (OSError, subprocess.CalledProcessError) as error:
        raise AifwError("NOT_READY", "Deriving signals from the diff requires a git repository.") from error
    return sorted(set(tracked + untracked))


def derive_signals(root, base=None):
    """Risk signals implied by the changed paths; they can only raise the classification."""
    from .workspace import load_catalog

    files = changed_files(root, base)
    entities = load_catalog(root)["entities"]

    def under(source):
        return [f for f in files if f == source or f.startswith(source.rstrip("/") + "/")]

    signals, reasons = {}, []

    def mark(signal, reason):
        signals[signal] = True
        reasons.append(f"{signal}: {reason}")

    for entity in entities:
        if entity["kind"] == "Contract" and under(entity["source"]):
            mark("sharedContract", entity["source"])
    components = {
        e["id"] for e in entities if e["kind"] == "Component" and e["source"] != "." and under(e["source"])
    }
    if len(components) > 1:
        mark("crossModule", ", ".join(sorted(components)))
    for file in files:
        if AUTH_PATH.search(file):
            mark("touchesAuth", file)
        if DEPLOY_PATH.search(file):
            mark("production", file)
        if file == "CONSTITUTION.md" or file.startswith("policies/"):
            mark("constitution", file)
        if CONTROL_PATH.match(file):
            mark("frameworkCore", file)
    docs = [f for f in files if f.endswith((".md", ".txt", ".rst")) or f.startswith("docs/")]
    if files and len(docs) == len(files):
        mark("docsOnly", "only documentation changed")
    elif files:
        mark("behaviorChange", f"{len(files) - len(docs)} non-documentation files changed")
    return dict(files=files, signals=signals, reasons=sorted(set(reasons)))
