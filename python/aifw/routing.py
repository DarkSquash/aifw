"""Impact classification and risk signals derived from the diff."""

import re

from .common import AifwError, git, git_lines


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


def diff_refs(base):
    """The distinct refs to diff against: a list of bases unites their diffs, None is HEAD."""
    return list(dict.fromkeys(ref or "HEAD" for ref in (base if isinstance(base, list) else [base])))


def changed_files(root, base=None):
    """Files changed against base (default HEAD), plus untracked ones; all files before the first commit.

    A list of bases unites their diffs (None is HEAD): the prompt hook passes [None, default_base]."""
    untracked = git_lines(root, "ls-files", "--others", "--exclude-standard")
    diffs = [git_lines(root, "diff", "--name-only", ref) for ref in diff_refs(base)]
    tracked = None if None in diffs else sum(diffs, [])
    if tracked is None:
        tracked = git_lines(root, "ls-files")
    if untracked is None or tracked is None:
        raise AifwError("NOT_READY", "Deriving signals from the diff requires a git repository.")
    return sorted(set(tracked + untracked))


def default_base(root):
    """Merge-base of HEAD with the default branch (origin/HEAD, main, master); None without one or on it."""
    head = git(root, "rev-parse", "HEAD").stdout.strip()
    for ref in ("origin/HEAD", "main", "master"):
        done = git(root, "merge-base", "HEAD", ref)
        if done.returncode == 0:
            base = done.stdout.strip()
            return None if base == head else base
    return None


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

    def is_doc(file):
        return file.endswith((".md", ".txt", ".rst")) or file.startswith("docs/")

    for file in files:
        # A page about auth or deploy is documentation, not the code that does it.
        if AUTH_PATH.search(file) and not is_doc(file):
            mark("touchesAuth", file)
        if DEPLOY_PATH.search(file) and not is_doc(file):
            mark("production", file)
        if file == "CONSTITUTION.md" or file.startswith("policies/"):
            mark("constitution", file)
        if CONTROL_PATH.match(file):
            mark("frameworkCore", file)
    docs = [f for f in files if is_doc(f)]
    if files and len(docs) == len(files):
        mark("docsOnly", "only documentation changed")
    elif files:
        mark("behaviorChange", f"{len(files) - len(docs)} non-documentation files changed")
    return dict(files=files, signals=signals, reasons=sorted(set(reasons)))
