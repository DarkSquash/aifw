"""Count skill use in recorded Claude Code transcripts. Read-only; prints no conversation content."""

from collections import Counter
from pathlib import Path
import json
import sys

from aifw.common import assets, read_yaml


def skills_of(file):
    used = set()
    with file.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if '"Skill"' not in line:
                continue
            try:
                content = json.loads(line)["message"]["content"]
                used |= {b["input"]["skill"] for b in content if b.get("name") == "Skill"}
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return used


def agent_type(transcript):
    try:
        return json.loads(transcript.with_suffix(".meta.json").read_text(encoding="utf-8"))["agentType"]
    except (OSError, ValueError, KeyError, TypeError):
        return "unknown"


def report(projects):
    read_only = set(read_yaml(assets() / "templates/claude/skill-packs.yaml")["read_only_agents"])
    total, loaded, by_skill = Counter(), Counter(), {}
    for file in Path(projects).rglob("*.jsonl"):
        if "subagents" not in file.parts:
            kinds = ["sessões"]
        elif file.name.startswith("agent-"):
            kind = agent_type(file)
            executes = kind not in read_only | {"unknown"}
            kinds = ["subagentes"] + ["subagentes de execução"] * executes
        else:
            continue
        used = skills_of(file)
        total.update(kinds)
        loaded.update(kinds if used else [])
        for skill in used:
            by_skill.setdefault(skill, Counter())[kinds[0]] += 1
    lines = [
        f"{kind}: {total[kind]}, com skill: {loaded[kind]}"
        for kind in ("sessões", "subagentes", "subagentes de execução")
    ]
    lines += [
        f"{skill}: {count['sessões']} sessões, {count['subagentes']} subagentes"
        for skill, count in sorted(by_skill.items(), key=lambda item: (-item[1].total(), item[0]))
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(sys.argv[1] if len(sys.argv) > 1 else Path.home() / ".claude/projects"))
