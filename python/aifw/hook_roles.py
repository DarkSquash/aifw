"""Role subagents in the hook: what reviewers may do, the task assessor's verdict and the delegation cascade."""

import json
import os
from pathlib import Path
import re

from .common import now
from .hook_control import EDIT_TOOLS, SHELL_TOOLS, session_name
from .shell import analyze


# Role subagents that review a change: they read and test, and write only the review (ADR-0038).
REVIEWERS = {"aifw-security", "aifw-adversary", "aifw-tester", "aifw-qa"}
REVIEW_FILE = re.compile(r"\.aifw/changes/active/[^/]+/independent-review\.md")
# The tester also keeps the screenshots of the screens it exercised (ADR-0069).
SCREENS = re.compile(r"\.aifw/changes/active/[^/]+/evidence/screens/.+")
SCREENS_DIR = re.compile(r"\.aifw/changes/active/[^/]+/evidence/screens(/.+)?")
SCREENS_MKDIR = re.compile(r"\s*mkdir\s+(?:(?:-p|--parents)\s+)?(['\"]?)([^\s'\";&|<>`$()]+)\1\s*")
# What the tester runs through npx: the playwright-cli skill (ADR-0069).
TESTER_PACKAGES = {"playwright-cli", "@playwright/cli", "playwright"}


def screens_mkdir(root, command, cwd=None):
    """True when the command only creates the change's evidence/screens/ folder."""
    match = SCREENS_MKDIR.fullmatch(command)
    if not match:
        return False
    base = Path(root).resolve()
    target = Path(match[2])
    target = (target if target.is_absolute() else Path(cwd or base) / target).resolve()
    return target.is_relative_to(base) and bool(
        SCREENS_DIR.fullmatch(target.relative_to(base).as_posix().lower())
    )


# Opaque code still runs, so the adversary can prove a finding with a probe; what it does is not read.
REVIEWER_KINDS = {"read-only", "external-read", "secret-read", "opaque"}


def reviewer_change(root, payload):
    """Why a reviewer subagent may not make this call: it would change the project."""
    if payload.get("agent_type") not in REVIEWERS:
        return None
    tool_name, tool_input = payload.get("tool_name", ""), payload.get("tool_input") or {}
    if tool_name in EDIT_TOOLS:
        base = Path(root).resolve()
        target = Path(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
        target = (target if target.is_absolute() else base / target).resolve()
        if not target.is_relative_to(base):
            return None  # probes in a temporary folder
        relative = target.relative_to(base).as_posix().lower()
        if REVIEW_FILE.fullmatch(relative):
            return None
        if payload.get("agent_type") == "aifw-tester" and SCREENS.fullmatch(relative):
            return None
        return (
            "a reviewer subagent writes only the change's independent-review.md (the tester also its "
            "evidence/screens/); put probes in a temporary folder"
        )
    if tool_name in SHELL_TOOLS:
        command, tester = tool_input.get("command", ""), payload.get("agent_type") == "aifw-tester"
        if tester and screens_mkdir(root, command, payload.get("cwd")):
            return None
        requests = analyze(command, cwd=payload.get("cwd"))["requests"]
        # An unknown program (python --version, ruff check) runs like opaque code; known writers do not.
        writes = [r for r in requests if not (r["kind"] == "filesystem-write" and r.get("unknown"))]
        if tester:
            writes = [
                r for r in writes if not (r["kind"] == "install" and r.get("package") in TESTER_PACKAGES)
            ]
        if {r["kind"] for r in writes} - REVIEWER_KINDS:
            return (
                "a reviewer subagent does not write files, commit or change the repository; read, test or "
                "probe instead; to save a temporary file, use the Write tool on a path outside the project"
            )
    return None


# Reviewers and search run free of the cascade; the rest is ranked by what it executes with (ADR-0053).
FREE_AGENTS = {"aifw-explorer", "Explore", *REVIEWERS}
AGENT_RANK = {"aifw-quick": 1, "aifw-executor": 2}
MODEL_RANK = (("haiku", 1), ("sonnet", 2), ("opus", 3), ("fable", 4))
TOP_RANK = 4  # a model the table does not know counts as the top: a newer model is never "below" (D4)
RANK_NAME = {
    1: "`aifw-quick`",
    2: "`aifw-executor`",
    3: "`aifw-executor` com o modelo do topo (`model: opus` ou superior)",
}
# The aifw command itself, at the start of a command line, not a grep or a commit message that names it.
AIFW_COMMAND = (
    r"(?:^|[;&|(\n])\s*(?:\w+=\S*\s+)*(?:\S*[\\/])?"
    r"(?:aifw(?:\.exe)?|(?:\S*[\\/])?(?:python3?|py)(?:\.exe)?\s+-m\s+aifw|uv\s+run\s+(?:python\s+-m\s+)?aifw|uvx\s+aifw)"
)
ASSESS_COMMAND = re.compile(AIFW_COMMAND + r"\s+change\s+assess\b", re.IGNORECASE)


def verdict_file(root, payload):
    return Path(root) / ".aifw/runs/verdicts" / f"{session_name(payload)}.json"


def save_verdict(root, payload, result, replace=False):
    """The session's verdict only rises (D1, revising ADR-0053 item 2): each axis keeps its higher value and
    an unavailable assessor erases nothing. `replace` (`aifw change assess`) sets it on purpose.
    Returns the verdict that holds."""
    from .assessment import higher_path

    file = verdict_file(root, payload)
    file.parent.mkdir(parents=True, exist_ok=True)
    keep = {k: result.get(k) for k in ("status", "path", "id", "reason")}
    try:
        old = None if replace else json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = None
    if isinstance(old, dict) and old.get("status") == "recorded":
        if result.get("status") != "recorded":
            return old
        keep["path"] = higher_path(old["path"], keep["path"])
    temp = file.with_name(f"{file.name}.{os.getpid()}.tmp")  # a reader never sees a half-written file
    temp.write_text(json.dumps(dict(at=now(), **keep), ensure_ascii=False), encoding="utf-8")
    os.replace(temp, file)
    return keep


def required_rank(path):
    """The executor the verdict's cascade asks for, as `assessment.execute_rule` words it.

    1 is aifw-quick (L1 FAST and L1 SAFE), 3 is the top model, opus or above (L3 CRITICAL), 2 is aifw-executor.
    """
    complexity, _, level = str(path).partition("-")
    if complexity == "L1" and level != "CRITICAL":
        return 1
    return 3 if (complexity, level) == ("L3", "CRITICAL") else 2


def delegation_gap(root, payload):
    """Why the main session may not delegate this way: no verdict, or below its cascade (ADR-0053)."""
    if payload.get("tool_name") not in {"Agent", "Task"} or payload.get("agent_type"):
        return None
    tool_input = payload.get("tool_input") or {}
    agent, model = tool_input.get("subagent_type"), str(tool_input.get("model") or "").lower()
    if agent in FREE_AGENTS:
        return None
    known = next((rank for name, rank in MODEL_RANK if name in model), None)
    chosen = (known or TOP_RANK) if model else AGENT_RANK.get(agent)
    if chosen is None:
        return None  # no known level: it inherits the session's model
    from . import assessment

    if not assessment.active(root):
        return None
    try:
        verdict = json.loads(verdict_file(root, payload).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        if assessment.blocker(assessment.settings(root)):
            return None  # the assessor cannot answer here (no key, off): asking for a verdict would block forever
        return (
            "esta sessão não tem veredito do avaliador de tarefas; rode "
            '`aifw change assess --task "<tarefa>" --diff` e delegue de novo (ADR-0053)'
        )
    if not isinstance(verdict, dict) or verdict.get("status") != "recorded":
        return None  # an unavailable assessor holds nothing back
    needed = required_rank(verdict.get("path"))
    if chosen >= needed:
        return None
    return (
        f"o veredito do avaliador é {verdict.get('path')}: delegue a {RANK_NAME[needed]} ou acima; "
        "subir é permitido, descer nunca (ADR-0053)"
    )
