"""Which file a tool call writes, and whether it lands in an approved plan or in the hook's fixed core.

The lowest of the hook modules: hook_roles, hook_session and hooks import from it.
"""

from fnmatch import fnmatch
from itertools import islice
import json
from pathlib import Path
import re

from .common import parse_yaml, read_yaml
from .permissions import load_permission_policy
from .shell import analyze, git_subcommand, program, segments, split_heredocs

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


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


def session_name(payload):
    return re.sub(r"[^A-Za-z0-9_-]", "", str(payload.get("session_id") or ""))[:80] or "unknown"
