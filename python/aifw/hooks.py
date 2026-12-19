"""Claude Code hooks for AIFW projects.

PreToolUse enforces the permission policy, open impasses and control files; it never
auto-approves, so Claude Code's own permission rules still apply. PostToolUse records the
session log, Stop blocks unverified code changes and SessionStart injects project state.
Outside an AIFW project every event is a no-op.
"""

from fnmatch import fnmatch
from hashlib import sha256
from itertools import islice
import json
import os
from pathlib import Path
import re
import sys
import time

from . import signing
from .common import AifwError, append_jsonl, git, git_lines, now, parse_yaml, read_yaml
from .common import read_jsonl as read_log
from .impasse import case_file, load_cases, mutation_allowed
from .permissions import decide_action, load_permission_policy
from .shell import (
    AIFW_TEXT,
    SECRET_FILE,
    analyze,
    domains_for,
    git_subcommand,
    program,
    runs_tests,
    segments,
    service_of,
    split_heredocs,
    verification_visible,
)

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
RUN_RETENTION_DAYS = 30
SHELL_TOOLS = {"Bash", "PowerShell", "Monitor"}  # Monitor runs a shell command in the background
NON_WRITING_GIT = {"add", "commit", "push", "fetch"}

# Files that govern AIFW itself: editing them could loosen the checks applied to the agent.
CONTROL = (
    "aifw.yaml",
    ".aifw/charter.yaml",
    ".aifw/runs/",
    ".aifw/permissions.yaml",
    ".aifw/gates.yaml",
    ".aifw/project-rules.yaml",
    ".aifw/framework.lock.yaml",
    ".aifw/effective-policy.json",
    ".aifw/adoption/status.yaml",
    ".aifw/impasses/",
    ".aifw/decisions/",
    ".aifw/specs/current/",
    "evidence/validation.json",
    "policies/",
    ".claude/settings.json",
    ".claude/settings.local.json",
    ".claude/skills/aifw-workflow/",
    ".claude/agents/aifw-",  # the role subagents: their model, tools and instructions (ADR-0038)
    ".aifw/assessments/",
    # git runs code from here by itself (hooks, aliases and helpers from config), unread by the hook.
    ".git/",
    ".husky/",  # husky points core.hooksPath here: git runs these hooks on commit
)
# Control files the approved plan never frees: they change the hook's own rules (approvals, its
# records, impasses, Claude Code settings, git).
HARD_CONTROL = (
    ".git/",
    ".husky/",
    "change.yaml",
    "approval.md",
    ".aifw/runs/",
    ".aifw/impasses/",
    ".claude/settings",
    "evidence/validation.json",
)


def find_root(cwd):
    for folder in [Path(cwd), *Path(cwd).parents]:
        if (folder / "aifw.yaml").is_file():
            return folder
    return None


PATTERN_WORD = re.compile(r"[^\s'\"<>|;&()=]*[*?\[{][^\s'\"<>|;&()=]*")
BRACES = re.compile(r"\{([^{}]*,[^{}]*)\}")


def pattern_files(root, cwd, word):
    """The project files a shell pattern names: `chang?.yaml`, `approval.m[d]`, `approval.{md,x}`."""
    words, found = [word], []
    while len(words) < 64 and any(BRACES.search(w) for w in words):  # innermost braces first
        expanded = []
        for w in words:
            m = BRACES.search(w)
            expanded += [w[: m.start()] + p + w[m.end() :] for p in m.group(1).split(",")] if m else [w]
        words = expanded
    base, top = Path(cwd or root), Path(root).resolve()
    for pattern in words:
        if pattern.lstrip("./").startswith("**"):
            # shortcut: a pattern recursive from the top is not expanded (it would walk node_modules),
            # expand it if an agent reaches a control file through one
            continue
        path = Path(pattern)
        if path.is_absolute() and not path.is_relative_to(top):
            continue
        parent, name = (top, path.relative_to(top).as_posix()) if path.is_absolute() else (base, pattern)
        try:  # bounded: a pattern like **/* must not stall every command
            matches = list(islice(parent.glob(name), 200))
        except (OSError, ValueError, NotImplementedError):
            matches = []
        for match in matches:
            match = match.resolve()
            if match.is_relative_to(top):
                found.append(match.relative_to(top).as_posix().lower())
    return found


def approved_plans(root):
    """The paths each active, approved change planned to touch, by change id (ADR-0039)."""
    plans = {}
    for folder in sorted((Path(root) / ".aifw/changes/active").glob("*/")):
        try:
            if not (read_yaml(folder / "change.yaml") or {}).get("approval"):
                continue
            tasks = (read_yaml(folder / "tasks.yaml") or {}).get("tasks") or []
            plans[folder.name.lower()] = [str(p) for t in tasks for p in t.get("paths") or []]
        except Exception:  # noqa: BLE001 - a broken change leaves the rule, never takes the hook down
            continue
    return plans


def edited_file(root, tool_input):
    """The project-relative, lowercase path an edit tool writes, or None outside the project."""
    base = Path(root).resolve()
    target = Path(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
    target = (target if target.is_absolute() else base / target).resolve()
    return target.relative_to(base).as_posix().lower() if target.is_relative_to(base) else None


def in_paths(text, paths):
    """A file, everything inside a folder or a fnmatch pattern; ./ and backslashes allowed."""
    for path in (p.replace("\\", "/").lower().removeprefix("./").strip("/") for p in paths):
        if text == path or text.startswith(path + "/") or fnmatch(text, path):
            return True
    return False


REDIRECT_OUT = {">", ">>", ">|", "&>", "&>>", ">&"}
LOOP_START = {"while", "for", "until"}
OPENERS = LOOP_START | {"do"}  # a block that reads what the pipeline before it produced
BLOCK_CMDLETS = {"{", "(", "foreach-object", "%", "where-object"}
TARGETED = {
    "tee",
    "out-file",
    "set-content",
    "add-content",
    "tee-object",
}  # piped, but only their path counts
PATH_PARAMS = {"-path", "-literalpath", "-filepath", "-file"}


def targets_a_path(name, args):
    """tee/Out-File/Set-Content/... with an explicit file: what it writes is that path, not the pipe's names."""
    if name == "tee":
        return any(not a.startswith("-") for a in args)
    return bool(args) and (not args[0].startswith("-") or any(a.lower() in PATH_PARAMS for a in args[:-1]))


def split_redirects(words):
    """(words without output redirections, their targets), /dev/null and &N dropped."""
    kept, targets, i = [], [], 0
    while i < len(words):
        word = words[i]
        if word in REDIRECT_OUT and i + 1 < len(words):
            if kept and kept[-1].isdigit():
                kept.pop()  # the 2 of `2> file`
            target = words[i + 1]
            if not target.startswith("&") and target.lower() not in ("/dev/null", "$null", "nul"):
                if not (word == ">&" and (target.isdigit() or target == "-")):
                    targets.append(target)
            i += 2
        elif word == "<" and i + 1 < len(words):
            i += 2
        else:
            kept.append(word)
            i += 1
    return kept, targets


def writing_text(command, cwd=None):
    """The command's text that writes, without heredoc bodies or git add/commit/...

    The control check looks for file names there only: a name in a read, a heredoc body or a
    `git add` is data. A segment that only reads counts through its output redirections (the target
    is what it writes); a segment that writes counts whole. The pipeline counts whole when a
    segment that writes receives the pipe (it is not the first), unless it is tee/Out-File/Set-Content/
    Add-Content/Tee-Object with an explicit path (then only its path counts); a block that receives the
    pipe (`{ ...; }`, `( ... )`, a loop) feeds the segments that follow it. Variable assignments count
    when something writes. An unreadable command stays whole.
    """
    kept, _ = split_heredocs(command)
    parts = segments(kept)
    if parts is None:
        return command
    fmt = lambda ws: " ".join(f'"{w}"' if re.search(r"\s", w) else w for w in ws)  # noqa: E731
    groups, group, feed = [], [], None  # feed: the group a running `while read` loop reads from
    for words, op in parts:
        first = words[0].lower()
        stripped, targets = split_redirects(words)
        text = fmt(words)
        assign = bool(re.match(r"(?:(?:export|declare|local|readonly|typeset)\s+)?[\w.-]+\+?=", text))
        git = first == "git" and stripped[1:] and git_subcommand(stripped[1:])[0] in NON_WRITING_GIT
        writes = bool(stripped) and not git and analyze(fmt(stripped), cwd=cwd)["mutation"]
        item = dict(
            raw=text, text=text if writes else fmt(targets), writes=writes or bool(targets), assign=assign
        )
        name, args = program(stripped) if stripped else ("", [])
        item["piped"] = (
            writes
            and bool(group)
            and not (
                name in TARGETED
                and targets_a_path(name, args)
                and not any("{" in w for i in group for w in i["words"])
            )
        )
        item["words"] = words
        item["feed"] = feed if first not in LOOP_START else None
        if first in ("done", "}"):
            feed = None
        group.append(item)
        if len(group) > 1 and (first in BLOCK_CMDLETS or first.lstrip("({") in OPENERS):
            feed = group  # the block's body reads what this pipeline produced
        if op not in ("|", "|&"):
            groups.append(group)
            group = []
    if not any(i["writes"] for g in groups for i in g):
        return ""
    out = []
    for group in groups:
        out += [i["raw"] if i["assign"] else i["text"] for i in group if i["writes"] or i["assign"]]
        if any(i["writes"] and i["piped"] for i in group):
            out += [i["raw"] for i in group]
        for i in group:
            if i["writes"] and i["feed"]:
                out += [j["raw"] for j in i["feed"]]
    return "\n".join(dict.fromkeys(t for t in out if t))


def outside_plan(root, policy, tool_name, tool_input):
    """Why an edit asks: it lands outside every approved plan's paths (ADR-0039)."""
    if tool_name not in EDIT_TOOLS or policy.get("changeScope", "allow") != "ask":
        return None
    plans = approved_plans(root)
    text = edited_file(root, tool_input) if plans else None
    # The changes' own artifacts are free; change.yaml, approval.md and tasks.yaml are control files.
    if text is None or text.startswith(".aifw/changes/active/"):
        return None
    if in_paths(text, [p for ps in plans.values() for p in ps]):
        return None
    return (
        f"changes {text}, outside the approved plan of {', '.join(plans)}; add it to that change's tasks.yaml"
    )


def session_edit(root, payload):
    """Why the main session may not edit: an approved change is orchestrated (ADR-0040)."""
    tool_name, tool_input = payload.get("tool_name", ""), payload.get("tool_input") or {}
    if tool_name not in EDIT_TOOLS or payload.get("agent_id"):
        return None  # subagents carry an agent_id; the session plans and delegates
    orchestration = load_permission_policy(root).get("orchestration") or {}
    if orchestration.get("mode", "required") != "required":
        return None
    plans = approved_plans(root)
    text = edited_file(root, tool_input) if plans else None
    if text is None or text.startswith(".aifw/changes/active/"):
        return None
    if in_paths(text, orchestration.get("sessionPaths") or []):
        return None
    return (
        f"the approved change {', '.join(plans)} is orchestrated: delegate this edit through the cascade "
        "(aifw-quick or aifw-executor, ADR-0040, ADR-0048); "
        "only the person changes orchestration in permissions.yaml"
    )


def widens_plan(path, tool_name, tool_input):
    """Whether an edit changes the paths of any task in a tasks.yaml; when unsure, it does (ADR-0041)."""

    def planned(text):
        # The strict loader approved_plans uses: a duplicate key is an error here too, so it asks.
        tasks = (parse_yaml(text, "tasks.yaml") or {}).get("tasks") or []
        # Every task counts, a copied id or a task without one included.
        return sorted((str(task.get("id")), json.dumps(task.get("paths") or [])) for task in tasks)

    try:
        before = after = Path(path).read_text(encoding="utf-8")
        if tool_name == "Write":
            after = tool_input["content"]
        else:
            for edit in tool_input["edits"] if tool_name == "MultiEdit" else [tool_input]:
                old, new = edit["old_string"], edit["new_string"]
                if not old or old not in after:
                    return True
                after = after.replace(old, new) if edit.get("replace_all") else after.replace(old, new, 1)
        return planned(before) != planned(after)
    except Exception:  # noqa: BLE001 - an edit the hook cannot apply or read keeps asking
        return True


def names(control, text):
    """The text names the control path from a path boundary: exchange.yaml is not change.yaml."""
    return bool(re.search(r"(?<![\w.-])" + re.escape(control.lower()), text))


def control_target(root, tool_name, tool_input, mutation, protected=(), cwd=None, scope=True):
    """The fixed-core or protected file this call would change, if any; scope keeps the approved tasks.yaml in."""
    if tool_name in EDIT_TOOLS:
        target = Path(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
        target = (target if target.is_absolute() else Path(root) / target).resolve()
        if not target.is_relative_to(Path(root).resolve()):
            # Claude Code settings anywhere (the global one too) can disable every hook.
            settings = target.parent.name == ".claude" and target.name.startswith("settings")
            return f"{target.parent.name}/{target.name}" if settings else None
        # Lowercase: Windows and macOS file systems ignore case, so .GIT/hooks is .git/hooks.
        text = target.relative_to(Path(root).resolve()).as_posix().lower()
        # A bare name of the core (change.yaml, approval.md) counts only under .aifw/changes/, below.
        core = (c for c in HARD_CONTROL if "/" in c)
        matches = [
            c
            for c in (*core, *protected)
            if text == c.lower() or text.startswith(c.lower()) or text.endswith("/" + c.lower())
        ]
        if "/.git/" in "/" + text:
            matches.append(".git/")  # a nested repository or a submodule
        # Also inside a worktree or a copy of the tree, from where a merge or a copy brings it in.
        if "/.aifw/changes/" in "/" + text and text.endswith(("/change.yaml", "/approval.md")):
            matches.append(text.rsplit("/", 1)[1])  # the approval and its record, kept by the prompt hook
        plan = re.fullmatch(r"\.aifw/changes/active/([^/]+)/tasks\.yaml", text)
        # The approved plan does not widen itself (ADR-0039); a status or a title may change (ADR-0041).
        if (
            scope
            and plan
            and plan.group(1) in approved_plans(root)
            and widens_plan(target, tool_name, tool_input)
        ):
            matches.append(f"tasks.yaml of the approved change {plan.group(1)}")
    elif tool_name in SHELL_TOOLS and mutation:
        command = writing_text(tool_input.get("command", ""), cwd).replace("\\", "/")
        text = command.lower()
        # A bare name of the core (change.yaml, approval.md) after a folder (docs/approval.md) is a doc like
        # any other, unless the command or its folder reaches .aifw/ (a `cd` there included).
        whole = tool_input.get("command", "").replace("\\", "/").lower()
        reach = ".aifw" in whole or ".aifw" in Path(cwd or root).as_posix().lower().split("/")
        every = (*HARD_CONTROL, *protected)
        controls = every if reach else (*(c for c in HARD_CONTROL if "/" in c), *protected)
        # A folder named without its trailing slash (`rm -rf .aifw/impasses`) is the folder too.
        matches = [
            c
            for c in controls
            if names(c, text)
            or (
                c.endswith("/")
                and re.search(r"(?<![\w.])" + re.escape(c.lower().rstrip("/")) + r"(?![\w./-])", text)
            )
        ]
        # Without a folder before it (find -name change.yaml, > approval.md, ./approval.md) it still counts.
        if not reach:
            bare = (c for c in HARD_CONTROL if "/" not in c)
            matches += [c for c in bare if re.search(r"(?<![\w.-])(?<!\w/)" + re.escape(c), text)]
        if scope and "tasks.yaml" in text:
            matches += [
                f"tasks.yaml of the approved change {c}"
                for c in approved_plans(root)
                if f".aifw/changes/active/{c}/tasks.yaml" in text
            ]
        # A pattern can name a control file without spelling it (chang?.yaml, approval.m[d]).
        for word in PATTERN_WORD.findall(command):
            for f in pattern_files(root, cwd, word):
                matches += [c for c in (every if "/.aifw/" in "/" + f else controls) if names(c, "/" + f)]
    else:
        return None
    return matches[0] if matches else None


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


def classify(tool_name, tool_input, allowlist, cwd=None):
    """Translate a Claude Code tool call into an AIFW action request."""
    if tool_name in EDIT_TOOLS:
        return dict(kind="filesystem-write", destructive=False, mutation=True)
    if tool_name == "WebFetch":
        return dict(
            kind="external-read", service=service_of(tool_input.get("url"), allowlist), mutation=False
        )
    if tool_name.startswith("mcp__"):
        return dict(kind="mcp", server=tool_name.split("__")[1], mutation=False)
    if tool_name in {"Agent", "Task"}:
        return dict(
            kind="delegation",
            model=tool_input.get("model"),
            agent=tool_input.get("subagent_type"),
            remote=tool_input.get("isolation") == "remote",
            mutation=False,
        )
    if tool_name == "WebSearch":
        return dict(kind="external-read", service="web-search", mutation=False)
    if tool_name in {"Read", "Grep", "Glob"}:
        targets = [tool_input.get(k) or "" for k in ("file_path", "path", "glob", "pattern")]
        secret = tool_name != "Grep" or tool_input.get("path") or tool_input.get("glob")
        if secret and any(
            SECRET_FILE.search(t.replace("*", "x")) for t in targets[: 4 if tool_name == "Glob" else 3]
        ):
            return dict(kind="secret-read", mutation=False)
        return dict(kind="read-only", mutation=False)
    if tool_name not in SHELL_TOOLS:
        return dict(kind="read-only", mutation=False)
    return analyze(tool_input.get("command", ""), allowlist, cwd=cwd)


def project_settings(root):
    """Manifest fields the hook enforces: the single external allowlist and the data classification."""
    spec = read_yaml(Path(root) / "aifw.yaml")["spec"]
    return spec.get("externalAllowlist", []), spec.get("dataClassification", "internal")


def service_domains(policy, allowlist):
    custom = policy.get("serviceDomains", {})
    return {name: custom.get(name) or domains_for([name])[name] for name in allowlist}


def git_output(root, *args):
    done = git(root, *args, timeout=5)
    return done.stdout.strip() if done.returncode == 0 else ""


PROTECTED_PUSH = "changes the default branch or the remote history; work goes through a branch"


def protected_push(root, item):
    """Why a push asks: it reaches the default branch, all branches or tags, or the hook cannot place it.

    "" for a push to a work branch, which runs on its own (ADR-0037); forced pushes and deletions are
    destructive and ask through destructiveChanges. A gh write that is not a pull request arrives as
    protected.
    """
    if item.get("protected"):
        return PROTECTED_PUSH
    if "push" not in item:
        return ""
    targets, flags = item["push"]["targets"], {f.split("=", 1)[0] for f in item["push"]["flags"]}
    if flags & {"--all", "--branches", "--mirror", "--tags", "--follow-tags", "--prune"}:
        return PROTECTED_PUSH
    remote, specs = (targets[0], targets[1:]) if targets else ("origin", [])
    current = git_output(root, "rev-parse", "--abbrev-ref", "HEAD")
    # Without the remote's HEAD (a URL, or a remote added by hand) the default branch is unknown: ask.
    head = git_output(root, "symbolic-ref", "--short", f"refs/remotes/{remote}/HEAD").split("/", 1)[-1]
    if not head and re.search(r"[:/@\\]", remote):
        return "pushes to a URL, whose default branch the hook cannot tell; push through a named remote"
    if not head:
        return (
            f"the default branch of {remote} is unknown (no refs/remotes/{remote}/HEAD); run "
            f"`git remote set-head {remote} --auto` once and pushes to work branches run on their own"
        )
    if current in {"", "HEAD"} or "tag" in specs:
        return PROTECTED_PUSH
    if not specs:
        # Configuration decides where a bare push lands: a push refspec, or the branch's upstream.
        configured = git_output(root, "config", "--get-regexp", r"^remote\..*\.push$")
        upstream = git_output(root, "rev-parse", "--abbrev-ref", "@{upstream}").split("/", 1)[-1]
        if configured or git_output(root, "config", "push.default") == "matching" or upstream == head:
            return PROTECTED_PUSH
        specs = [current]
    for spec in specs:
        source, _, destination = spec.lstrip("+").rpartition(":")
        source = source or destination
        destination = current if destination in {"HEAD", "@"} else destination
        if "*" in spec or not destination or source.startswith(("refs/tags/", "tags/")):
            return PROTECTED_PUSH
        if git_output(root, "show-ref", "--verify", f"refs/tags/{source}"):
            return PROTECTED_PUSH  # a tag pushed by its short name
        branch = destination.removeprefix("refs/").removeprefix("heads/")
        if (destination.startswith("refs/") and not destination.startswith("refs/heads/")) or branch == head:
            return PROTECTED_PUSH
    return ""


AIFW_PARENTS = {".", ".claude", ".claude/skills", ".claude/agents"}  # folders that hold AIFW files
AIFW_FILE = re.compile(r"(aifw\.yaml|\.aifw(/|$)|\.claude/(skills|agents)/aifw-|\.claude/settings)")


def deletes_aifw(root, cwd, targets, within=()):
    """The first deletion target that is an AIFW file or a folder holding one, "" when none is.

    A glob or a variable cannot be resolved: it counts only when its text names an AIFW path. A target
    that is the project root or one of its parents holds the AIFW files too. Those in `within` are
    starting points of a filtered `find`: they count only when they are AIFW files themselves.
    """
    base = Path(root).resolve()
    for target, whole in [(t, True) for t in targets] + [(t, False) for t in within]:
        word = target.strip("'\"").replace("\\", "/")
        if re.search(r"[*?\[{$%]", word):
            if AIFW_TEXT.search(word):
                return target
            continue
        try:
            path = Path(word).expanduser()
            path = (path if path.is_absolute() else Path(cwd) / path).resolve()
        except (OSError, RuntimeError):
            continue
        if not path.is_relative_to(base):
            if (whole and base.is_relative_to(path)) or AIFW_TEXT.search(word):
                return target  # the root's parent, `/` or `C:\` hold the AIFW files
            continue
        rel = path.relative_to(base).as_posix().lower()
        if (whole and rel in AIFW_PARENTS) or AIFW_FILE.match(rel):
            return target
    return ""


def item_findings(root, policy, item, allowlist, classification):
    """Policy findings for one action of a tool call."""
    kind, findings = item["kind"], []
    if kind == "opaque":
        if policy.get("opaqueCode", "ask") == "allow":
            return findings  # the project accepts code the hook cannot read (ADR-0025)
        findings.append(
            (
                "ask",
                "runs code the hook cannot read (eval, inline code, aliases or piped into a shell);"
                " write it to a .py or .js file and run that file so the hook can read it",
            )
        )
    elif kind == "secret-read" and item.get("mention"):
        findings.append(("ask", "names a file that usually holds secrets"))
    elif kind == "secret-read":
        # The person reads secrets; the agent never does (ADR-0037).
        findings.append(("deny", "reads files or variables that usually hold secrets"))
    elif kind == "publish" and classification in {"confidential", "restricted"}:
        findings.append(("deny", f"publishes the project's code outside the machine ({classification} data)"))
    elif kind == "publish":
        findings.append(
            ("ask", "publishes a package to a registry; a published version cannot be taken back")
        )
    elif kind == "signing":
        findings.append(("ask", "signs a commit; signed commits are the proof of human approval"))
    elif kind == "install" and item.get("package") in policy.get("trustedPackages", []):
        pass  # a package the project chose to run without asking, such as ctx7
    elif kind == "install":
        findings.append(
            ("ask", "installs a package, program or new project; installs need the person's approval")
        )
    elif kind == "commit":
        if policy.get("commits", "ask") != "allow" or item.get("mixed"):
            findings.append(("ask", "creates or rewrites a commit; the person reviews every commit"))
    elif kind == "mcp":
        servers = policy.get("mcpServers", {})
        if item["server"] in servers.get("deny", []):
            findings.append(("deny", f"MCP server {item['server']} is denied by the policy"))
        elif item["server"] in servers.get("ask", []):
            findings.append(("ask", f"MCP server {item['server']} requires confirmation"))
    elif kind == "delegation":
        # The model may go above the assessor's cascade, never below: `delegation_gap` (ADR-0053).
        if item.get("remote"):
            # Subagents on this machine inherit these hooks; a cloud session runs outside them.
            findings.append(("ask", "delegates to a cloud session, outside this machine's AIFW hooks"))
    elif kind == "git-remote" and policy.get("remoteMutation") == "branches":
        if reason := protected_push(root, item):
            findings.append(("ask", reason))
    elif (
        kind in {"external-write", "external-read"}
        and item.get("discussion")
        and policy.get("remoteMutation") == "branches"
        and classification not in {"confidential", "restricted"}
    ):
        pass  # opening and discussing pull requests is how branch work reaches the person (ADR-0037)
    elif kind == "filesystem-write" and item.get("destructive") and not item.get("guarded"):
        # Only deleting an AIFW file asks (ADR-0056); other destructive writes only freeze impasses.
        folder = Path(item.get("cwd") or root) / Path(item.get("workdir") or ".").expanduser()
        if gone := deletes_aifw(root, folder, item.get("deletes") or [], item.get("within") or []):
            findings.append(("ask", f"deletes the AIFW file {gone}"))
    elif kind == "external-read" and classification not in {"confidential", "restricted"}:
        pass  # reading outside the allowlist no longer asks (ADR-0056); sensitive data still denies
    else:
        decision = decide_action(item, policy, allowlist)
        # Outside the allowlist, a person confirms external reads and writes; sensitive data is denied.
        outside = kind in {"external-read", "external-write"} and decision["decision"] == "deny"
        if outside and classification in {"confidential", "restricted"}:
            findings.append(("deny", f"{decision['reason']} ({classification} data)"))
        elif kind == "external-write" and classification == "restricted":
            findings.append(("deny", "external writes are denied for restricted data"))
        elif decision["decision"] == "deny":
            # External reads outside the allowlist are confirmed by the human instead of silently blocked.
            findings.append(("ask" if outside else "deny", decision["reason"]))
        elif decision["decision"] == "require-approval":
            findings.append(("ask", decision["reason"]))
    return findings


def evaluate(root, tool_name, tool_input, cwd=None):
    """Return ("deny"|"ask", reasons) or None when AIFW has no objection."""
    policy = load_permission_policy(root)
    allowlist, classification = project_settings(root)
    request = classify(tool_name, tool_input, service_domains(policy, allowlist), cwd or root)
    findings = []
    for case in load_cases(root):
        if case.get("humanDecision") and not signing.approved(root, case_file(root, case["id"])):
            case = dict(case, state="HUMAN_REVIEW")  # an unsigned decision does not release the freeze
        if request["mutation"] and not mutation_allowed(case, request.get("destructive", False)):
            # Shell text is classified heuristically, so a frozen case asks instead of denying it.
            soft = case["state"] in {"OPEN", "HUMAN_REVIEW"} and tool_name in SHELL_TOOLS
            findings.append(
                (
                    "ask" if soft and not request.get("destructive") else "deny",
                    f"impasse {case['id']} is {case['state']}; see `aifw impasse status`",
                )
            )
    items = request.get("requests", [request])
    # The control-file check reads git status before the command runs, so a commit beside other writes asks.
    # A push is judged on its own, so `git commit -am x && git push` is not a commit beside other writes.
    # Pull-request and issue calls (gh pr create, not checkout) do not touch the tree, and the
    # filesystem-write that shell.py adds to a force push is judged with the push (ADR-0072).
    not_mixing = {"commit", "git-local", "read-only", "signing", "git-remote"}
    mixed = any(
        i["kind"] not in not_mixing and not i.get("beside_commit") and not i.get("force_push") for i in items
    )
    for item in items:
        item = dict(item, mixed=True) if mixed and item["kind"] == "commit" else item
        item = dict(item, cwd=cwd or root)
        findings += item_findings(root, policy, item, allowlist, classification)
    control = control_target(
        root,
        tool_name,
        tool_input,
        request["mutation"],
        policy.get("protectedPaths", []),
        cwd,
        scope=policy.get("changeScope", "allow") == "ask",
    )
    if (
        control
        and control.lower().startswith(HARD_CONTROL)
        and control not in policy.get("protectedPaths", [])
    ):
        findings.append(("deny", f"{control} é editado pela pessoa, não pelo agente (núcleo fixo do AIFW)"))
    elif control:
        findings.append(("ask", f"changes the AIFW control file {control}"))
    elif scope := outside_plan(root, policy, tool_name, tool_input):
        findings.append(("ask", scope))
    if request.get("forges"):
        findings.append(
            (
                "deny",
                "runs the AIFW hook or a new Claude session with a message the agent wrote, which could pass "
                "for the person's reply; test the hook through pytest",
            )
        )
    elif request.get("approval"):
        findings.append(
            (
                "deny",
                "approvals must be run by the person approving, in their own terminal (the CLI refuses the agent shell)",
            )
        )
    if not findings:
        return None
    level = "deny" if any(level == "deny" for level, _ in findings) else "ask"
    return level, [reason for _, reason in findings]


REQUEST_APPROVAL = re.compile(
    AIFW_COMMAND + r"\s+spec\s+request-approval\s+(?:-\S+\s+)*['\"]?([a-z][a-z0-9-]*)",
    re.IGNORECASE,
)


def approval_owner(root, change_id):
    """Where the hook keeps which chat session asked for the change's approval (ADR-0037)."""
    return Path(root) / ".aifw/runs/approvals" / f"{change_id}.session"


def session_name(payload):
    return re.sub(r"[^A-Za-z0-9_-]", "", str(payload.get("session_id") or ""))[:80] or "unknown"


def awaiting_reply(root, payload):
    """The change whose plan this session put to the person and that still waits for the reply."""
    from .specs import APPROVAL_REQUEST

    pending = sorted((Path(root) / ".aifw/changes/active").glob(f"*/{APPROVAL_REQUEST}"))
    asked = requested_here(root, payload) if pending else None  # nothing to read without a request
    return next((p.parent.name for p in pending if asked(p.parent.name) and not approved(p.parent)), None)


def approved(folder):
    """A change already approved (in the terminal) waits for no reply; an unreadable one still waits."""
    try:
        return bool((read_yaml(folder / "change.yaml") or {}).get("approval"))
    except Exception:  # noqa: BLE001 - a broken change.yaml keeps the freeze, never lifts it
        return False


def pre_tool_use(root, payload):
    # The agent stays frozen until the person answers the plan; slash commands and automatic messages are not answers.
    waiting = awaiting_reply(root, payload)
    tool = payload.get("tool_name", "")
    # Tools that only talk to the person stay free: they carry the question, not the work (ADR-0056).
    talks = tool.startswith("mcp__hearthbot__") or tool in {
        "AskUserQuestion",
        "mcp__claude-code-remote__send_message",
    }
    if waiting and not talks:
        return dict(
            hookSpecificOutput=dict(
                hookEventName="PreToolUse",
                permissionDecision="deny",
                permissionDecisionReason=(
                    f"AIFW: o plano da mudança {waiting} aguarda a resposta da pessoa; pare aqui e "
                    "espere, nenhuma ferramenta roda até ela responder (ADR-0037)"
                ),
            )
        )
    try:
        # A reviewer's write is denied before the policy is read, so a broken policy cannot soften it.
        reason = (
            reviewer_change(root, payload) or session_edit(root, payload) or delegation_gap(root, payload)
        )
        result = (
            ("deny", [reason])
            if reason
            else evaluate(
                root, payload.get("tool_name", ""), payload.get("tool_input") or {}, payload.get("cwd")
            )
        )
    except Exception as error:  # noqa: BLE001 - a broken policy must reach the human, not pass silently
        result = "ask", [f"AIFW hook could not evaluate the policy: {error}"]
    command = str((payload.get("tool_input") or {}).get("command") or "")
    asking = REQUEST_APPROVAL.search(command) if payload.get("tool_name") in SHELL_TOOLS else None
    if asking and (result is None or result[0] != "deny"):
        # Kept now, not by the async PostToolUse, so the freeze holds from the very next call.
        owner = approval_owner(root, asking.group(1))
        owner.parent.mkdir(parents=True, exist_ok=True)
        owner.write_text(session_name(payload), encoding="utf-8")
    if result is None:
        return None
    level, reasons = result
    try:  # which actions still reach the person, to find prompts worth removing
        from .context import redact

        detail = payload.get("tool_input") or {}
        target = redact(str(detail.get("command") or detail.get("file_path") or ""))
        append(
            root, payload, dict(at=now(), tool="Ask", decision=level, reasons=reasons, target=target[:2000])
        )
    except Exception:  # noqa: BLE001 - logging never changes the decision
        pass
    return dict(
        hookSpecificOutput=dict(
            hookEventName="PreToolUse",
            permissionDecision=level,
            permissionDecisionReason="AIFW: " + "; ".join(reasons),
        )
    )


def run_log(root, payload):
    return Path(root) / ".aifw/runs" / f"{session_name(payload)}.jsonl"


def failed(payload):
    if payload.get("hook_event_name") == "PostToolUseFailure":
        return True
    response = payload.get("tool_response")
    if isinstance(response, dict):
        code = next((response[k] for k in ("exit_code", "exitCode", "returnCode") if k in response), 0)
        return bool(code) or bool(response.get("interrupted"))
    return False


def record(root, payload):
    """Append the tool call to the session log; it feeds the Stop check, impasse hints and `aifw runs`."""
    from .context import redact

    tool, tool_input = payload.get("tool_name", ""), payload.get("tool_input") or {}
    entry = dict(at=now(), tool=tool, ok=not failed(payload))
    if tool in SHELL_TOOLS:
        raw = tool_input.get("command", "")
        command = redact(raw)[:300]
        entry.update(command=command, verification=runs_tests(raw))
        if entry["verification"] and entry["ok"] and not verification_visible(raw):
            entry.update(ok=None, masked=True)
        if entry["verification"] and entry["ok"]:
            entry.update(baseline(root))
    elif tool in EDIT_TOOLS:
        path = Path(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
        path = (path if path.is_absolute() else Path(root) / path).resolve()
        inside = path.is_relative_to(Path(root).resolve())
        entry["file"] = path.relative_to(Path(root).resolve()).as_posix() if inside else "<outside project>"
    return append(root, payload, entry)


def append(root, payload, entry):
    append_jsonl(run_log(root, payload), entry)
    return entry


def baseline(root):
    """What a verification or the session start saw: the changed files and the commit under them."""
    head = git(root, "rev-parse", "--verify", "-q", "HEAD").stdout.strip()
    return dict(tree=tree_state(root), **(dict(head=head) if head else {}))


def tree_state(root):
    """Content hash of every changed or untracked file of the project, from git; None without git."""
    listed = git_lines(root, "status", "--porcelain=v1", "--untracked-files=all")
    if listed is None:
        return None
    # git lists paths from the repository top; the project may be a subfolder of it.
    prefix = git(root, "rev-parse", "--show-prefix").stdout.strip()
    paths = {
        item[3 + len(prefix) :]
        for item in listed
        if len(item) > 3 and item[2] == " " and item[3:].startswith(prefix)
    }
    state = {}
    for path in sorted(p for p in paths if not p.startswith(".aifw/")):
        state[path] = file_hash(root, path)
    return state


def file_hash(root, path):
    file = Path(root) / path
    try:
        return sha256(file.read_bytes()).hexdigest() if file.is_file() else "absent"
    except OSError:  # a file held open by another program (a database in use)
        return "unreadable"


def code_path(file):
    return (
        bool(file)
        and not file.startswith(("docs/", ".aifw/", "<"))
        and not file.endswith((".md", ".txt", ".rst"))
    )


def code_edit(entry):
    return code_path(entry.get("file", ""))


def unverified_edits(entries):
    """Code files edited after the last successful verification command."""
    last_ok = max((i for i, e in enumerate(entries) if e.get("verification") and e.get("ok")), default=-1)
    return sorted({e["file"] for e in entries[last_ok + 1 :] if code_edit(e)})


def streak(entries, command):
    """Failures of this command since it last passed: a fix that works resets the count."""
    count = 0
    for e in entries:
        if e.get("command") == command and e.get("ok") is not None:
            count = 0 if e["ok"] else count + 1
    return count


def assessed_here(root, payload):
    """An `aifw change assess` of the main session sets its verdict: a recorded one is saved, a failure
    or another status counts as an unavailable assessor (so the command the denial names always unlocks),
    and a success without JSON (`--help`) leaves the verdict as it was (ADR-0053). Only a recorded one
    replaces a saved verdict (D1)."""
    try:
        command = str((payload.get("tool_input") or {}).get("command") or "")
        if payload.get("tool_name") not in SHELL_TOOLS or payload.get("agent_type"):
            return
        if not ASSESS_COMMAND.search(command):
            return
        response = payload.get("tool_response")
        stdout = response.get("stdout") if isinstance(response, dict) else response
        try:
            result = json.loads(str(stdout or ""))
        except ValueError:
            result = None
        if failed(payload):
            result = dict(status="unavailable", reason="aifw change assess failed")
        elif not isinstance(result, dict):
            return
        elif result.get("status") != "recorded":
            result = dict(status="unavailable", reason=str(result.get("reason") or result.get("status")))
        # a recorded verdict replaces on purpose (D1); a failure only fills a session that has none
        save_verdict(root, payload, result, replace=result.get("status") == "recorded")
    except Exception:  # noqa: BLE001 - a verdict that cannot be saved only leaves the guard asking for one
        pass


def post_tool_use(root, payload):
    assessed_here(root, payload)
    entry = record(root, payload)
    if entry["ok"] is not False or not entry.get("verification"):
        return None
    failures = streak(read_log(run_log(root, payload)), entry["command"])
    if failures < 2 or any(c["state"] != "RESOLVED" for c in load_cases(root)):
        return None
    return dict(
        hookSpecificOutput=dict(
            hookEventName=payload.get("hook_event_name", "PostToolUse"),
            additionalContext=(
                f"AIFW: `{entry['command']}` failed {failures} times in a row. "
                "Before another fix, open an impasse case with `aifw impasse open --id <slug> --impact <level>` "
                "and record each distinct attempt with `aifw impasse attempt`."
            ),
        )
    )


def stop(root, payload):
    if awaiting_reply(root, payload):
        return None  # every tool is denied until the person answers the plan: no test can run
    entries = read_log(run_log(root, payload))
    last = next((e for e in reversed(entries) if e.get("tree") is not None), None)
    current = tree_state(root) if last is not None else None
    if current is not None:
        # git sees edits made by any route: Edit, scripts, sed -i, generators.
        # Compare content, not membership: a commit cleans files without changing them.
        tree = last["tree"]
        committed = (
            git_lines(root, "diff", "--name-only", "--relative", last["head"], "HEAD")
            if "head" in last
            else None
        )
        pending = sorted(
            p
            for p in set(tree) | set(current) | set(committed or ())
            if code_path(p) and tree.get(p) != file_hash(root, p)
        )

    else:
        pending = unverified_edits(entries)
    if not pending:
        return None
    if payload.get("stop_hook_active"):
        # Claude Code lets a second stop through; the record makes `aifw runs show` report it.
        append(root, payload, dict(at=now(), tool="Stop", unverified=pending[:20]))
        return None
    masked = any(e.get("masked") for e in entries)
    return dict(
        decision="block",
        reason=(
            "AIFW: code changed after the last successful verification ("
            + ", ".join(pending[:5])
            + "). Run the tests or `aifw validate` before concluding, or state explicitly why they do not apply."
            + (
                " A test command ending in | ; || or & hides its exit status; run it on its own or with && only."
                if masked
                else ""
            )
        ),
    )


def session_start(root, payload):
    from .intake import assess_intake

    runs = Path(root) / ".aifw/runs"
    for old in runs.glob("*.jsonl"):
        if time.time() - old.stat().st_mtime > RUN_RETENTION_DAYS * 86400:
            old.unlink()
    entry = dict(at=now(), tool="SessionStart")
    # resume, clear and compact restart the same session: a new baseline would forgive its unverified edits
    if not any(e.get("tree") is not None for e in read_log(run_log(root, payload))):
        entry.update(baseline(root))
    append(root, payload, entry)
    lines = ["AIFW is enabled in this project; follow the aifw-workflow skill."]
    if not assess_intake(root)["complete"]:
        lines.append("Intake is incomplete: run `aifw intake status`.")
    lines += [f"Impasse {c['id']} is {c['state']}." for c in load_cases(root) if c["state"] != "RESOLVED"]
    from .assessment import pending_notices

    lines += pending_notices(root)
    for file in sorted((Path(root) / ".aifw/changes/active").glob("*/change.yaml")):
        try:
            change = read_yaml(file)
            meta = change.get("metadata", {})
            lines.append(f"Active change {meta.get('id')} ({meta.get('level')}, {change.get('status')}).")
        except Exception:  # noqa: BLE001 - one broken change.yaml must not hide the rest of the context
            lines.append(f"Active change {file.parent.name} has an unreadable change.yaml.")
    return dict(hookSpecificOutput=dict(hookEventName="SessionStart", additionalContext="\n".join(lines)))


def requested_here(root, payload):
    """Whether this chat session is the last one that asked for the change's approval."""
    session = session_name(payload)

    def asked(change_id):
        try:
            return approval_owner(root, change_id).read_text(encoding="utf-8").strip() == session
        except (OSError, ValueError):  # a missing or garbled owner file is no request of this session
            return False

    return asked


PROJECT_CARD_RULE = (
    "AIFW: esta sessão é uma thread do Claude Projects (ADR-0049, ADR-0051). Se a sessão tem a ferramenta de "
    "card de decisão do projeto (`request_decision` ou `ask_decision`), todo pedido de aprovação (plano L2/L3 "
    "antes de `aifw spec request-approval`, e cada confirmação que a skill exige) sobe primeiro como card de "
    'decisão, com a opção recomendada "Sim, aprovar ..." e a outra "Não, ajustar ...", e o toque vale como a '
    "resposta da pessoa. Sem a ferramenta (thread do Remote Control), pergunte no chat da thread e o coordenador "
    'leva o pedido ao chat principal: o "sim" vale digitado na thread ou repassado pelo coordenador com a '
    "mensagem da pessoa citada pelo servidor. O toque num card do próprio coordenador chega só como texto dele "
    'e não aprova nada: o coordenador deve pedir à pessoa que digite "sim".'
)


def user_prompt(root, payload):
    """The person's message, before the agent sees it.

    It records the approval of a plan awaiting it (ADR-0037): only this hook writes it, from the
    person's own words. With the task assessment on, it hands the agent the execution path; a
    failure only says so, and the request goes on as usual.
    """
    from .assessment import AUTOMATIC_PROMPT, assess, enabled, is_request, kept_context, path_context
    from .channel import WAKE, instant, person_message, task_text, wake_sent_at
    from .context import redact
    from .specs import APPROVAL_REQUEST, approving, record_chat_approval, requested_at

    prompt = (payload.get("prompt") or "").strip()
    asked = requested_here(root, payload)
    # In a Claude Projects thread or Remote Control the person's words arrive inside an envelope; only the
    # envelopes of channel.py count, never a message from another agent (ADR-0048).
    raw = prompt
    pending = requested_at(root, asked)
    relayed = person_message(prompt, pending)
    task = relayed if relayed is not None else (task_text(raw) or prompt)
    # a wake sent before the request was made is late: the person had not seen the plan (ADR-0053)
    sent, floor = (wake_sent_at(raw), instant(pending)) if relayed is not None and pending else (None, None)
    late = bool(sent and floor and sent < floor)
    where = "no chat do Claude Code"
    if relayed is not None:
        prompt, where = relayed, "no chat do projeto (Claude Projects ou Remote Control)"
    context = []
    if relayed is not None:
        context.append(PROJECT_CARD_RULE)
    # only the person's own messages approve; a slash command is not an answer and leaves the request waiting
    # a relayed message that is no approval may be about something else (the server attaches any message of
    # the person), so it leaves the request alone; only a wake or typed chat cancels (ADR-0051)
    unrelated = relayed is not None and not WAKE.match(raw) and not approving(relayed)
    approved = False
    if not (prompt.startswith("/") or AUTOMATIC_PROMPT.match(prompt) or unrelated or late):
        try:
            reply = record_chat_approval(root, prompt, now(), asked, where)
        except AifwError as error:
            context.append(f"AIFW: a aprovação não foi registrada: {error}")
        else:
            approved = bool(reply and reply.get("approved"))
            if approved:
                context.append(
                    f"AIFW: aprovação da mudança {reply['approved']} registrada a partir da mensagem da pessoa."
                )
            elif reply:
                context.append(
                    f"AIFW: a resposta não aprovou o plano de {', '.join(reply['dropped'])}; o pedido foi "
                    "cancelado. Ajuste o plano se for o caso e peça de novo com `aifw spec request-approval`."
                )
            elif approving(prompt) and any(
                not approval_owner(root, request.parent.name).exists()
                for request in (Path(root) / ".aifw/changes/active").glob(f"*/{APPROVAL_REQUEST}")
            ):  # the hook never saw the request command, so no session owns it
                context.append(
                    "AIFW: há um pedido de aprovação que não é desta sessão; a resposta não aprovou nada. "
                    "Peça de novo com `aifw spec request-approval <id>`."
                )
    # Slash commands, short replies and automatic messages (subagent reports, other sessions) are not
    # tasks, and their text must not leave the machine.
    # A relay or wake with no approval pending is still a task: its text is assessed, never approves (ADR-0053).
    # The reply that approves a plan is no new task (D1).
    if is_request(task) and enabled(root, "tasks") and not approved:
        try:
            result = assess(root, redact(task)[:4000], use_diff=True, source="prompt")
        except Exception as error:  # noqa: BLE001 - the request goes on, with the reason, whatever failed
            result = dict(status="unavailable", reason=str(error) or type(error).__name__)
        try:
            held = save_verdict(root, payload, result)
        except OSError:  # the delegation guard then asks for `aifw change assess`
            held = result
        if result.get("status") != "recorded" or held.get("path") == result.get("path"):
            context.append(path_context(result))
        if held.get("status") == "recorded" and held.get("path") != result.get("path"):
            context.append(kept_context(held["path"], result.get("path")))
    if not context:
        return None
    return dict(
        hookSpecificOutput=dict(hookEventName="UserPromptSubmit", additionalContext="\n".join(context))
    )


HANDLERS = {
    "UserPromptSubmit": user_prompt,
    "PreToolUse": pre_tool_use,
    "PostToolUse": post_tool_use,
    "PostToolUseFailure": post_tool_use,
    "Stop": stop,
    "SessionStart": session_start,
}


def handle(payload):
    event, root = payload.get("hook_event_name") or "PreToolUse", None
    try:
        root = find_root(payload.get("cwd") or Path.cwd())
        handler = HANDLERS.get(event)
        return handler(root, payload) if root and handler else None
    except Exception as error:  # noqa: BLE001 - a crash would read as "aifw-hook not installed"
        from .context import redact

        problem = redact(f"{type(error).__name__}: {error}")
        if event == "PreToolUse":  # the person sees the error and decides (D3)
            return dict(
                hookSpecificOutput=dict(
                    hookEventName="PreToolUse",
                    permissionDecision="ask",
                    permissionDecisionReason=f"AIFW: o hook falhou ({problem}); confirme antes de seguir",
                )
            )
        try:  # the trace `aifw runs show` reads; logging never breaks the session
            append(root, payload, dict(at=now(), tool="HookError", event=event, error=problem[:2000]))
        except Exception:  # noqa: BLE001
            pass
        return None


def main():
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")
    for stream in (sys.stdout, sys.stderr):  # Claude Code reads UTF-8 whatever the system code page is
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(payload, dict):
        return 0
    output = handle(payload)
    if output:
        print(json.dumps(output, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


def summarize_runs(root, session=None):
    """Behavior actually recorded in session logs, checked against the AIFW workflow rules."""
    logs = sorted((Path(root) / ".aifw/runs").glob("*.jsonl"), key=lambda f: f.stat().st_mtime)
    if session == "latest":
        logs = logs[-1:]
    elif session:
        logs = [f for f in logs if f.stem == session]
    has_cases = bool(load_cases(root))
    summaries = []
    for file in logs:
        entries = read_log(file)
        failures = {}
        for e in entries:
            if e.get("verification") and e["ok"] is False:
                failures[e["command"]] = failures.get(e["command"], 0) + 1
        streaks = {command: streak(entries, command) for command in failures}
        # Findings break the workflow rules; notes are for review (control edits were confirmed by a person).
        findings, notes = [], []
        last_ok = max((i for i, e in enumerate(entries) if e.get("verification") and e.get("ok")), default=-1)
        ignored = sorted(
            {f for e in entries[last_ok + 1 :] if e.get("tool") == "Stop" for f in e["unverified"]}
        )
        if ignored:
            findings.append(
                "a turn ended with unverified code despite the Stop warning: " + ", ".join(ignored[:5])
            )
        repeated = sorted(c for c, n in streaks.items() if n >= 2)
        if repeated and not has_cases:
            findings.append("repeated failures without an impasse case: " + "; ".join(repeated[:3]))
        pending = unverified_edits(entries)
        if pending:
            notes.append("code changed after the last successful verification: " + ", ".join(pending[:5]))
        control = sorted(
            {e["file"] for e in entries if e.get("file") and any(c in e["file"] for c in CONTROL)}
        )
        if control:
            notes.append("AIFW control files edited: " + ", ".join(control))
        summaries.append(
            dict(
                session=file.stem,
                calls=len(entries),
                edits=sum(1 for e in entries if code_edit(e)),
                verifications=sum(1 for e in entries if e.get("verification")),
                failedVerifications=sum(failures.values()),
                findings=findings,
                notes=notes,
                status="warning" if findings else "pass",
            )
        )
    return summaries
