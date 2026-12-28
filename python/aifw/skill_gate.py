"""User-level hook `aifw-skills`: the skills of a task must be loaded before the step they cover (ADR-0100).

Independent of `aifw-hook`: it runs in any project. It guards against forgetting, not against bad faith,
so it fails open: any doubt lets the step through.
"""

from fnmatch import fnmatchcase
from pathlib import Path
import json
import os
import re
import sys
import tempfile
import time

from .common import append_jsonl, read_jsonl, read_yaml, require

TABLE = ".claude/skill-packs.yaml"
STATE = ".claude/skill-gate"
BURST = 5  # seconds: the calls of one answer are denied together and count once
# Skills that ship inside Claude Code: no SKILL.md on disk.
BUILTIN = {"claude-api", "dataviz", "plugin-authoring", "update-config"}
# `Skills:`, `**Skills:**` or `**Skills**:`; nothing before it may cross a line.
SKILLS_LINE = re.compile(r"^[^\w\n]*Skills[*`]*:[ \t]*(.+)$", re.M)
SKILL_NAME = re.compile(r"\W*([\w-]+(?::[\w-]+)?)")


def load_table(home):
    """The user's table, or None when there is none or it is turned off; raises when it cannot be used."""
    file = Path(home) / TABLE
    if not file.is_file():
        return None
    table = read_yaml(file)
    require(isinstance(table, dict), f"{file}: the table must be a YAML object")
    if table.get("enabled") is False:
        return None
    packs = table.get("packs")
    require(isinstance(packs, list) and all(isinstance(p, dict) for p in packs), f"{file}: bad packs")
    # A bare string would be read letter by letter, and "*" matches every file.
    lists = [p.get(k) or [] for p in packs for k in ("files", "commands", "skills", "mcps")]
    lists.append(table.get("read_only_agents") or [])
    require(
        all(isinstance(v, list) and all(isinstance(x, str) for x in v) for v in lists),
        f"{file}: files, commands, skills, mcps and read_only_agents must be lists of text",
    )
    require(
        all(x.strip() for p in packs for k in ("files", "commands", "skills") for x in p.get(k) or []),
        f"{file}: files, commands and skills must be non-empty text",
    )
    return table


def packs(table, mode):
    return [p for p in table["packs"] if p.get("mode") == mode]


def installed(name, home, cwd):
    """True when the skill exists here; a plugin prefix is optional in the folder name."""
    short = name.rpartition(":")[2]
    claude = Path(home) / ".claude"
    if short in BUILTIN or any(
        (base / short / "SKILL.md").is_file() for base in (claude / "skills", Path(cwd) / ".claude/skills")
    ):
        return True
    if any(claude.glob(f"skills/synced/*/{short}/SKILL.md")):
        return True
    return any(
        any((claude / "plugins" / folder).glob(pattern))
        for folder in ("cache", "synced")
        for pattern in (f"**/skills/{short}/SKILL.md", f"**/commands/{short}.md")
    )


def session_context(table, home, cwd):
    lines = [
        "Skills obrigatórias (tabela ~/.claude/skill-packs.yaml).",
        "Antes do passo que um pacote exigido cobre, carregue pela ferramenta Skill as skills dele;"
        " sem elas o hook nega.",
        "Ao delegar a um subagente que edita, o pedido leva a linha `Skills: a, b` ou"
        " `Skills: nenhuma (motivo)`; ele carrega as citadas antes de editar.",
        "Subagente não acessa MCP que a lista de ferramentas dele não tem: use o MCP antes, na sessão,"
        " e passe o resultado no pedido.",
    ]
    missing = []
    titles = dict(
        required="Exigidas:", suggested="Sugeridas:", remind="Só a pessoa digita; lembre o comando:"
    )
    for mode, title in titles.items():
        lines.append(title)
        for pack in packs(table, mode):
            names = pack.get("skills") or []
            found = [n for n in names if installed(n, home, cwd)]
            if mode == "required":
                missing += [n for n in names if n not in found and n not in missing]
            parts = ["/" + n for n in found] if mode == "remind" else found
            text = ", ".join(parts)
            if pack.get("mcps"):
                text = "; ".join(filter(None, [text, "MCP: " + ", ".join(pack["mcps"])]))
            if not text:
                continue
            triggers = (pack.get("files") or []) + (pack.get("commands") or [])
            where = f" [{' '.join(triggers)}]" if triggers else ""
            note = f" ({pack['note']})" if pack.get("note") else ""
            lines.append(f"- {pack.get('task')}{where}: {text}{note}")
    if missing:
        lines.append(f"Skills exigidas não instaladas, que o hook não cobra: {', '.join(missing)}.")
    return "\n".join(lines)


def prune(home):
    limit = time.time() - 30 * 86400
    for file in (Path(home) / STATE).glob("*.jsonl"):
        try:
            if file.stat().st_mtime < limit:
                file.unlink()
        except OSError:
            pass


def skills_value(text):
    """What follows the first `Skills:` line, without Markdown marks; "" when there is none."""
    found = SKILLS_LINE.search(text)
    return found[1].replace("`", "").replace("*", "").strip() if found else ""


def safe_name(value):
    """An id from the payload, fit to be part of a file name."""
    return re.sub(r"[^\w-]", "_", str(value))


def brief_skills(payload, agent):
    """(skills named in the subagent's task, True when it says `nenhuma`)."""
    if not payload.get("transcript_path"):
        return [], True  # no way to know what was asked: release
    transcript = Path(payload["transcript_path"])
    name = f"agent-{agent}.jsonl"
    if transcript.name != name:
        transcript = transcript.with_suffix("") / "subagents" / name
    # Claude Code's internal format: whatever cannot be read requires nothing.
    try:
        with transcript.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                entry = json.loads(line)
                if entry.get("type") != "user":
                    continue
                content = entry["message"]["content"]
                if isinstance(content, list):
                    content = "\n".join(b.get("text", "") for b in content if b.get("type") == "text")
                value = skills_value(content)
                if value.lower().startswith("nenhuma"):
                    return [], True
                return [m[1] for part in value.split(",") if (m := SKILL_NAME.match(part))], False
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return [], False


def file_skills(table, path):
    """Skills of the required packs whose patterns match the file's name or whole path."""
    real = os.path.normcase(os.path.realpath(path))
    if real.startswith(os.path.normcase(os.path.realpath(tempfile.gettempdir())) + os.sep):
        return []
    full = path.replace("\\", "/").lower()
    base = full.rsplit("/", 1)[-1]
    return [
        name
        for pack in packs(table, "required")
        if any(fnmatchcase(full if "/" in p else base, p.lower()) for p in pack.get("files") or [])
        for name in pack.get("skills") or []
    ]


def starts_a_command(words, command):
    """Text rule where the shell reader falls short: the words open a line or follow `;|&({`."""
    program, *rest = map(re.escape, words.split())
    path = r"(?:[^\s;|&\"'(){}]*[\\/])?"  # unquoted: .\.venv\Scripts\aifw.exe
    spelled = r"[ \t]+".join([path + program + r"(?:\.exe)?", *rest])
    return re.search(rf"(?im)(?:^|[;|&({{])[ \t]*(?:\$[\w:]+[ \t]*=[ \t]*)?{spelled}(?![\w-])", command)


def command_skills(table, tool, command):
    """Skills of the required packs whose command is run, not merely mentioned."""
    from .shell import simple_commands  # heavy, and only the few filtered commands get here

    ran = simple_commands(command)
    # The reader knows bash: PowerShell, and whatever it cannot read, also go by the text rule.
    by_text = ran is None or tool == "PowerShell"

    def runs(words):
        wanted = words.lower().split()
        read = any([w.lower() for w in [name, *args][: len(wanted)]] == wanted for name, args in ran or [])
        return read or (by_text and starts_a_command(words, command))

    return [
        name
        for pack in packs(table, "required")
        if any(map(runs, pack.get("commands") or []))
        for name in pack.get("skills") or []
    ]


def deny(state, agent, key, reason):
    """Deny, unless the same agent was already denied twice for the same reason."""
    mine = [e for e in read_jsonl(state) if e.get("agent") == agent]
    if any(e.get("released") == key for e in mine):
        return None
    # Counted when read, so denials written at once by parallel processes also count once.
    counted = []
    for entry in mine:
        if entry.get("denied") == key and (not counted or entry.get("at", 0) - counted[-1] >= BURST):
            counted.append(entry.get("at", 0))
    now = time.time()
    if not counted or now - counted[-1] >= BURST:
        if len(counted) >= 2:
            append_jsonl(state, dict(agent=agent, released=key))
            return None
        append_jsonl(state, dict(agent=agent, denied=key, at=now))
    return dict(
        hookSpecificOutput=dict(
            hookEventName="PreToolUse", permissionDecision="deny", permissionDecisionReason=reason
        )
    )


def pre_tool(payload, table, home):
    tool, data, session = payload.get("tool_name"), payload.get("tool_input"), payload.get("session_id")
    if not session or not isinstance(data, dict):
        return None
    state = Path(home) / STATE / f"{safe_name(session)}.jsonl"
    agent = safe_name(payload.get("agent_id") or "")
    cwd = payload.get("cwd") or "."
    if tool == "Skill":
        if skill := str(data.get("skill") or "").rsplit(":", 1)[-1]:
            append_jsonl(state, dict(agent=agent, skill=skill))
        return None
    if tool in ("Agent", "Task"):
        kind = str(data.get("subagent_type") or "general-purpose")
        if kind in (table.get("read_only_agents") or []):
            return None
        value = skills_value(str(data.get("prompt") or ""))
        if value and (not value.lower().startswith("nenhuma") or re.search(r"\w", value[7:])):
            return None
        return deny(
            state,
            agent,
            f"brief:{kind}",
            f"O pedido ao subagente {kind} precisa de uma linha `Skills: a, b` (as que ele deve carregar)"
            " ou `Skills: nenhuma (motivo)`.",
        )
    required = []
    if tool in ("Edit", "Write"):
        cited, waived = brief_skills(payload, agent) if agent else ([], False)
        if not waived:
            required = file_skills(table, str(data.get("file_path") or "")) + cited
    elif tool in ("Bash", "PowerShell"):
        required = command_skills(table, tool, str(data.get("command") or ""))
    if not required:
        return None
    loaded = {e.get("skill") for e in read_jsonl(state) if e.get("agent") == agent}
    missing = sorted({n for n in required if n.rsplit(":", 1)[-1] not in loaded and installed(n, home, cwd)})
    if not missing:
        return None
    return deny(
        state,
        agent,
        ",".join(missing),
        f"Carregue pela ferramenta Skill, antes deste passo: {', '.join(missing)}.",
    )


def handle(payload, home=None):
    home = Path(home or Path.home())
    event = payload.get("hook_event_name")
    try:
        table = load_table(home)
    except Exception as error:
        warning = f"aifw-skills desligado, tabela inválida: {error}"
        print(warning, file=sys.stderr)
        if event != "SessionStart":
            return None
        return dict(hookSpecificOutput=dict(hookEventName=event, additionalContext=warning))
    if table is None:
        if event != "SessionStart" or (home / TABLE).is_file():  # there and off: stay quiet
            return None
        warning = f"aifw-skills: sem a tabela ~/{TABLE}; nada é exigido. Rode `aifw claude install`."
        return dict(hookSpecificOutput=dict(hookEventName=event, additionalContext=warning))
    if event != "SessionStart":
        return pre_tool(payload, table, home)
    prune(home)
    context = session_context(table, home, payload.get("cwd") or ".")
    return dict(hookSpecificOutput=dict(hookEventName=event, additionalContext=context))


def main():
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")
    for stream in (sys.stdout, sys.stderr):  # Claude Code reads UTF-8 whatever the system code page is
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        payload = json.load(sys.stdin)
        output = handle(payload) if isinstance(payload, dict) else None
        if output:
            print(json.dumps(output, ensure_ascii=False))
    except Exception as error:  # fails open: a broken gate never stops the work
        warning = f"aifw-skills: {error}"
        print(warning, file=sys.stderr)
        print(json.dumps(dict(systemMessage=warning), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
