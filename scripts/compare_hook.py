"""Compare the hook's decisions in this tree with a base ref on recorded shell commands.

Only judges the commands, never runs them. Exit 0: nothing freer; 1: something freer; 2: error.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from aifw.context import redact  # noqa: E402

TOOLS = ("Bash", "PowerShell")
RANK = {"allow": 0, "ask": 1, "deny": 2}
WORKERS = 6

# Runs in each side's own process. The caches hold because nothing changes during the run.
JUDGE = """
import functools, json, sys
from pathlib import Path
import aifw
import aifw.hooks as hooks
from aifw.hook_roles import reviewer_change

root = Path(sys.argv[1])
hooks.git_output = functools.lru_cache(None)(hooks.git_output)
policy = hooks.load_permission_policy(root)
hooks.load_permission_policy = lambda _: policy
settings = hooks.project_settings(root)
hooks.project_settings = lambda _: settings
cases = list(hooks.load_cases(root))
hooks.load_cases = lambda _: cases
results = []
for tool, command in json.load(sys.stdin):
    try:
        found = hooks.evaluate(root, tool, {"command": command}, str(root))
        payload = {"tool_name": tool, "tool_input": {"command": command}, "cwd": str(root)}
        denied = bool(reviewer_change(root, dict(payload, agent_type="aifw-adversary")))
        results.append([found[0] if found else "allow", denied])
    except Exception as error:
        results.append(["error", f"{type(error).__name__}: {error}"])
json.dump([aifw.__file__, results], sys.stdout)
"""


class Failure(Exception):
    pass


def corpus(projects):
    """Distinct shell commands of the recorded sessions of aifw projects."""
    found = {}
    for file in Path(projects).glob("*aifw*/**/*.jsonl"):
        with file.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                if '"tool_use"' not in line or '"command"' not in line:
                    continue
                try:
                    for block in json.loads(line)["message"]["content"]:
                        if block.get("type") == "tool_use" and block.get("name") in TOOLS:
                            command = block["input"]["command"]
                            if isinstance(command, str) and command:
                                found[block["name"], command] = None
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
    return list(found)


def read_extra(path):
    try:
        pairs = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise Failure(f"--extra inválido: {error}") from None
    if not isinstance(pairs, list) or not all(
        isinstance(p, list) and len(p) == 2 and p[0] in TOOLS and isinstance(p[1], str) for p in pairs
    ):
        raise Failure('--extra inválido: esperada uma lista de pares ["Bash" ou "PowerShell", "comando"]')
    return [tuple(pair) for pair in pairs]


def extract(root, base, folder):
    # the whole tree: the package reads the schemas beside it
    done = subprocess.run(["git", "archive", base], cwd=root, capture_output=True)
    if done.returncode:
        raise Failure(f"base inválida {base}: {done.stderr.decode('utf-8', 'replace').strip()}")
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as archive:
        safe = {"filter": "data"} if hasattr(tarfile, "data_filter") else {}  # absent before 3.11.4
        archive.extractall(folder, **safe)


def judge(source, root, cases):
    """[decision, reviewer denied] per case, from the aifw package inside `source`."""

    def run(chunk):
        done = subprocess.run(
            [sys.executable, "-P", "-c", JUDGE, str(root)],
            input=json.dumps(chunk),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env=dict(os.environ, PYTHONPATH=str(source)),
        )
        if done.returncode:
            last = (done.stderr.strip().splitlines() or ["sem mensagem"])[-1]
            raise Failure(f"não foi possível julgar com {source}: {redact(last)}")
        imported, results = json.loads(done.stdout)
        # Without this proof the comparison could be one tree against itself.
        if not Path(imported).resolve().is_relative_to(Path(source).resolve()):
            raise Failure(f"o lado {source} importou outro aifw: {imported}")
        return results

    workers = min(WORKERS, len(cases))
    with ThreadPoolExecutor(workers) as pool:
        chunks = list(pool.map(run, [cases[i::workers] for i in range(workers)]))
    results = [None] * len(cases)
    for i, chunk in enumerate(chunks):
        results[i::workers] = chunk
    return results


def one_line(text):
    return " ".join(redact(text).split())[:200]  # redact first: a cut secret would no longer match


def report(cases, base, new):
    """The text to print and the exit code."""
    session, reviewer = [0, 0], [0, 0]  # [freer, stricter]
    freer, stricter, errors = [], [], []
    for (tool, command), old, now in zip(cases, base, new):
        if failed := [f"{side}: {r[1]}" for side, r in (("base", old), ("nova", now)) if r[0] == "error"]:
            errors.append(f"[erro] {tool} | {one_line('; '.join(failed))} | {one_line(command)}")
            continue
        changes, looser = [], False
        if old[0] != now[0]:
            down = RANK[now[0]] < RANK[old[0]]
            session[not down] += 1
            looser |= down
            changes.append(f"sessão {old[0]} -> {now[0]}")
        if old[1] != now[1]:
            down = old[1]
            reviewer[not down] += 1
            looser |= down
            names = ("liberado", "negado")
            changes.append(f"revisor {names[old[1]]} -> {names[now[1]]}")
        if changes:
            label = "mais livre" if looser else "mais rígido"
            line = f"[{label}] {tool} | {', '.join(changes)} | {one_line(command)}"
            (freer if looser else stricter).append(line)
    lines = [
        f"{len(cases)} comandos",
        f"Sessão: {session[0]} mais livres, {session[1]} mais rígidos",
        f"Revisor: {reviewer[0]} mais livres, {reviewer[1]} mais rígidos",
    ]
    if errors:
        lines.append(f"{len(errors)} avaliações com erro")
    return "\n".join(lines + errors + freer + stricter), 2 if errors else int(bool(freer))


def main(argv=None, root=ROOT, projects=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--extra", help='JSON: [["Bash", "comando"], ...]')
    args = parser.parse_args(argv)
    try:
        extra = read_extra(args.extra) if args.extra else []
        cases = list(dict.fromkeys(corpus(projects or Path.home() / ".claude/projects") + extra))
        if not cases:
            raise Failure("histórico vazio e sem --extra: nada a comparar")
        with tempfile.TemporaryDirectory() as folder:
            extract(root, args.base, folder)
            base = judge(Path(folder) / "python", root, cases)
            new = judge(Path(root) / "python", root, cases)
        text, code = report(cases, base, new)
    except (Failure, OSError, ValueError, tarfile.TarError) as error:
        print(f"erro: {redact(str(error))}", file=sys.stderr)
        return 2
    print(text)
    return code


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
