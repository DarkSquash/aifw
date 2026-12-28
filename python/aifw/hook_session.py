"""The session log and the events built on it: PostToolUse, Stop, SessionStart, the pending approval request
and the `aifw runs show` summary."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import time

from .common import append_jsonl, git, git_lines, now, read_yaml, require
from .common import read_jsonl as read_log
from .hook_control import EDIT_TOOLS, SHELL_TOOLS, edit_target, session_name
from .hook_roles import ASSESS_COMMAND, REVIEWERS, save_verdict
from .impasse import load_cases
from .shell import runs_tests, simple_commands, split_heredocs, validate_runs, verification_visible

RUN_RETENTION_DAYS = 30
REFERENCES = ("revisao", "mudancas", "multica", "intake-impasse")
REFERENCE_PATH = re.compile(
    rf"\.claude/skills/aifw-workflow/references/({'|'.join(REFERENCES)})\.md$",
    re.IGNORECASE if os.name == "nt" else 0,
)
SPEC_STEPS = {"new", "request-approval", "archive"}
# For a line the shell reader cannot parse: the step anywhere in the text without heredoc bodies.
UNREADABLE_STEPS = (
    (
        re.compile(r"\baifw(?:\.exe)?[\"']?\s+spec\s+(?:new|request-approval|archive)\b", re.IGNORECASE),
        "mudancas.md",
    ),
    (re.compile(r"\baifw(?:\.exe)?[\"']?\s+impasse\s+open\b", re.IGNORECASE), "intake-impasse.md"),
    (re.compile(r"\bgh(?:\.exe)?[\"']?\s+pr\s+create\b", re.IGNORECASE), "multica.md"),
)


def reference_steps(command):
    """The reference files that the simple commands of a shell line need read first (PRAC-30); a command that
    is only quoted, a heredoc body or help (`--help`, `-h` not right after another option) needs none. A line
    the shell reader cannot parse does not release the step: the text, without heredoc bodies, is searched at
    any point, so a quoted mention there can cost a needless read. Forms the hook does not see stay free:
    `bash -c '...'`, `gh pr new`, `gh pr -R o/r create`, an empty expansion before `-h`
    (`gh pr create --title $EMPTY -h`) and, in PowerShell, `$x = gh pr create`."""
    commands = simple_commands(command)
    if commands is None:
        text = split_heredocs(command)[0]
        return list(dict.fromkeys(name for step, name in UNREADABLE_STEPS if step.search(text)))
    needed = []
    for name, args in commands:
        lowered = [a.lower() for a in args]
        # -H of gh is --head, not help; after an option (`--title -h`) it is a value. `--draft -h` costs one read.
        if any(a in ("-h", "--help") and not (i and args[i - 1].startswith("-")) for i, a in enumerate(args)):
            continue
        if name == "aifw" and lowered[:1] == ["spec"] and lowered[1:2] and lowered[1] in SPEC_STEPS:
            needed.append("mudancas.md")
        elif name == "aifw" and lowered[:2] == ["impasse", "open"]:
            needed.append("intake-impasse.md")
        elif name == "gh" and lowered[:2] == ["pr", "create"]:
            needed.append("multica.md")
    return list(dict.fromkeys(needed))


def approval_owner(root, change_id):
    """Where the hook keeps which chat session asked for the change's approval (ADR-0037)."""
    return Path(root) / ".aifw/runs/approvals" / f"{change_id}.session"


def awaiting_reply(root, payload):
    """The change (or the intake) this session put to the person and that still waits for the reply."""
    from .specs import pending_requests

    pending = pending_requests(root)
    asked = requested_here(root, payload) if pending else None  # nothing to read without a request
    return next((i for i, file in pending if asked(i) and not approved(file.parent)), None)


def approved(folder):
    """A change already approved (in the terminal) waits for no reply; an unreadable one still waits."""
    try:
        return bool((read_yaml(folder / "change.yaml") or {}).get("approval"))
    except Exception:  # noqa: BLE001 - a broken change.yaml keeps the freeze, never lifts it
        return False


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
        validates, alone = validate_runs(raw)
        # an L0 change anywhere in the line: its exit status may be the only one the line reports
        l0 = any(validate_level(root, args) == "L0" for args in validates)

        def idle(args):
            return not runs_test_gate(root, validate_level(root, args))  # unknown level: any gate counts

        entry.update(command=command, verification=runs_tests(raw, idle) and not l0)
        response = payload.get("tool_response")
        launched = tool_input.get("run_in_background") or (
            isinstance(response, dict) and response.get("backgroundTaskId")
        )
        if entry["verification"] and entry["ok"] and launched:
            entry.update(ok=None, background=True)  # the response arrives before any exit status
        elif entry["verification"] and entry["ok"] and not verification_visible(raw, idle):
            entry.update(ok=None, masked=True)
        if entry["verification"] and entry["ok"]:
            own = validate_entry(root, payload) if alone else None
            entry.update({k: own[k] for k in ("tree", "head") if k in own} if own else baseline(root))
    elif tool in EDIT_TOOLS:
        path = edit_target(root, tool_input)
        inside = path.is_relative_to(Path(root).resolve())
        entry["file"] = path.relative_to(Path(root).resolve()).as_posix() if inside else "<outside project>"
    return append(root, payload, entry)


def validate_level(root, args):
    """The level of an `aifw validate`, from --level or the --change it names; None when unknown or not L0-L3."""
    from .specs import change_dir

    def value(option):
        found = next((b for a, b in zip(args, args[1:]) if a == option), None)
        return next((a.split("=", 1)[1] for a in args if a.startswith(f"{option}=")), found)

    level = value("--level")
    if level is None:
        try:
            level = read_yaml(change_dir(root, value("--change")) / "change.yaml")["metadata"]["level"]
        except Exception:  # noqa: BLE001 - no --change or an unreadable change
            return None
    return level if level in ("L0", "L1", "L2", "L3") else None


def runs_test_gate(root, level):
    """Whether validate at this level (None: at any) runs the `tests` gate; without it the suite is left to
    CI. An unreadable gates file counts as before."""
    try:
        gates = read_yaml(Path(root) / ".aifw/gates.yaml")["gates"]
        return any(g["id"] == "tests" and (level is None or level in g["levels"]) for g in gates)
    except Exception:  # noqa: BLE001 - recording never breaks on a broken gates file
        return True


def validate_entry(root, payload):
    """The entry `aifw validate` wrote, when it holds the newest baseline: it saw the code when the gates
    started, and this PostToolUse would forgive what was edited while they ran."""
    entries = read_log(run_log(root, payload))
    last = next((e for e in reversed(entries) if e.get("tree") is not None), None)
    return last if last and last.get("tool") == "Validate" else None


def append(root, payload, entry):
    append_jsonl(run_log(root, payload), entry)
    return entry


def record_validation(root, command, level, run):
    """Run `aifw validate` and let it record itself in the session log: a background launch reports no exit
    status to the hook. Only a level that runs the `tests` gate records (ADR-0106). The baseline is the code as
    it was when the gates started (ADR-0089). A failure is not recorded: two in a row would make the
    session-conformance gate fail the next run."""
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    log, seen = run_log(root, dict(session_id=session)), None
    if session and level != "L0" and log.is_file() and runs_test_gate(root, level):
        try:
            seen = baseline(root)
        except Exception:  # noqa: BLE001 - recording never changes what validate reports
            pass
    report = run()
    if seen is not None and report["status"] != "blocked":
        entry = dict(at=now(), tool="Validate", command=command, ok=True, verification=True, **seen)
        try:
            append_jsonl(log, entry)
        except Exception:  # noqa: BLE001 - same
            pass
    return report


def note_reference(root, payload):
    """A whole Read of a reference file of the aifw-workflow skill, kept per agent in the session log."""
    tool_input = payload.get("tool_input") or {}
    if payload.get("tool_name") != "Read" or "offset" in tool_input or "limit" in tool_input:
        return
    file = Path(payload.get("cwd") or root) / str(tool_input.get("file_path") or "")
    match = REFERENCE_PATH.search(str(file).replace("\\", "/"))
    if match and file.is_file():
        name = f"{match[1].lower()}.md"
        append(root, payload, dict(at=now(), tool="Reference", reference=name, agent=payload.get("agent_id")))


def unread_reference(root, payload):
    """Why this step is denied: the reference file it needs was not read by this agent since the last compact or clear."""
    tool, tool_input = payload.get("tool_name"), payload.get("tool_input") or {}
    needed = []
    if tool in {"Agent", "Task"}:
        needed = ["revisao.md"] if tool_input.get("subagent_type") in REVIEWERS else []
    elif tool in SHELL_TOOLS:
        command = str(tool_input.get("command") or "")
        needed = reference_steps(command)
        if "multica.md" in needed and not ((read_yaml(Path(root) / "aifw.yaml") or {}).get("spec") or {}).get(
            "multica"
        ):
            needed.remove("multica.md")
    if not needed:
        return None
    entries = read_log(run_log(root, payload))
    start = max(
        (
            i
            for i, e in enumerate(entries)
            if e.get("tool") == "SessionStart" and e.get("source") in {"compact", "clear"}
        ),
        default=-1,
    )
    agent = payload.get("agent_id") or ""
    seen = {
        e.get("reference")
        for e in entries[start + 1 :]
        if e.get("tool") == "Reference" and (e.get("agent") or "") == agent
    }
    missing = [name for name in needed if name not in seen]
    if not missing:
        return None
    files = ", ".join(f".claude/skills/aifw-workflow/references/{name}" for name in missing)
    return (
        f"leia inteiro com a ferramenta Read, antes deste passo: {files}; "
        "se o arquivo não existir, rode `aifw claude enable` (ADR-0079)"
    )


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
        # Clean files that only the commits changed may have come with a pull: those are not this session's
        # to test, unless an own commit touched them or they differ from the default branch. The working
        # branch's upstream would forgive a mere push.
        arrived = set(committed or ()) - set(tree) - set(current)
        if arrived.intersection(pending):
            names = ("--name-only", "--no-renames", "--relative")
            default = "refs/remotes/origin/HEAD"
            differ = git_lines(root, "diff", *names, default, "HEAD")
            # three dots: a commit that amend or reset replaced is only reachable from the old head
            made = git_lines(
                root, "log", "--no-merges", "--format=", *names, f"{last['head']}...HEAD", f"^{default}"
            )
            if differ is not None and made is not None:
                pending = [p for p in pending if p not in arrived or p in differ or p in made]

    else:
        pending = unverified_edits(entries)
    if not pending:
        return None
    if payload.get("stop_hook_active"):
        # Claude Code lets a second stop through; the record makes `aifw runs show` report it.
        append(root, payload, dict(at=now(), tool="Stop", unverified=pending[:20]))
        return None
    masked = any(e.get("masked") for e in entries)
    background = any(e.get("background") for e in entries)
    suite = runs_test_gate(root, None)  # without the gate, validate is no test to suggest
    return dict(
        decision="block",
        reason=(
            "AIFW: code changed after the last successful verification ("
            + ", ".join(pending[:5])
            + "). Run the tests"
            + (" or `aifw validate`" if suite else "")
            + " before concluding, or state explicitly why they do not apply."
            + (
                " A test command ending in | ; || or & hides its exit status; run it on its own or with && only."
                if masked
                else ""
            )
            + (
                " A test started in the background does not count at launch; run it in the foreground"
                + (" or use `aifw validate`, which records its own result." if suite else ".")
                if background
                else ""
            )
        ),
    )


def session_start(root, payload):
    from .intake import assess_intake

    runs = Path(root) / ".aifw/runs"
    for old in [*runs.glob("*.jsonl"), *runs.glob("verdicts/*.json")]:
        if time.time() - old.stat().st_mtime > RUN_RETENTION_DAYS * 86400:
            old.unlink()
    entry = dict(at=now(), tool="SessionStart", source=payload.get("source"))
    # resume, clear and compact restart the same session: a new baseline would forgive its unverified edits
    if not any(e.get("tree") is not None for e in read_log(run_log(root, payload))):
        entry.update(baseline(root))
    append(root, payload, entry)
    lines = ["AIFW is enabled in this project; follow the aifw-workflow skill."]
    if not assess_intake(root)["complete"]:
        lines.append("Intake is incomplete: run `aifw intake status`.")
    lines += [f"Impasse {c['id']} is {c['state']}." for c in load_cases(root) if c["state"] != "RESOLVED"]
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


# Paths whose edits `aifw runs show` notes for review, matched as substrings of the logged file.
RUNS_NOTE_PATHS = (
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
    ".claude/agents/aifw-",
    ".aifw/assessments/",
    ".git/",
    ".husky/",
)


def summarize_runs(root, session=None):
    """Behavior actually recorded in session logs, checked against the AIFW workflow rules."""
    logs = sorted((Path(root) / ".aifw/runs").glob("*.jsonl"), key=lambda f: f.stat().st_mtime)
    if session == "latest":
        logs = logs[-1:]
    elif session is not None:
        logs = [f for f in logs if f.stem == session]
        require(logs, f"Session not found: {session}", "NOT_READY")
    has_cases = bool(load_cases(root))
    summaries = []
    for file in logs:
        entries = read_log(file)
        failures = {}
        for e in entries:
            if e.get("verification") and e["ok"] is False:
                failures[e["command"]] = failures.get(e["command"], 0) + 1
        streaks = {command: streak(entries, command) for command in failures}
        # Findings break the workflow rules; notes are for review (most control edits run unasked, ADR-0056).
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
            {e["file"] for e in entries if e.get("file") and any(c in e["file"] for c in RUNS_NOTE_PATHS)}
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
