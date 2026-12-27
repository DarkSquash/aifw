"""Role subagents in the hook: what reviewers may do, the task assessor's verdict and the delegation cascade."""

import json
import os
from pathlib import Path
import re

from .common import gitbash_path, now
from .hook_control import (
    EDIT_TOOLS,
    PATH_PARAMS,
    PUNCTUATION,
    SHELL_TOOLS,
    TARGETED,
    destinations,
    edit_target,
    expand,
    session_name,
    shell_items,
    targets_a_path,
    variables,
)
from .shell import (
    DELETERS,
    INTERPRETERS,
    READABLE_INLINE,
    SHELLS,
    analyze,
    git_folder,
    git_requests,
    git_subcommand,
    inline_code,
    join_folder,
    program,
    program_at,
    segment_requests,
    wrapped_git,
)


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
    target = Path(gitbash_path(match[2]))
    target = (target if target.is_absolute() else Path(cwd or base) / target).resolve()
    return target.is_relative_to(base) and bool(
        SCREENS_DIR.fullmatch(target.relative_to(base).as_posix().lower())
    )


# Opaque code still runs, so the adversary can prove a finding with a probe; what it does is not read.
REVIEWER_KINDS = {"read-only", "external-read", "secret-read", "opaque"}
# These change the project only when they land in it (ADR-0096).
LOCAL_KINDS = {"filesystem-write", "git-local", "commit"}
# The variables that move git to another repository, as the options that do the same.
GIT_PLACES = {"git_dir": "--git-dir", "git_work_tree": "--work-tree"}
GIT_VARIABLE = re.compile(r"(GIT_DIR|GIT_WORK_TREE)=(.*)", re.IGNORECASE | re.DOTALL)
# Options that make `git fetch` rewrite local refs, the history depth or run a program.
FETCH_REWRITES = (
    "--force", "--prune-tags", "--depth", "--deepen", "--unshallow", "--shallow-since", "--shallow-exclude",
    "--update-head-ok", "--update-shallow", "--refmap", "--stdin", "--set-upstream", "--upload-pack",
)  # fmt: skip
# Options whose value is no path, and writers that only write what they name.
NOT_PATHS = {
    "truncate": {"-s", "--size"},
    "touch": {"-d", "-t", "--date"},
    "mkdir": {"-m", "--mode"},
    "new-item": {"-itemtype", "-type", "-value", "-erroraction"},
    "remove-item": {"-erroraction", "-filter", "-include", "-exclude"},
    "move-item": {"-erroraction", "-filter", "-include", "-exclude"},
}
NAMED_ONLY = {"new-item", "ni", "md", "remove-item", "ri", "del", "erase", "rmdir", "rd", "move-item", "mi"}
FILE_MODE = re.compile(r"[0-7]{3,4}|[ugoa]*[-+=][rwxXst]*(,[ugoa]*[-+=][rwxXst]*)*")


def reviewer_change(root, payload):
    """Why a reviewer subagent may not make this call: it would change the project."""
    if payload.get("agent_type") not in REVIEWERS:
        return None
    tool_name, tool_input = payload.get("tool_name", ""), payload.get("tool_input") or {}
    if tool_name in EDIT_TOOLS:
        base = Path(root).resolve()
        target = edit_target(root, tool_input)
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
        # Code that only names the network sends nothing the hook can see (ADR-0096).
        kinds = {r["kind"] for r in writes if not (r["kind"] == "external-write" and r.get("code"))}
        local = bool(kinds & LOCAL_KINDS)
        if kinds - REVIEWER_KINDS - LOCAL_KINDS or writes_project(root, command, payload.get("cwd"), local):
            return (
                "a reviewer subagent does not write files in the project, commit or change its repository; "
                "read, test or probe instead; save temporary files outside the project"
            )
    return None


def lands_inside(root, cwd, folder, word, holds=False):
    """Whether a destination, taken from the folder a `cd` left, is in the project (or holds it)."""
    base = Path(root).resolve()
    path = Path(gitbash_path(os.path.expanduser(word)))
    if not path.is_absolute():
        if folder is None:
            return False  # the hook cannot tell the folder: the session compares the project afterwards
        path = Path(cwd or root) / gitbash_path(os.path.expanduser(folder)) / path
    try:
        path = path.resolve()
    except (OSError, ValueError):
        path = Path(os.path.abspath(path))
    return path.is_relative_to(base) or holds and base.is_relative_to(path)


def written_by(name, args):
    """The paths a writer writes; "." is the folder it runs in."""
    skipped = NOT_PATHS.get(name, set())
    args = [
        a
        for i, a in enumerate(args)
        if a.lower() not in skipped and (not i or args[i - 1].lower() not in skipped)
    ]
    if name == "chmod":
        args = [a for a in args if not FILE_MODE.fullmatch(a)]
    named = [a for a in args if not a.startswith("-")]
    if name in TARGETED - {"tee"} and targets_a_path(name, args):
        return [v for a, v in zip(args, args[1:]) if a.lower() in PATH_PARAMS] or args[:1]
    if name in NAMED_ONLY:
        return named or ["."]
    if name == "find" and "-delete" in args and not {"-exec", "-execdir"} & set(args):
        return args[: next((i for i, a in enumerate(args) if a[:1] in "-(!"), len(args))] or ["."]
    if (
        name == "unzip"
        or name == "tar"
        and args
        and ("x" in args[0] and args[0][:2] != "--" or "--extract" in args)
    ):
        flags = {"-d"} if name == "unzip" else {"-C", "--directory"}
        if into := [v for a, v in zip(args, args[1:]) if a in flags]:
            return into
    known = destinations(name, args)
    if known is None:  # a writer the hook does not know: its arguments and its folder
        return [*named, "."]
    return known[0] or ["."]


def git_places(args, at, sub, folders, values):
    """(folder, path) of each thing a local git command may write."""
    options = [(expand(a, values) or [a])[0] for a in args[:at]]
    there = git_folder([o for o in options if not o.startswith(("--git-dir", "--work-tree"))])
    moved = [join_folder(f, there) for f in folders]
    named = {}
    for i, option in enumerate(options):
        key, equals, value = option.partition("=")
        if key in {"--git-dir", "--work-tree"}:
            named[key] = value if equals else "".join(options[i + 1 : i + 2])
    paths = list(named.values())
    if len(named) < 2 and (named or sub != "init"):
        paths.append(".")  # the other half is found from the folder it runs in
    elif not named:
        rest = [a for a in args[at + 1 :] if not a.startswith("-")]
        paths = rest[-1:] or ["."]
    return [(f, p) for f in moved for p in paths]


def fetch_only(options, args):
    """Whether `git fetch` only updates what tracks the remote."""
    if {"-c", "--config-env"} & set(options):
        return False  # a configured refspec may point anywhere
    for arg in args:
        name = arg.split("=", 1)[0]
        if re.fullmatch(r"-[a-zA-Z]*[fPu][a-zA-Z]*", name):
            return False
        if name.startswith("--") and name != "--prune" and any(o.startswith(name) for o in FETCH_REWRITES):
            return False  # git accepts a unique prefix of a long option
    # after the repository, `src:dst` writes the local ref `dst`
    return not any(":" in ref for ref in [a for a in args if not a.startswith("-")][1:])


def writes_project(root, command, cwd, local, known=()):
    """Whether a readable destination of the command, or its git, changes the project.

    `local` says the command as a whole writes files or git: when no segment shows where, it counts.
    """
    walked = shell_items(command, cwd, known)
    if walked is None:
        return False  # unreadable is opaque, which reviewers run
    groups, values = walked
    values.setdefault("pwd", ["."])  # the folder the segment runs in
    located = False
    for item in (i for group in groups for i in group):
        lead, places = item["lead"], [(f, t) for f in item["folders"] for t in item["targets"]]
        lowered = [w.lower() for w in item["words"]]  # PowerShell ignores case
        if "".join(lead[:1]).lower() == "foreach" and "in" in lowered:  # the list binds like a `for`
            words = item["words"]
            close = next((i for i, w in enumerate(words) if w.startswith(")")), len(words))
            listed = words[lowered.index("in") + 1 : close]
            listed = [w for w in listed if w != "@" and not set(w) <= PUNCTUATION]  # `@('a', 'b')`
            items = [[]]  # the words between commas; a quoted one with a space is still one word
            for word in listed:
                for i, part in enumerate(word.split(",")):
                    items += [[]] if i else []
                    items[-1] += [part] if part else []
            # one word is a literal or a variable; more is a command, whose values the hook cannot tell
            found = [entry[0] if len(entry) == 1 else None for entry in items if entry]
            for var in variables(lead[1]):
                values.setdefault(var, []).extend(found)
            lead = [w for w in words[close + 1 :] if not set(w) <= PUNCTUATION]
        name, args = program(lead)
        located = located or bool(places)
        for word in lead[: program_at(lead)]:  # `env GIT_DIR=x git`, `env GIT_DIR=x bash -c`
            if match := GIT_VARIABLE.fullmatch(word):
                values.setdefault(match[1].lower(), []).append(match[2])
        moved = [(key, v) for key in GIT_PLACES for v in values.get(key, [])] if name == "git" else []
        if name == "git" and (moved or not wrapped_git(item["words"])):
            sub, at = git_subcommand(args)
            if LOCAL_KINDS & {r["kind"] for r in git_requests(args)}:
                located = True
                if sub != "fetch" or not fetch_only(args[:at], args[at + 1 :]):
                    options = []
                    for key, value in moved:
                        paths = [] if value is None else expand(value, values)
                        if not paths:
                            return True  # a repository the hook cannot tell
                        places += [(f, p) for f in item["folders"] for p in paths]
                        options += [f"{GIT_PLACES[key]}={p}" for p in paths]
                    every = [*options, *args]
                    places += git_places(every, at + len(options), sub, item["folders"], values)
        elif name in READABLE_INLINE:
            located = (
                True  # Python or JavaScript does not say where it writes: the session compares afterwards
            )
        elif name in SHELLS and (code := inline_code(name, args, [a.lower() for a in args])) is not None:
            found = segment_requests(lead, item["piped"], [], 0, cwd)
            writes = any(r["kind"] in LOCAL_KINDS and not r.get("unknown") for r in found)
            located = located or writes
            for folder in item["folders"]:
                start = None if folder is None else os.path.join(cwd or root, gitbash_path(folder))
                if start and writes_project(root, code, start, writes, values):
                    return True
        elif lead:
            found = segment_requests(lead, item["piped"], [], 0, cwd)
            heredoc = "<<" in item["words"] and name in SHELLS | INTERPRETERS
            if heredoc or any(r["kind"] in LOCAL_KINDS and not r.get("unknown") for r in found):
                located = True
                places += [(f, w) for f in item["folders"] for w in written_by(name, args)]
        holds = name in DELETERS | {"mv", "find"}
        for folder, word in places:
            if any(lands_inside(root, cwd, folder, w, holds) for w in expand(word, values)):
                return True
    return local and not located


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
