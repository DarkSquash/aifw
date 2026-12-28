"""Risk-selected gates and process execution with explicit platform boundaries."""

from collections import Counter
import os
from functools import lru_cache
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys

from .common import (
    AifwError,
    digest,
    file_state,
    human,
    now,
    project_path,
    read_yaml,
    require,
    validate,
    write_json,
)
from .discovery import BLUEPRINT
from .workspace import build_workspace_map, load_manifest


@lru_cache(maxsize=None)
def real_interpreter(launcher):
    """The interpreter a `python` on PATH actually runs.

    Launchers such as the Python install manager's `bin\\python.exe` start the real interpreter
    themselves; under CREATE_NO_WINDOW they can hand it invalid standard handles (WinError 6),
    which broke gates at random. Asking the launcher once and calling the interpreter directly avoids it.
    """
    try:
        found = subprocess.run(
            [launcher, "-c", "import sys; print(sys.executable)"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=30,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return launcher
    return found if found and Path(found).is_file() else launcher


def run_command(executable, args, cwd=None, timeout=600):
    resolved = shutil.which(executable)
    # The Windows Store alias in WindowsApps is a launcher stub, not an interpreter.
    stub = resolved is not None and "windowsapps" in resolved.lower()
    if resolved is None or (stub and executable in {"python", "python3"}):
        resolved = sys.executable if executable in {"python", "python3"} else executable
    elif executable in {"python", "python3"}:
        resolved = real_interpreter(resolved)
    command = [resolved, *args]
    if os.name == "nt" and Path(resolved).suffix.lower() in {".cmd", ".bat"}:
        # cmd expands percent variables even inside quotes; reject shell-sensitive tokens.
        if any(re.search(r'["\r\n\x00%]', token) for token in [resolved, *args]):
            return dict(
                ok=False,
                stdout="",
                stderr="Windows batch gate arguments cannot contain quotes, newlines, NUL or percent expansion.",
            )
        command_line = " ".join(f'"{token}"' for token in [resolved, *args])
        command = f'"{os.environ.get("COMSPEC", "cmd.exe")}" /d /s /v:off /c "{command_line}"'
    try:
        process = subprocess.Popen(
            command,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            shell=False,
            start_new_session=True,  # POSIX: own process group, so the timeout can kill grandchildren
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except OSError as error:
        return dict(ok=False, stdout="", stderr=str(error))
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired as error:
        # Killing only the child leaves grandchildren (cmd shims, `uv run`) holding the pipes open.
        kill_tree(process)
        process.communicate()
        return dict(ok=False, stdout="", stderr=str(error))
    except BaseException:
        kill_tree(process)  # Ctrl+C or any other error must not leave the gate running
        raise
    return dict(ok=process.returncode == 0, stdout=stdout, stderr=stderr)


def kill_tree(process):
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(process.pid)],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass  # the group already exited
    process.kill()


def evaluate_quality_gates(data):
    results = list(data["results"])
    present = {r["gateId"] for r in results}
    for gate_id in sorted(data["requiredGateIds"]):
        if gate_id not in present:
            results.append(
                dict(
                    gateId=gate_id,
                    enforcement="hard",
                    status="not-run",
                    summary="Required gate did not run",
                    evidence=[],
                )
            )
    approval = data.get("approval", {})
    valid_approval = str(approval.get("approvedBy", "")).startswith("human:") and re.fullmatch(
        r"[a-f0-9]{64}", approval.get("approvalDigest", "")
    )
    if data["change"]["humanApproval"] == "required" and not valid_approval:
        # One approval result: this one replaces the command-less gate from gates.yaml.
        results = [r for r in results if r["gateId"] != "human-approval"]
        results.append(
            dict(
                gateId="human-approval",
                enforcement="human",
                status="not-run",
                summary=f"Valid human approval is required for {data['change']['level']}",
                evidence=[],
            )
        )
    blockers = sorted(
        [r for r in results if r["enforcement"] in {"hard", "human"} and r["status"] != "pass"],
        key=lambda r: r["gateId"],
    )
    warnings = sorted(
        [r for r in results if r["enforcement"] == "audit" and r["status"] != "pass"],
        key=lambda r: r["gateId"],
    )
    return dict(
        status="blocked" if blockers else "warning" if warnings else "pass",
        blockers=blockers,
        warnings=warnings,
        passed=sorted([r for r in results if r["status"] == "pass"], key=lambda r: r["gateId"]),
    )


def run_gate_set(gates, level, root, run=run_command, builtins=None):
    validate(gates, "quality-gates.schema.json")
    ids = [g["id"] for g in gates["gates"]]
    require(len(ids) == len(set(ids)), "Gate definition ids must be unique.", "POLICY_CONFLICT")
    results, builtins = [], builtins or {}
    root = Path(root).resolve()
    for gate in sorted([g for g in gates["gates"] if level in g["levels"]], key=lambda g: g["id"]):
        if gate["id"] in builtins:
            results.append(dict(builtins[gate["id"]], enforcement=gate["enforcement"]))
        elif "command" not in gate:
            results.append(
                dict(
                    gateId=gate["id"],
                    enforcement=gate["enforcement"],
                    status="not-run",
                    summary="No command is configured; set one for this gate in .aifw/gates.yaml.",
                    evidence=[],
                )
            )
        else:
            cwd = (root / gate.get("workingDirectory", ".")).resolve()
            require(
                cwd.is_relative_to(root),
                "Gate working directory escapes the project root.",
                "POLICY_CONFLICT",
            )
            output = run(gate["command"][0], gate["command"][1:], str(cwd))
            evidence = [
                f"{key}:{output[key].strip()[:2000]}" for key in ("stdout", "stderr") if output[key].strip()
            ]
            results.append(
                dict(
                    gateId=gate["id"],
                    enforcement=gate["enforcement"],
                    status="pass"
                    if output["ok"]
                    else "warning"
                    if gate["enforcement"] == "audit"
                    else "fail",
                    summary="Command passed." if output["ok"] else "Command failed.",
                    evidence=evidence,
                )
            )
    return results


def documents_result(root):
    """Which documents the Charter lists are not there yet; a warning, never a failure to validate."""
    from .intake import load_charter

    try:
        documents = load_charter(root).get("documents")
    except (AifwError, OSError, ValueError):
        problem = "The Project Charter could not be read."
    else:
        missing = []
        for document in documents or []:
            try:
                found = project_path(root, document["path"]).exists()
            except (AifwError, OSError, ValueError):
                found = False
            if not found:
                missing.append(f"{document['id']} ({document['path']})")
        if documents is None:
            problem = "`documents` is not answered in the Charter; see `aifw intake status`."
        else:
            problem = f"Missing documents: {', '.join(missing)}." if missing else None
    return dict(
        gateId="project-documents",
        status="warning" if problem else "pass",
        summary=problem or "Every document listed in the Charter exists.",
        evidence=[".aifw/charter.yaml"],
    )


def validate_workspace(root, level, run=run_command, approval=None, evidence=None):
    manifest = load_manifest(root)
    project_map = build_workspace_map(root)
    gates = read_yaml(Path(root) / ".aifw/gates.yaml")
    builtins = {
        "manifest": dict(
            gateId="manifest",
            enforcement="hard",
            status="pass",
            summary=f"Manifest {manifest['metadata']['id']} is valid and pinned.",
            evidence=["aifw.yaml"],
        ),
        "project-map": dict(
            gateId="project-map",
            enforcement="hard",
            status="pass" if project_map["current"] else "fail",
            summary="PROJECT_MAP is current." if project_map["current"] else "PROJECT_MAP is stale.",
            evidence=["PROJECT_MAP.md", "sha256:" + project_map["digest"]],
        ),
    }
    configured = {g["id"] for g in gates["gates"] if level in g["levels"]}
    if "context-integrity" in configured:
        from .context import build_index

        context = build_index(root)
        summary = "Local documentation checked; semantic correctness is not certified."
        if context["status"] != "pass":
            findings = context["findings"]
            counts = Counter(f["code"] for f in findings)
            where = [f"{f['path']} -> {f['target']}" if "target" in f else f["path"] for f in findings[:5]]
            summary = (
                f"aifw context check: {', '.join(f'{code} x{n}' for code, n in sorted(counts.items()))}"
                f"; {'; '.join(where)}{' ...' if len(findings) > 5 else ''}"
            )
        builtins["context-integrity"] = dict(
            gateId="context-integrity",
            enforcement="hard",
            status="pass" if context["status"] == "pass" else "fail",
            summary=summary,
            evidence=["aifw context check"],
        )
    if "project-documents" in configured:
        builtins["project-documents"] = documents_result(root)
    builtins.update(evidence or {})
    if "independent-review" in configured and "independent-review" not in builtins:
        builtins["independent-review"] = pending_reviews(root)
    if approval:
        builtins["human-approval"] = dict(
            gateId="human-approval",
            enforcement="human",
            status="pass",
            summary=f"Approved by {approval['approvedBy']}.",
            evidence=[approval["approvalDigest"]],
        )
    data = dict(
        change=dict(
            level=level,
            humanApproval="required" if level == "L3" else "conditional" if level == "L2" else "none",
        ),
        requiredGateIds=[g["id"] for g in gates["gates"] if level in g["levels"]],
        results=run_gate_set(gates, level, root, run, builtins),
    )
    if approval:
        data["approval"] = approval
    return evaluate_quality_gates(data)


def run_doctor(platform=None, run=run_command):
    platform = platform or sys.platform

    def check(result):
        return (
            dict(status="pass", version=result["stdout"].strip())
            if result["ok"]
            else dict(status="fail", detail=(result["stderr"] or result["stdout"]).strip())
        )

    checks = dict(
        python=check(run(sys.executable, ["--version"], timeout=15)),
        git=check(run("git", ["--version"], timeout=15)),
    )
    return dict(
        healthy=all(c["status"] == "pass" for c in checks.values()),
        primaryEnvironment={"win32": "windows", "linux": "linux", "darwin": "macos"}.get(platform, "other"),
        checks=checks,
    )


REVIEW_VERDICT = re.compile(
    r"^[\s*_-]*resultado[*_]*\s*:[\s*_]*(aprovado com ressalvas|aprovado|reprovado)(.*)$", re.IGNORECASE
)


MAP_LINE = re.compile(
    r"^[\s*_-]*mapa[*_]*\s*:[\s*_]*(atualizado|sem efeito|desatualizado)(.*)$", re.IGNORECASE
)
APPROVED = {"aprovado", "aprovado com ressalvas"}


def marked_lines(text, pattern):
    """The matches of `pattern` on the lines outside code fences; a quote never matches these patterns."""
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and (match := pattern.match(line)):
            yield match


def review_verdict(text):
    """Every `Resultado:` line outside code fences and quotes counts: any `reprovado` fails, and an approval
    must end its line ("aprovado somente depois de ..." is none)."""
    verdicts = []
    for match in marked_lines(text, REVIEW_VERDICT):
        value = match.group(1).lower()
        if value == "reprovado" or re.fullmatch(r"[\s.!*_]*", match.group(2)):
            verdicts.append(value)
    return "reprovado" if "reprovado" in verdicts else (verdicts[-1] if verdicts else None)


def map_line(text):
    """Like `review_verdict` for `Mapa:`, where a reason may follow after `(`, `,` or `.`."""
    values = []
    for match in marked_lines(text, MAP_LINE):
        value = match.group(1).lower()
        if value == "desatualizado" or re.fullmatch(r"[\s!*_]*([(,.].*)?", match.group(2)):
            values.append(value)
    return "desatualizado" if "desatualizado" in values else (values[-1] if values else None)


def review_result(root, path):
    """The independent-review gate reads the reviewer's verdict, not only that the file exists."""
    text = (Path(root) / path).read_text(encoding="utf-8")
    verdict = review_verdict(text)
    ok = verdict in APPROVED
    summary = (
        f"Independent review: {verdict}."
        if verdict
        else "independent-review.md needs a line `Resultado: aprovado | aprovado com ressalvas | reprovado`."
    )
    if (Path(root) / BLUEPRINT).exists():
        mapped = map_line(text)
        if mapped in (None, "desatualizado"):
            problem = (
                "The review says `Mapa: desatualizado`."
                if mapped
                else "independent-review.md needs a line `Mapa: atualizado | sem efeito | desatualizado`."
            )
            summary = problem if ok else f"{summary} {problem}"
            ok = False
    return dict(
        gateId="independent-review",
        status="pass" if ok else "fail",
        summary=summary,
        evidence=[path],
    )


def pending_reviews(root):
    """Without a change id there is nothing to review; say which active changes still need `--change`."""
    active = sorted(
        read_yaml(file)["metadata"]["id"]
        for file in (Path(root) / ".aifw/changes/active").glob("*/change.yaml")
        if read_yaml(file).get("metadata", {}).get("level") in {"L2", "L3"}
    )
    return dict(
        gateId="independent-review",
        status="not-run" if active else "pass",
        summary="Review is checked per change: run `aifw validate --change <id>` for " + ", ".join(active)
        if active
        else "No active L2/L3 change needs an independent review.",
        evidence=[],
    )


def validate_change_workspace(root, change_id, write=False, run=run_command):
    """Validate a spec change: its level's gates, approval and required artifacts, optionally recorded."""
    from . import specs

    change = specs.load_change(root, change_id)
    level, approval = change["metadata"]["level"], None
    if change.get("approval"):
        try:
            human(change["approval"].get("approvedBy"))
            require(file_state(root, change["approval"].get("record")) == "valid", "Missing approval record.")
            approval = dict(
                approvedBy=change["approval"]["approvedBy"], approvalDigest=digest(change["approval"])
            )
        except AifwError:
            approval = None
    missing = specs.missing_artifacts(root, change_id)
    review = {}
    if level in specs.LEVEL_ARTIFACTS:
        path = (specs.change_dir(root, change_id) / "independent-review.md").relative_to(root).as_posix()
        review["independent-review"] = (
            dict(
                gateId="independent-review",
                status="not-run",
                summary="independent-review.md is missing; the independent review has not been recorded.",
                evidence=[path],
            )
            if "independent-review" in [m["artifact"] for m in missing]
            else review_result(root, path)
        )
    report = validate_workspace(root, level, run, approval, review)
    listed = report["blockers"] + report["warnings"] + report["passed"]
    if level == "L2" and not approval and all(r["gateId"] != "human-approval" for r in listed):
        report["warnings"] = sorted(
            report["warnings"]
            + [
                dict(
                    gateId="human-approval",
                    enforcement="audit",
                    status="warning",
                    summary="No human approval is recorded for this L2 change; this does not block.",
                    evidence=[],
                )
            ],
            key=lambda r: r["gateId"],
        )
        if report["status"] == "pass":
            report["status"] = "warning"
    report["blockers"] = report["blockers"] + [
        dict(
            gateId=f"artifact:{m['artifact']}",
            enforcement="hard",
            status="fail",
            summary=f"Required {level} artifact is missing or empty.",
            evidence=[m["path"]],
        )
        for m in missing
    ]
    if missing:
        report["status"] = "blocked"
    report.update(
        changeId=change_id,
        missingArtifacts=missing,
        validatedAt=now(),
        inputs=specs.validation_inputs(root, change_id),
    )
    if write:
        write_json(specs.change_dir(root, change_id) / specs.VALIDATION_REPORT, report)
    return report
