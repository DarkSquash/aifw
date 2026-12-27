"""Which file a tool call writes, and whether it lands in an approved plan or in the hook's fixed core.

The lowest of the hook modules: hook_roles, hook_session and hooks import from it.
"""

from fnmatch import fnmatch
from itertools import islice
import json
import os
from pathlib import Path, PureWindowsPath
import posixpath
import re

from .common import gitbash_path, parse_yaml, read_yaml
from .permissions import load_permission_policy
from .shell import (
    BLOCK,
    CHANGES_FOLDER,
    EMBEDDED,
    LEADERS,
    edits_files,
    git_subcommand,
    glue_hash,
    join_folder,
    program,
    readings,
    segment_requests,
    split_embedded,
    split_heredocs,
    TOPLEVEL,
)

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


SHELL_TOOLS = {"Bash", "PowerShell", "Monitor"}  # Monitor runs a shell command in the background
NON_WRITING_GIT = {"add", "commit", "push", "fetch"}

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
        path = Path(gitbash_path(pattern))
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
        except Exception:  # noqa: BLE001 - an unreadable change.yaml is no approval, never takes the hook down
            continue
        try:
            tasks = (read_yaml(folder / "tasks.yaml") or {}).get("tasks") or []
            plans[folder.name.lower()] = [str(p) for t in tasks for p in t.get("paths") or []]
        except Exception:  # noqa: BLE001 - an approved change with an unreadable plan keeps the rule, with no paths
            plans[folder.name.lower()] = []
    return plans


def edit_target(root, tool_input):
    """The resolved absolute path an edit tool writes; a relative one is taken from the project root."""
    target = Path(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
    return (target if target.is_absolute() else Path(root) / target).resolve()


def edited_file(root, tool_input):
    """The project-relative, lowercase path an edit tool writes, or None outside the project."""
    base = Path(root).resolve()
    target = edit_target(root, tool_input)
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


PUNCTUATION = set("();<>|&{}")
CLOSERS = {"done", "fi", "esac"}
ASSIGNED = re.compile(r"\$?(?:(?:env|script|global|local):)?(\w+)\+?=(.*)", re.DOTALL | re.IGNORECASE)
DECLARERS = {"export", "declare", "local", "readonly", "typeset"}
VARIABLE = re.compile(
    r"\$(?:\{[!#]?(?:(?:env|script|global|local|using):)?(\w+)[^{}]*\}|(?:(?:env|script|global|local|using):)?(\w+))",
    re.IGNORECASE,
)
POPS_FOLDER = {"popd", "pop-location"}
# Writers whose arguments say where they write; any other one counts whole (ADR-0096).
ALL_ARGS = {"mv", "rm", "touch", "mkdir", "tee", "truncate", "chmod"}
LAST_ARG = {"cp", "copy-item", "install", "ln"}
VALUED_PARAMS = {"-filter", "-include", "-exclude", "-credential", "-erroraction"}
# A file copied or moved into one of these folders takes its own name there: it may be a core file.
CONTROL_FOLDER = re.compile(r"(^|/)\.(aifw|claude|git|husky)(/|$)", re.IGNORECASE)
# The files of the fixed core, and the folders that are core themselves when copied into the project.
CORE_NAME = re.compile(r"change\.yaml|approval\.md|validation\.json|settings[\w.*-]*\.json", re.IGNORECASE)
SEARCHERS = {"grep", "egrep", "fgrep", "rg"}
SEARCH_VALUED = {
    "-e", "--regexp", "-f", "--file", "-g", "--glob", "--include", "--exclude", "--exclude-dir",
    "-m", "-A", "-B", "-C", "-t", "-T", "--type",
}  # fmt: skip


def variables(text):
    return [(m[1] or m[2]).lower() for m in VARIABLE.finditer(text)]


def expand(word, values, depth=0):
    """The word with the variables the command itself assigns; [] when the hook cannot tell."""
    found = VARIABLE.search(word)
    if not found:
        return [] if any(mark in word for mark in ("$", "`", EMBEDDED, BLOCK)) else [word]
    if depth > 4:
        return []
    out = []
    for value in values.get((found[1] or found[2]).lower(), [])[:8]:
        if value is not None:
            out += expand(word[: found.start()] + value + word[found.end() :], values, depth + 1)
    return out[:16]


def assignments(words):
    """(names and values the segment assigns, the words that still run)."""
    i, found = 0, []
    if words[:1] and words[0] in DECLARERS:
        i = 1
        while i < len(words) and words[i].startswith("-"):
            i += 1
    if words[i + 1 : i + 2] in (["="], ["+="]) and words[i].startswith("$"):  # PowerShell `$f = x`
        rest = words[i + 2 :]
        names = variables(words[i])
        return [(n, rest[0] if len(rest) == 1 else None) for n in names], rest if len(rest) > 1 else []
    while i < len(words) and (match := ASSIGNED.fullmatch(words[i])):
        found.append((match[1].lower(), match[2]))
        i += 1
        if words[i - 1].startswith("$") and i < len(words):  # `$x=Remove-Item f` runs the command
            return found, [match[2], *words[i:]]
    return found, words[i:]


def sed_runs(script):
    """Whether a sed script writes a file or runs a command: w, W, e, or those flags of `s`."""
    i, end = 0, len(script)

    def past(delimiter, i):  # just after the next unescaped delimiter
        while i < end and script[i] != delimiter:
            i += 2 if script[i] == "\\" else 1
        if i >= end:
            raise ValueError
        return i + 1

    try:
        while i < end:
            char = script[i]
            i += 1
            if char in "wWe":
                return True
            if char == "/":  # an address, and its I and M modifiers
                i = past("/", i)
                while script[i : i + 1] in ("I", "M"):
                    i += 1
            elif char == "\\":  # \cREGEXc
                i = past(script[i], i + 1)
            elif char in "sy":
                delimiter = script[i]
                i = past(delimiter, past(delimiter, i + 1))
                flags = re.match(r"[0-9gpiImMwe]*", script[i:])[0] if char == "s" else ""
                if "w" in flags or "e" in flags:
                    return True
                i += len(flags)
            elif char in "#aicrR:btT":  # text, a file to read or a label: not commands
                stop = re.compile("[\n;]" if char in ":btT" else "\n").search(script, i)
                i = stop.end() if stop else end
    except (ValueError, IndexError):
        return True  # a script the hook cannot follow
    return False


def sed_files(args):
    """The files `sed -i` rewrites: every argument but the script; None when the hook cannot tell."""
    args = [a for a in args if a]  # `sed -i ''` of macOS
    files, scripts, i = [], [], 0
    while i < len(args):
        arg = args[i]
        if arg == "--":
            files += args[i + 1 :]
            break
        if re.fullmatch(r"--fi(le?)?(=.*)?|-[nErsuz]*f.*", arg):
            return None  # the script is in a file the hook does not read
        if match := re.fullmatch(r"--e[a-z]*(?:=(.*))?|-[nErsuz]*e(.*)", arg):
            script = match[1] or match[2]
            if not script:
                i += 1
                script = "".join(args[i : i + 1])
            scripts.append(script)
        elif not arg.startswith("-"):
            files.append(arg)
        i += 1
    if not scripts:
        scripts, files = files[:1], files[1:]
    # a script that is one variable is unknown: the whole command counts, and so what the variable holds
    if any(sed_runs(s) or re.fullmatch(r"\$\{?\w+\}?", s) for s in scripts):
        return None
    return files or None


def destinations(name, args):
    """(what a writer writes, what it brings into a destination folder), or None when it counts whole."""
    if name in {"echo", "printf"}:
        return [], None
    if name == "sed" and edits_files(name, args):
        files = sed_files(args)
        return None if files is None else (files, None)
    if name not in ALL_ARGS | LAST_ARG:
        return None
    operands, named, into, i, literal = [], [], None, 0, False
    while i < len(args):
        arg = args[i]
        i += 1
        if literal or not arg.startswith("-") or arg == "-":
            # PowerShell lists paths with commas and no space
            operands += [a for a in arg.split(",") if a] if name == "copy-item" else [arg.rstrip(",")]
            continue
        if arg == "--":
            literal = True
            continue
        target = re.fullmatch(r"(?i:-de[a-z]*|--target-directory)(?:[:=](.*))?", arg)
        if not target and name in {"cp", "install", "ln"}:
            target = re.fullmatch(r"-[rRafvpdnuils]*t(.*)", arg)
        if target:
            into = target[1] or "".join(args[i : i + 1])
            i += 0 if target[1] else 1
        elif name == "copy-item" and arg.lower() in VALUED_PARAMS:
            i += 1
        elif value := re.search(r"[:=](.+)", arg):
            named.append(value[1])
    if name in ALL_ARGS - {"mv"} or name == "install" and {"-d", "--directory"} & set(args):
        return operands + named + ([into] if into else []), None
    sources = operands if into else operands[:-1]
    dest = into or "".join(operands[-1:])
    if not dest:
        return None
    written = operands + named + ([into] if into else []) if name == "mv" else [dest, *named]
    certain = bool(into) or len(sources) > 1 or dest.endswith(("/", "\\")) or dest in {".", ".."}
    return written, (dest, sources, certain)


def shell_items(command, cwd=None, known=()):
    """(pipelines, values of the variables) of the command and of the code it embeds, None when unreadable.

    Each item carries its words, what runs after assignments and keywords, the redirection targets,
    the folders a `cd` may have left it in and the pipeline its block reads from.
    """
    kept, _ = split_heredocs(command)
    reads = readings(glue_hash(kept))
    try:
        _, bodies = split_embedded(kept)
    except ValueError:
        bodies = []  # a stray backtick: the command itself still reads
    if None in reads:
        return None
    groups, values = [], {name: list(found) for name, found in dict(known).items()}
    for parts in reads:
        group, feed, previous = [], None, ""  # feed: the group a running `while read` loop reads from
        here, old, stack, parens = [""], [""], [], []
        lost = []  # where the line still is when the `&&` chain of a `cd` did not get there
        for index, (words, op) in enumerate(parts):
            punctuation = "".join(w for w in words if set(w) <= PUNCTUATION)
            parens += [here] * punctuation.count("(")
            stripped, targets = split_redirects(words)
            lead = [w for w in stripped if not set(w) <= PUNCTUATION]
            while lead and lead[0] in LEADERS | CLOSERS:
                lead = lead[1:]
            assigns, lead = assignments(lead)
            item = dict(words=words, targets=targets, folders=here, piped=bool(group), reads=False)
            if lead[:1] == ["for"] and lead[2:3] == ["in"]:
                assigns, lead = [(lead[1].lower(), v) for v in lead[3:]] or [(lead[1].lower(), None)], []
            elif lead[:1] == ["read"]:
                assigns = [(w.lower(), None) for w in lead[1:] if re.fullmatch(r"[A-Za-z_]\w*", w)]
                item["reads"], lead = True, []
            for name, value in assigns:
                values.setdefault(name, []).append(value)
            item.update(lead=lead, names=[name for name, _ in assigns])
            first = words[0].lower()
            item["feed"] = feed if first not in LOOP_START else None
            if first in ("done", "}"):
                feed = None
            item["closes"] = first == "done"
            group.append(item)
            if len(group) > 1 and (first in BLOCK_CMDLETS or first.lstrip("({") in OPENERS):
                feed = group  # the block's body reads what this pipeline produced
            name, args = program(lead)
            if name in CHANGES_FOLDER | POPS_FOLDER:
                operands = [a for a in args if a == "-" or not a.startswith("-") and a.lower() != "/d"]
                if name in POPS_FOLDER:
                    new = stack.pop() if stack else [*here, ""]
                elif operands[:1] == ["-"]:
                    new = old
                else:
                    target = (operands or ["~"])[0].replace("\\", "/")
                    # `cd "$(git rev-parse --show-toplevel)"` stays in the same working tree
                    found = [""] if target == f"$({TOPLEVEL})" else expand(target, values) or [None]
                    new = [join_folder(f, t) for f in here for t in found]
                if name in {"pushd", "push-location"}:
                    stack.append(here)
                # `cd x || exit 1`: what follows runs only where the cd went
                leaves = (
                    op == "||"
                    and parts[index + 1 : index + 2]
                    and parts[index + 1][0][0].lower() in ("exit", "return")
                )
                # only the `&&` chain after it, or `cd x || exit`, proves the cd happened
                certain = (
                    (op == "&&" or leaves)
                    and previous not in ("||", "|", "|&")
                    and first not in LEADERS - {"("}
                )
                if certain and not leaves:
                    lost += here
                old, here = here, list(dict.fromkeys(new if certain else [*here, *new]))[:8]
            for _ in range(punctuation.count(")")):
                here = parens.pop() if parens else here
            previous = op
            if op not in ("&&", "|", "|&") and lost:  # the chain ends here
                here, lost = list(dict.fromkeys([*here, *lost]))[:8], []
            if op not in ("|", "|&"):
                groups.append(group)
                group = []
        if group:
            groups.append(group)
    # shortcut: embedded code is read from where the command starts, not from where its block stands
    for body in bodies:
        inner = shell_items(body, cwd)
        if inner is None:
            return None
        groups += inner[0]
        for name, found in inner[1].items():
            values.setdefault(name, []).extend(found)
    return groups, values


def joined(words):
    return " ".join(f'"{w}"' if re.search(r"\s", w) else w for w in words)


def search_input(item):
    """What a segment feeds to a pipe: a search's options and pattern name no file it passes on."""
    name, args = program(item["lead"])
    if name == "find":
        kept, i = [], 0
        while i < len(args):
            if args[i] in {"!", "-not"}:
                i += 3
            elif args[i + 2 : i + 3] == ["-prune"]:
                i += 2
            else:
                kept.append(args[i])
                i += 1
        return joined(kept)
    if name not in SEARCHERS:
        return joined(item["words"])
    kept, operands, pattern, inverted, i = [], [], True, False, 0
    while i < len(args):
        arg = args[i]
        i += 1
        if not arg.startswith("-"):
            operands.append(arg)
            continue
        inverted = inverted or arg == "--invert-match" or bool(re.fullmatch(r"-[a-zA-Z]*v[a-zA-Z]*", arg))
        option, equals, value = arg.partition("=")
        if option in SEARCH_VALUED and not equals:
            value, i = "".join(args[i : i + 1]), i + 1
        pattern = pattern and option not in {"-e", "--regexp", "-f", "--file", "--files"}
        if option in {"--include", "-g", "--glob"} and not value.startswith("!"):
            kept.append(value)  # it picks the files, like a find -name
    # With no file of its own it filters the piped names, so the pattern picks what is written.
    if item["piped"] and not inverted and not operands[pattern:]:
        return joined(item["words"])
    return joined(kept + operands[pattern:])


def brought_names(item, cwd, bring, values, root):
    """The names a copy or move creates inside a destination folder of a control tree."""
    dest, sources, certain = bring
    found = []
    for target in expand(dest, {"pwd": ["."], **values}) or [dest]:
        target = posixpath.normpath(target.replace("\\", "/"))
        for folder in item["folders"]:
            inside = posixpath.normpath(posixpath.join(folder or "", target))
            folder_there = certain
            try:
                folder_there = folder_there or (Path(cwd or ".") / gitbash_path(inside)).is_dir()
            except (OSError, ValueError):
                pass
            for name in (PureWindowsPath(s).name for s in sources):
                # a core file counts even when the hook cannot tell that the destination is a folder
                core = CORE_NAME.fullmatch(name) and not posixpath.splitext(inside)[1]
                wanted = CONTROL_FOLDER.search(inside) and (folder_there or core)
                # `cp -r other/.husky .` brings the control folder itself into the project
                if wanted or CONTROL_FOLDER.fullmatch(name) and in_project(root, cwd, inside):
                    found.append(f"{inside}/{name}")
    return found


def in_project(root, cwd, path):
    if "$" in path:
        return False
    try:
        target = Path(gitbash_path(os.path.expanduser(path)))
        return (Path(cwd or root) / target).resolve().is_relative_to(Path(root).resolve())
    except (OSError, ValueError):
        return False


def writing_text(command, cwd=None, root=None):
    """The destinations the command writes, as text.

    The control check looks for file names there only: a redirection target, a file argument of a
    writer, and what reaches one through a variable, a loop list or a pipe (ADR-0096). A writer the
    hook does not know counts whole, and so does an unreadable command.
    """
    walked = shell_items(command, cwd)
    if walked is None:
        return command
    groups, values = walked
    out, bindings, closers = [], {}, []
    for group in groups:
        for at, item in enumerate(group):
            text = joined(item["words"])
            if item["closes"]:
                closers.append(text)
            # what `while read` takes its values from: the pipeline before it
            read_from = [search_input(i) for i in group[:at]] if item["reads"] else []
            for name in item["names"]:
                bindings.setdefault(name, []).extend([text, *read_from])
                if item["reads"]:
                    bindings[name] = [*bindings[name], closers]
            lead = item["lead"]
            name, args = program(lead)
            git = name == "git" and args and git_subcommand(args)[0] in NON_WRITING_GIT
            # judged by its words: joined again as text, a quoted `a|b` pattern would read as a pipe
            judged = segment_requests(lead, item["piped"], [], 0, cwd) if lead and not git else []
            writes = any(r["mutation"] for r in judged)
            known = destinations(name, args) if writes else None
            embedded = ("(", "`", EMBEDDED, BLOCK)
            # with `(...)`, `$(...)` or backticks the words may not say what lands where
            unsure = name in LAST_ARG and any(mark in w for w in item["words"][1:] for mark in embedded)
            found = list(item["targets"])
            if writes and known:
                written, bring = known
                found += written + (
                    brought_names(item, cwd, bring, values, root or cwd or ".") if bring else []
                )
            if writes and (known is None or unsure):
                found.append(text)
            # with the values put in, `$D/$f` reads as the path it is
            out += [joined([f]) if f != text else f for f in found]
            out += [v for f in found if f != text and variables(f) for v in expand(f, values)]
            # A writer with no destination of its own takes the names from the pipe or the block.
            unnamed = writes and (known is None or unsure or not known[0])
            targeted = name in TARGETED and targets_a_path(name, args)
            if (
                unnamed
                and item["piped"]
                and not (targeted and not any("{" in w for i in group for w in i["words"]))
            ):
                out += [search_input(i) for i in group[: at + 1]]
            unbound = any(v not in values for f in found for v in variables(f))
            if item["feed"] and found and (unnamed or unbound):
                out += [search_input(i) for i in item["feed"]]
    queue = [v for text in out for v in variables(text)]
    seen = set()
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        seen.add(name)
        for text in bindings.get(name, []):
            for line in text if isinstance(text, list) else [text]:
                out.append(line)
                queue += variables(line)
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
        "changing the orchestration is the person's decision"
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
        target = edit_target(root, tool_input)
        if not target.is_relative_to(Path(root).resolve()):
            # Claude Code settings anywhere (the global one too) can disable every hook.
            settings = target.parent.name == ".claude" and target.name.startswith("settings")
            if settings:
                return f"{target.parent.name}/{target.name}"
            # A worktree's git folder lives in the main checkout: its hooks run on every commit here too.
            return ".git/" if ".git" in (part.lower() for part in target.parts) else None
        # Lowercase: Windows and macOS file systems ignore case, so .GIT/hooks is .git/hooks.
        text = target.relative_to(Path(root).resolve()).as_posix().lower()
        # A bare name of the core (change.yaml, approval.md) counts only under .aifw/changes/, below.
        core = (c for c in HARD_CONTROL if "/" in c)
        matches = [
            c
            for c in (*core, *protected)
            if text == c.lower() or text.startswith(c.lower()) or text.endswith("/" + c.lower())
        ]
        if "/.git/" in "/" + text or text == ".git":
            matches.append(".git/")  # a nested repository, a submodule or a worktree's .git file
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
        command = writing_text(tool_input.get("command", ""), cwd, root).replace("\\", "/")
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
