"""Claude Code setup: a global /aifw command and per-project activation."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import os
import re
import shutil
import subprocess
import tempfile

from . import __version__
from .common import (
    AifwError,
    assets,
    ignore_local_logs,
    json_text,
    project_path,
    read_json,
    require,
    write_json,
)
from .skill_gate import TABLE, load_table

TOOLS = "Bash|PowerShell|Edit|Write|MultiEdit|NotebookEdit"
MISSING = (
    "AIFW is enabled in this project, but aifw-hook failed or is not installed on this machine. "
    "Install it with: uv tool install <aifw folder>, then: aifw claude install (see HOW_TO_USE). "
    "Until then, commands and edits in this project are blocked."
)
# Single quotes: bash must print the message, never expand or run anything inside it.
assert not set(MISSING) & set("'`$\\"), "MISSING is embedded in single-quoted shell text"
# Git Bash is required on Windows (Git is an AIFW dependency), so the fallbacks use bash syntax.
COMMAND = dict(type="command", command="aifw-hook || true", shell="bash", timeout=10)
HOOKS = {
    # A project that opted into AIFW must not fail open: a missing hook blocks with instructions.
    "PreToolUse": dict(
        matcher=TOOLS + "|Monitor|Read|Grep|Glob|WebFetch|WebSearch|Agent|Task|mcp__.*",
        hooks=[dict(COMMAND, command=f"aifw-hook || {{ echo '{MISSING}' >&2; exit 2; }}", onFailure="block")],
    ),
    # Logging runs in the background so successful calls pay no hook latency.
    "PostToolUse": dict(matcher=TOOLS, hooks=[{**COMMAND, "async": True}]),
    "PostToolUseFailure": dict(matcher=TOOLS, hooks=[COMMAND]),
    "Stop": dict(hooks=[COMMAND]),
    # Before the agent reads a message, the hook records a plan approval and hands over the task path
    # (ADR-0037); 60 s covers the decision model's two tries (one retry), so its failure still arrives.
    "UserPromptSubmit": dict(hooks=[{**COMMAND, "timeout": 60}]),
    # Plain text on stdout becomes session context, so Claude can tell the person what is missing.
    "SessionStart": dict(hooks=[dict(COMMAND, command=f"aifw-hook || echo '{MISSING}'")]),
}


def entries_for(event):
    return [HOOKS[event]]


REQUIRED_SKILLS = ("grilling", "code-review", "setup-matt-pocock-skills", "handoff")
STAMP = "<!-- aifw-version: {} -->"
HASH = "<!-- aifw-sha256: {} -->"
INSTALLED = re.compile(
    r"(?P<body>.*)\n\n<!-- aifw-version: [^\n]* -->\n<!-- aifw-sha256: (?P<hash>[0-9a-f]{64}) -->\n", re.S
)
AGENTS = (
    "aifw-explorer",
    "aifw-quick",
    "aifw-executor",
    "aifw-security",
    "aifw-adversary",
    "aifw-tester",
    "aifw-qa",
)
# The skill is a short SKILL.md plus files the hook makes the agent read before some steps; all five are installed alike.
SKILL_FILES = tuple(
    f"skills/aifw-workflow/{name}"
    for name in (
        "SKILL.md",
        "references/revisao.md",
        "references/mudancas.md",
        "references/multica.md",
        "references/intake-impasse.md",
    )
)
# Roles of the cascade before ADR-0048; `enable` removes them, keeping an edited copy as .bak.
OBSOLETE_AGENTS = ("aifw-planner", "aifw-lead", "aifw-worker", "aifw-senior")


# The skills gate (ADR-0100) lives in the user's settings, apart from the project hooks above.
SKILL_GATE = dict(type="command", command="aifw-skills || true", shell="bash", timeout=10)


def skill_gate_hook(hook):
    return bool(re.match(r"\s*aifw-skills(\s|$)", str(hook.get("command", ""))))


def skill_gate_entries(table):
    """The hooks the user's table asks for; none when there is no table or it is turned off."""
    if table is None:
        return {}
    commands = [c for p in table["packs"] if p.get("mode") == "required" for c in p.get("commands") or []]
    pre = [dict(matcher="Skill|Edit|Write|Agent|Task", hooks=[SKILL_GATE])]
    if commands:
        # One `if` rule per handler, and it names one tool; it spares every other command the process.
        handlers = [
            {**SKILL_GATE, "if": f"{tool}({command} *)"}
            for command in commands
            for tool in ("Bash", "PowerShell")
        ]
        pre.append(dict(matcher="Bash|PowerShell", hooks=handlers))
    return dict(SessionStart=[dict(hooks=[SKILL_GATE])], PreToolUse=pre)


def register_skill_gate(home):
    """Add or remove our hooks in ~/.claude/settings.json; an unreadable file or table is left alone."""
    file = home / ".claude/settings.json"
    try:
        table = load_table(home)
        settings = read_json(file) if file.is_file() else {}
        hooks = hook_events(settings, file)
    except (AifwError, OSError, UnicodeError) as error:
        return f"skipped: {error}"
    wanted, changed = skill_gate_entries(table), False
    for event in dict.fromkeys([*hooks, *wanted]):
        entries, new = hooks.get(event, []), wanted.get(event, [])
        if [e for e in entries if ours(e, skill_gate_hook)] == new:
            continue
        changed = True
        if kept := without_ours(entries, skill_gate_hook) + deepcopy(new):
            hooks[event] = kept
        else:
            del hooks[event]
    if changed:
        settings["hooks"] = hooks
        if not hooks:
            del settings["hooks"]
        temp = None
        try:
            target = file.resolve()  # a symlinked settings.json stays a symlink
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", newline="\n", dir=target.parent, suffix=".tmp", delete=False
            ) as stream:
                temp = Path(stream.name)
                stream.write(json_text(settings) + "\n")
            if target.is_file():
                shutil.copymode(target, temp)
            os.replace(temp, target)
        except OSError as error:
            if temp:
                temp.unlink(missing_ok=True)
            return f"skipped: {error}"
    return "registered" if wanted else "removed"


def install_command(home=None):
    """Install the /aifw command, the my-style skill and the skills gate; neither activates AIFW by itself."""
    home = Path(home or Path.home())
    target, style = (home / f".claude/skills/{name}/SKILL.md" for name in ("aifw", "my-style"))
    for skill in (target, style):
        skill.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(assets() / f"templates/claude/skills/{skill.parent.name}/SKILL.md", skill)
    table = home / TABLE
    if not table.exists():
        shutil.copyfile(assets() / "templates/claude/skill-packs.yaml", table)
    hooks = register_skill_gate(home)
    return dict(status="installed", skill=str(target), style=str(style), table=str(table), hooks=hooks)


def projects_instructions():
    """Standard text to paste into the instructions of a Claude Project that uses AIFW."""
    return (assets() / "templates/claude/projects-instructions.md").read_text(encoding="utf-8").rstrip("\n")


# The removed shadow judge (ADR-0035, ADR-0037) still counts as ours, so `enable` cleans it up.
OUR_COMMAND = re.compile(r"\s*(aifw-hook|aifw assess judge)(\s|$)")


def our_hook(hook):
    return isinstance(hook, dict) and bool(OUR_COMMAND.match(str(hook.get("command", ""))))


def ours(entry, match=our_hook):
    return any(match(h) for h in entry.get("hooks", []))


def without_ours(entries, match=our_hook):
    """The entries with the AIFW commands taken out; an entry left with no hook is dropped."""
    kept = []
    for entry in entries:
        if ours(entry, match):
            entry = {**entry, "hooks": [h for h in entry["hooks"] if not match(h)]}
            if not entry["hooks"]:
                continue
        kept.append(entry)
    return kept


def hook_events(settings, file):
    """The hooks object of a settings file, after checking its shape."""
    shape = f"Unexpected shape in {file}: hooks must be an object of lists of objects."
    require(isinstance(settings, dict), shape, "POLICY_CONFLICT")
    hooks = settings.get("hooks", {})
    require(isinstance(hooks, dict), shape, "POLICY_CONFLICT")
    for entries in hooks.values():
        require(isinstance(entries, list), shape, "POLICY_CONFLICT")
        require(all(isinstance(e, dict) for e in entries), shape, "POLICY_CONFLICT")
        for entry in entries:
            inner = entry.get("hooks", [])
            require(
                isinstance(inner, list) and all(isinstance(h, dict) for h in inner), shape, "POLICY_CONFLICT"
            )
    return hooks


def template_digest(template):
    """The body of a template as installed, and its sha256."""
    body = (assets() / template).read_text(encoding="utf-8").rstrip("\n")
    return body, sha256(body.encode("utf-8")).hexdigest()


def current_copy(path, template):
    """True when the installed copy carries the hash of the current template."""
    found = INSTALLED.fullmatch(path.read_text(encoding="utf-8"))
    return bool(found) and found["hash"] == template_digest(template)[1]


def untouched(text):
    """True when a stamped copy still matches the hash it was installed with, whatever its version."""
    found = INSTALLED.fullmatch(text)
    return bool(found) and sha256(found["body"].encode("utf-8")).hexdigest() == found["hash"]


def install_template(root, template, target):
    """Copy a stamped template into the project; returns the backup path if an edited copy was kept."""
    path = project_path(root, target)
    path.parent.mkdir(parents=True, exist_ok=True)
    body, digest = template_digest(template)
    content = body + "\n\n" + STAMP.format(__version__) + "\n" + HASH.format(digest) + "\n"
    backup = None
    if path.is_file():
        existing = path.read_text(encoding="utf-8")
        # The hash lets an untouched copy from another version be replaced silently.
        if existing != content and not untouched(existing):
            # Someone edited the project copy, or it has no hash: keep it before replacing.
            path.with_name(path.name + ".bak").write_text(existing, encoding="utf-8", newline="\n")
            backup = f"{target}.bak"
    path.write_text(content, encoding="utf-8", newline="\n")
    return backup


def remove_obsolete_agents(root):
    """Delete the subagents ADR-0048 retired; a copy someone edited is kept as .bak. Returns the removed paths."""
    removed = []
    for name in OBSOLETE_AGENTS:
        path = project_path(root, f".claude/agents/{name}.md")
        if not path.is_file():
            continue
        existing = path.read_text(encoding="utf-8")
        if not untouched(existing):
            path.with_name(path.name + ".bak").write_text(existing, encoding="utf-8", newline="\n")
        path.unlink()
        removed.append(f".claude/agents/{name}.md")
    return removed


GRAPHIFY = "graphify"
# The graph covers the project, not the tool: Charter and accepted specs stay. Negations follow `.aifw/*`.
GRAPH_EXCLUDED = (
    ".aifw/*",
    "!.aifw/charter.yaml",
    "!.aifw/specs/",
    "aifw.yaml",
    ".claude/settings*.json",
    ".claude/skills/aifw-workflow/",
    ".claude/agents/aifw-*.md",
)


def run(args, root, timeout=60):
    """Run a third-party command without a shell; the CompletedProcess, or None when it cannot run."""
    try:
        return subprocess.run(args, cwd=root, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None


def enable_graphify(root):
    """Set up graphify when it is on PATH (graph, ignore files, git hooks); one line of notes, never raises."""
    exe = shutil.which(GRAPHIFY)
    if not exe:
        return "graphify not found on PATH: skipped"
    # On Windows `which` also looks in the current directory: never run a binary planted in the project.
    if not os.path.isabs(exe) or Path(exe).resolve().is_relative_to(Path(root).resolve()):
        return "graphify found inside the project: skipped"
    out, notes = root / "graphify-out", []
    if not out.is_dir():
        try:
            ignore_local_logs(root, ("graphify-out/",))
        except OSError:
            notes.append("could not update .gitignore: add `graphify-out/` yourself")
    try:
        excluded = ignore_local_logs(root, GRAPH_EXCLUDED, ".graphifyignore", "AIFW files, out of the graph")
    except (OSError, AifwError):
        excluded = []
        notes.append("could not update .graphifyignore: add the AIFW exclusions yourself")
    graph = (out / "graph.json").is_file()
    if graph and not excluded:
        notes.append("graph already exists")
    else:
        # without --force graphify keeps the nodes of files that are now ignored
        update = ["update", ".", "--force"] if graph else ["update", "."]
        built = run([exe, *update], root, 300)
        if built and built.returncode == 0:
            notes.append("graph rebuilt without the AIFW files" if graph else "graph built")
        else:
            notes.append(f"graph build failed: run `graphify {' '.join(update)}`")
    if not (root / ".git").exists():
        notes.append("no .git: git hooks skipped")
    else:
        hooks_path = run(["git", "config", "--get", "core.hooksPath"], root)
        if hooks_path and hooks_path.stdout.strip():
            notes.append(
                "core.hooksPath set: git hooks skipped (run `graphify hook install` if you want them)"
            )
        else:
            hook = run([exe, "hook", "install"], root)
            notes.append(
                "git hooks installed"
                if hook and hook.returncode == 0
                else "git hooks failed: run `graphify hook install`"
            )
    return "; ".join(notes)


def enable_project(root, graphify=True):
    """Add the AIFW hooks, workflow skill and role subagents to this project's .claude folder, idempotently."""
    root = Path(root)
    require((root / "aifw.yaml").is_file(), "Run aifw init before enabling Claude Code.", "NOT_READY")
    settings_file = project_path(root, ".claude/settings.json")
    # A malformed settings file raises here, so it is never overwritten.
    settings = read_json(settings_file) if settings_file.is_file() else {}
    hooks = hook_events(settings, settings_file)
    # also for projects initialized before the logs were ignored; an unreadable .gitignore fails before any write
    gitignored = ignore_local_logs(root)
    settings["hooks"], changed = hooks, []
    for event in HOOKS:
        entries, wanted = hooks.setdefault(event, []), entries_for(event)
        current = [e for e in entries if ours(e)]
        if current != wanted:
            hooks[event] = without_ours(entries) + deepcopy(wanted)
            changed.append(event)
    if changed:
        write_json(settings_file, settings)
    skill_backup, *reference_backups = [
        install_template(root, f"templates/claude/{file}", f".claude/{file}") for file in SKILL_FILES
    ]
    agent_backups = [
        backup
        for name in AGENTS
        if (
            backup := install_template(
                root, f"templates/claude/agents/{name}.md", f".claude/agents/{name}.md"
            )
        )
    ]
    removed = remove_obsolete_agents(root)
    result = dict(
        status="enabled",
        hooksChanged=changed,
        gitignored=gitignored,
        settings=".claude/settings.json",
        skill=".claude/skills/aifw-workflow/SKILL.md",
        skillBackup=skill_backup,
        referenceBackups=[backup for backup in reference_backups if backup],
        agents=[f".claude/agents/{n}.md" for n in AGENTS],
        agentBackups=agent_backups,
        agentsRemoved=removed,
        nextAction="Open a new Claude Code session in this project so the hooks and skill load.",
    )
    result["graphify"] = enable_graphify(root) if graphify else "skipped (--no-graphify)"
    return result


def disable_project(root):
    """Undo `enable` in .claude: our hooks, the untouched skill and subagents.

    The person's hooks and edited copies stay; aifw.yaml, .aifw/, .gitignore and graphify are not touched.
    """
    root = Path(root)
    settings_file = project_path(root, ".claude/settings.json")
    # A malformed settings file raises before anything is removed.
    settings = read_json(settings_file) if settings_file.is_file() else {}
    hooks = hook_events(settings, settings_file)
    changed = [event for event, entries in hooks.items() if any(ours(e) for e in entries)]
    for event in changed:
        if entries := without_ours(hooks[event]):
            hooks[event] = entries
        else:
            del hooks[event]
    if changed:
        if not hooks:
            del settings["hooks"]
        if settings:
            write_json(settings_file, settings)
        else:
            settings_file.unlink()
    removed, kept = [], []
    for target in [f".claude/{f}" for f in SKILL_FILES] + [f".claude/agents/{n}.md" for n in AGENTS]:
        path = project_path(root, target)
        if not path.is_file():
            continue
        if untouched(path.read_text(encoding="utf-8")):
            path.unlink()
            removed.append(target)
        else:
            kept.append(target)
    # the empty references/ folder goes first, so the skill folder can be empty too
    for folder in (".claude/skills/aifw-workflow/references", ".claude/skills/aifw-workflow"):
        folder = project_path(root, folder)
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    return dict(
        status="disabled",
        hooksChanged=changed,
        removed=removed,
        kept=kept,
        manual=["graphify hook uninstall (only if you also want graphify's git hooks gone)"],
        nextAction="Open a new Claude Code session in this project so the change takes effect.",
    )


def check_project(root, home=None):
    """Report what is missing for Claude Code to run AIFW in this project; never changes files."""
    root, home = Path(root), Path(home or Path.home())
    findings = []
    settings_file = root / ".claude/settings.json"
    hooks = hook_events(read_json(settings_file) if settings_file.is_file() else {}, settings_file)
    for event in HOOKS:
        if [e for e in hooks.get(event, []) if ours(e)] != entries_for(event):
            findings.append(f"hook {event} missing or outdated: run `aifw claude enable`")
    for file in SKILL_FILES:
        skill = root / f".claude/{file}"
        label = "project skill aifw-workflow" + (
            "" if file.endswith("/SKILL.md") else " file " + file.split("aifw-workflow/")[1]
        )
        if not skill.is_file():
            findings.append(f"{label} missing: run `aifw claude enable`")
        elif STAMP.format(__version__) not in skill.read_text(encoding="utf-8"):
            findings.append(f"{label} is not from aifw {__version__}: run `aifw claude enable`")
        elif not current_copy(skill, f"templates/claude/{file}"):
            findings.append(f"{label} differs from its template: run `aifw claude enable`")
    for name in AGENTS:
        agent = root / f".claude/agents/{name}.md"
        if not agent.is_file():
            findings.append(f"subagent {name} missing: run `aifw claude enable`")
        elif STAMP.format(__version__) not in agent.read_text(encoding="utf-8"):
            findings.append(f"subagent {name} is not from aifw {__version__}: run `aifw claude enable`")
        elif not current_copy(agent, f"templates/claude/agents/{name}.md"):
            findings.append(f"subagent {name} differs from its template: run `aifw claude enable`")
    for name in OBSOLETE_AGENTS:
        if (root / f".claude/agents/{name}.md").is_file():
            findings.append(f"subagent {name} was retired (ADR-0048): run `aifw claude enable` to remove it")
    if not shutil.which("aifw-hook"):
        findings.append("aifw-hook is not on PATH: reinstall with `uv tool install <aifw folder>`")
    command = home / ".claude/skills/aifw/SKILL.md"
    if not command.is_file():
        findings.append("global /aifw command missing: run `aifw claude install`")
    elif command.read_bytes() != (assets() / "templates/claude/skills/aifw/SKILL.md").read_bytes():
        findings.append("global /aifw command is outdated: run `aifw claude install`")
    try:
        wanted = skill_gate_entries(load_table(home))
        if wanted:
            if not shutil.which("aifw-skills"):
                findings.append("aifw-skills is not on PATH: reinstall with `uv tool install <aifw folder>`")
            file = home / ".claude/settings.json"
            user = hook_events(read_json(file) if file.is_file() else {}, file)
            if any(
                [e for e in user.get(event, []) if ours(e, skill_gate_hook)] != entries
                for event, entries in wanted.items()
            ):
                findings.append("hook aifw-skills missing or outdated: run `aifw claude install`")
    except (AifwError, OSError, UnicodeError) as error:
        findings.append(f"skills gate not checked: {error}")
    findings += [
        f"required skill {name} is not installed (see HOW_TO_USE, Skills, plugins e MCPs)"
        for name in REQUIRED_SKILLS
        if not (home / ".claude/skills" / name / "SKILL.md").is_file()
    ]
    return dict(status="pass" if not findings else "warning", findings=findings)
