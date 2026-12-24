"""AIFW command line. Exit 0 succeeds, 1 rejects input or usage, 2 reports a verified blocker
(BLOCKED, APPROVAL_REQUIRED, IMPASSE_OPEN). Commands run from the folder above that holds aifw.yaml."""

import argparse
import os
from functools import partial
from pathlib import Path
import sys

from . import __version__

from .assessment import PATHS
from .shell import APPROVALS
from .common import (
    FEATURES,
    AifwError,
    find_root,
    json_text,
    now,
    project_path,
    read_json,
    require,
)

LEVELS = ["L0", "L1", "L2", "L3"]
# Run without aifw.yaml: they create a project, check the machine, read assets or only read the folder.
ROOTLESS = {"init", "doctor", "template list", "claude install", "claude projects", "secrets scan"}
BLOCKERS = {"BLOCKED", "APPROVAL_REQUIRED", "IMPASSE_OPEN"}
SIGNALS = [
    "read-only",
    "docs-only",
    "behavior-change",
    "local-only",
    "reversible",
    "cross-module",
    "shared-contract",
    "sensitive-data",
    "global-design-system",
    "external-cost",
    "production",
    "touches-auth",
    "framework-core",
    "constitution",
    "security-boundary",
    "destructive-migration",
    "breaking-contract",
    "irreversible-production",
]


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise AifwError("MANIFEST_INVALID", message)


def create_parser():
    parser = Parser(prog="aifw", description="AI Software Engineering Framework control plane (Python)")
    parser.add_argument("--version", "-V", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command")
    leaves = {}
    groups = {}

    def command(name, description):
        parts = name.split()
        parent = sub
        if len(parts) == 2:
            if parts[0] not in groups:
                group = sub.add_parser(parts[0], help=f"Manage {parts[0]}")
                groups[parts[0]] = group.add_subparsers(dest="subcommand", required=True)
            parent = groups[parts[0]]
        leaf = parent.add_parser(parts[-1], help=description, description=description)
        leaf.add_argument("--json", action="store_true", help="emit stable machine-readable JSON")
        leaf.set_defaults(action=name)
        leaves[tuple(parts)] = leaf
        return leaf

    def option(leaf, flag, *, required=False, default=None, choices=None, action=None, help=None):
        kwargs = {"help": help or flag.removeprefix("--").replace("-", " ")}
        if action:
            kwargs["action"] = action
        else:
            kwargs["required"] = required
            if default is not None:
                kwargs["default"] = default
            if choices is not None:
                kwargs["choices"] = choices
        leaf.add_argument(flag, **kwargs)

    def dated(leaf):
        option(leaf, "--at")

    def approval(leaf):
        option(leaf, "--by", required=True)
        dated(leaf)

    init = command("init", "initialize a project control plane")
    for flag in ("--id", "--name"):
        option(init, flag, required=True)
    for flag in ("--existing", "--python"):
        option(init, flag, action="store_true")
    option(init, "--locale", default="pt-BR")
    option(init, "--primary", default="windows", choices=["windows", "wsl", "linux"])
    option(init, "--targets", default="windows,wsl,linux-ci")
    command("intake status", "show missing human decisions and technical assessments")
    approval(command("intake approve", "persist human approval of a ready charter"))
    leaf = command("intake set", "record one Charter decision; editing an approved Charter reopens it")
    option(leaf, "--field", required=True)
    option(leaf, "--value", required=True)
    command("map build", "regenerate PROJECT_MAP.md")
    command("map check", "verify PROJECT_MAP.md freshness")
    leaf = command("adopt analyze", "discover factual brownfield references")
    option(leaf, "--write", action="store_true")
    dated(leaf)
    dated(command("adopt apply", "write factual discovery candidates for review"))
    command("adopt status", "show brownfield mapping review state")
    approval(command("adopt approve", "confirm mapping after human review"))
    leaf = command("spec new", "create a self-contained active spec change")
    leaf.add_argument("id")
    for flag in ("--title", "--summary"):
        option(leaf, flag, required=True)
    option(leaf, "--level", required=True, choices=LEVELS)
    dated(leaf)
    command("spec list", "list active and archived changes")
    for name, description in [
        ("show", "show a change summary"),
        ("status", "show or advance a change status"),
        ("validate", "validate delta preconditions"),
        ("analyze", "analyze requirement-to-evidence traceability"),
        ("sync", "preview the capability merge without writing"),
        ("approve", "persist human approval for a change, from the approver's terminal"),
        ("request-approval", "mark a change as awaiting the person's reply to the plan in the chat"),
        ("archive", "commit validated specs and archive the change record"),
    ]:
        leaf = command("spec " + name, description)
        leaf.add_argument("id")
        if name == "status":
            option(leaf, "--set", choices=["active", "ready"])
        if name == "sync":
            option(leaf, "--dry-run", action="store_true")
        if name == "approve":
            approval(leaf)
            option(leaf, "--record", required=True)
        if name == "archive":
            dated(leaf)
    leaf = command("change classify", "classify change impact")
    for flag in SIGNALS:
        option(leaf, "--" + flag, action="store_true")
    option(leaf, "--complexity", choices=["fast", "work", "brain"])
    option(leaf, "--diff", action="store_true")
    option(leaf, "--base")
    leaf = command("change assess", "assess a task with the decision model and record its execution path")
    option(leaf, "--task", required=True)
    option(leaf, "--diff", action="store_true")
    option(leaf, "--base")
    leaf = command("assess report", "report recorded task assessments and your verdicts")
    option(
        leaf,
        "--feature",
        default="tasks",
        choices=FEATURES,
    )
    leaf = command("assess verdict", "record whether you agree with recorded task assessments")
    option(
        leaf,
        "--feature",
        default="tasks",
        choices=FEATURES,
    )
    option(leaf, "--id", required=True)
    option(leaf, "--agree", action="store_true")
    option(
        leaf,
        "--value",
        choices=PATHS,
    )
    option(leaf, "--path", choices=PATHS)
    option(leaf, "--note")
    option(leaf, "--by", required=True)
    leaf = command("secrets scan", "find secrets in project files; reports locations, never values")
    option(leaf, "--history", action="store_true")
    command("template list", "list document templates")
    leaf = command("template copy", "copy a template into a spec change or a project path")
    option(leaf, "--name", required=True)
    option(leaf, "--change")
    option(leaf, "--output")
    option(command("runs show", "summarize recorded Claude sessions against the workflow rules"), "--session")
    command("claude install", "install the /aifw command in ~/.claude (it activates nothing by itself)")
    leaf = command("claude enable", "add the AIFW hooks and workflow skill to this project's .claude folder")
    option(leaf, "--no-graphify", action="store_true")
    command("claude disable", "remove the AIFW hooks, skill and subagents from this project's .claude folder")
    command("claude check", "report what Claude Code still needs to run AIFW in this project")
    command(
        "claude projects", "print the standard instructions to paste into a Claude Project that uses AIFW"
    )
    leaf = command("impasse open", "start tracking correction attempts for a problem")
    option(leaf, "--id", required=True)
    option(leaf, "--impact", required=True, choices=LEVELS)
    leaf = command("impasse attempt", "record a distinct correction attempt")
    for flag in ("--id", "--hypothesis", "--intervention", "--evidence"):
        option(leaf, flag, required=True)
    option(leaf, "--outcome", required=True, choices=["success", "failure", "inconclusive"])
    dated(leaf)
    option(command("impasse status", "show impasse cases and whether mutations are frozen"), "--id")
    leaf = command("impasse review", "submit an open impasse with a framework proposal for human review")
    for flag in ("--id", "--rule", "--explanation", "--proposal"):
        option(leaf, flag, required=True)
    leaf = command("impasse decide", "persist the human decision approving or rejecting the proposed change")
    option(leaf, "--id", required=True)
    option(leaf, "--record", required=True)
    option(leaf, "--reject", action="store_true", help="reject the proposal; the case returns to OPEN")
    approval(leaf)
    leaf = command(
        "impasse close", "close an unresolved impasse by the person's decision, without revalidation"
    )
    option(leaf, "--id", required=True)
    option(leaf, "--reason", required=True)
    approval(leaf)
    leaf = command("impasse revalidate", "record revalidation after an approved change")
    option(leaf, "--id", required=True)
    option(leaf, "--result", required=True, choices=["passed", "failed"])
    for flag in ("--evidence", "--artifacts"):
        option(leaf, flag, required=True)
    leaf = command("hook explain", "show what the hook decides for a tool call and why, without running it")
    for flag in ("--tool", "--command", "--file", "--input", "--cwd"):
        option(leaf, flag)
    command("context index", "inventory local documentation and its references, without writing")
    command("context check", "check that local references in the documentation exist and stay in the project")
    command("doctor", "check Python, Git and the Claude Code setup")
    leaf = command("validate", "run quality gates selected by impact, or for a spec change")
    option(leaf, "--level", choices=LEVELS)
    option(leaf, "--change")
    option(leaf, "--write", action="store_true")
    parser.command_parsers = leaves
    return parser


def comma_list(value):
    return [item.strip() for item in value.split(",") if item.strip()]


def confirm_human(by, project):
    """Approvals and the person's commands need them at their own terminal; an agent shell has no console window."""
    present = os.environ.get("CLAUDECODE") != "1" and sys.stdin.isatty()
    if present and os.name == "nt":
        import ctypes

        present = bool(ctypes.windll.kernel32.GetConsoleWindow())
    elif present:
        try:
            open("/dev/tty").close()
        except OSError:
            present = False
    where = ""
    if os.name == "nt":
        where = " On Windows use PowerShell or Windows Terminal; the Git Bash window does not work."
    require(
        present,
        "Approvals and the person's commands must be run by the person in their own terminal, not by an agent."
        + where,
        "APPROVAL_REQUIRED",
    )
    question = f"Approve as {by}" if by else "Run this command"  # claude disable has no --by
    sys.stderr.write(f"{question}? Type the project id ({project}) to confirm: ")
    sys.stderr.flush()
    require(
        sys.stdin.readline().strip() == project,
        "Confirmation did not match; nothing was approved.",
        "APPROVAL_REQUIRED",
    )


def explain(root, args):
    """The hook's PreToolUse decision for one call, from evaluate and classify, which only read."""
    from . import hooks
    from .permissions import load_permission_policy

    if args.input:
        require(
            not (args.tool or args.command or args.file or args.cwd),
            "--input does not combine with the other options.",
        )
        payload = read_json(args.input)
        require(
            isinstance(payload, dict)
            and isinstance(payload.get("tool_name"), str)
            and isinstance(payload.get("tool_input") or {}, dict),
            "--input takes a PreToolUse payload: an object with tool_name text and a tool_input object.",
        )
        tool, tool_input, cwd = payload["tool_name"], payload.get("tool_input") or {}, payload.get("cwd")
    else:
        require(args.command or args.file, "Give --command, --file or --input.")
        tool, cwd = args.tool or ("Bash" if args.command else "Edit"), args.cwd
        tool_input = dict(command=args.command) if args.command else dict(file_path=args.file)
    result = hooks.evaluate(root, tool, tool_input, cwd)
    allowlist = hooks.project_settings(root)[0]
    request = hooks.classify(
        tool, tool_input, hooks.service_domains(load_permission_policy(root), allowlist), cwd or root
    )
    return dict(
        decision=result[0] if result else "allow",
        reasons=result[1] if result else [],
        parts=[item["kind"] for item in request.get("requests", [request])],
        note="Session rules (orchestration, delegation and a pending approval request) are not evaluated here.",
    )


def execute(args, root):
    from . import brownfield, gates, intake, routing, specs, workspace

    action = args.action
    at = getattr(args, "at", None) or now()
    if action in APPROVALS:
        confirm_human(getattr(args, "by", None), workspace.load_manifest(root)["metadata"]["id"])
    if action.startswith("context "):
        from . import context

        value = context.build_index(root)
        return value, 0 if value["status"] == "pass" else 2
    if action == "init":
        value = workspace.initialize_project(
            root,
            dict(
                id=args.id,
                name=args.name,
                projectType="existing" if args.existing else "new",
                locale=args.locale,
                primaryEnvironment=args.primary,
                validationTargets=comma_list(args.targets),
                profiles=["python"] if args.python else [],
            ),
        )
        return dict(status="initialized", **value), 0
    if action == "hook explain":
        return explain(root, args), 0
    if action == "intake status":
        value = intake.assess_intake(root)
        return value, 0 if value["complete"] else 2
    if action == "intake set":
        return intake.set_charter_field(
            root, args.field, intake.parse_charter_value(args.field, args.value)
        ), 0
    if action == "intake approve":
        return dict(status="approved", **intake.approve_workspace(root, args.by, at)), 0
    if action in {"map build", "map check"}:
        value = workspace.build_workspace_map(root, write=action.endswith("build"))
        return dict(current=value["current"], digest=value["digest"], path="PROJECT_MAP.md"), 0 if value[
            "current"
        ] else 2
    if action == "adopt analyze":
        if args.write:
            value = brownfield.write_analysis(root, at)
            report = value["report"]
            return dict(
                persisted=True,
                path=value["reportPath"],
                digest=report["digest"],
                candidates=len(report["candidates"]["entities"]),
                unknowns=report["unknowns"],
            ), 0
        return dict(persisted=False, report=brownfield.analyze_brownfield(root, at)), 0
    if action == "adopt apply":
        value = brownfield.apply_mapping(root, at)
        return dict(
            status=value["state"]["status"],
            entities=value["appliedEntityIds"],
            skipped=value["skippedEntityIds"],
            missingSources=value["missingSourceEntityIds"],
            architecture=value["architecturePath"],
            projectMap={k: value["projectMap"][k] for k in ("current", "digest")},
        ), 0
    if action == "adopt approve":
        value = brownfield.approve_mapping(root, args.by, at)
        return dict(
            status=value["state"]["status"],
            approval=value["state"]["approval"],
            projectMap={k: value["projectMap"][k] for k in ("current", "digest")},
        ), 0
    if action == "adopt status":
        value = brownfield.assess_adoption(root)
        return value, 0 if value["status"] == "current" else 2
    if action == "spec new":
        return dict(
            status="created",
            **specs.create_change(
                root, dict(id=args.id, title=args.title, summary=args.summary, level=args.level, createdAt=at)
            ),
        ), 0
    if action == "spec list":
        return specs.list_changes(root), 0
    if action in {"spec show", "spec status"}:
        if action == "spec status" and args.set:
            value = specs.update_status(root, args.id, args.set)
            return dict(status=value["status"], change=value), 0
        value = next((e for e in specs.list_changes(root) if e["id"] == args.id), None)
        require(value is not None, f"Spec change not found: {args.id}", "NOT_READY")
        return value, 0
    if action in {"spec validate", "spec analyze", "spec sync"}:
        function = {
            "spec validate": specs.validate_change,
            "spec analyze": specs.analyze_change,
            "spec sync": specs.preview_sync,
        }[action]
        value = function(root, args.id)
        if action == "spec sync":
            value["dryRun"] = True
        return value, 0 if value["pass"] else 2
    if action == "spec approve":
        return dict(
            status="approved",
            change=specs.approve_change(
                root, args.id, dict(approvedBy=args.by, approvedAt=at, record=args.record)
            ),
        ), 0
    if action == "spec request-approval":
        return specs.request_approval(root, args.id, at), 0
    if action == "spec archive":
        return dict(status="archived", **specs.archive_change(root, args.id, at)), 0
    if action == "change assess":
        from .assessment import assess

        return assess(root, args.task, args.diff, args.base), 0
    if action == "assess report":
        from .assessment import render_report, report

        value = report(root, args.feature)
        return (value if args.json else render_report(value)), 0
    if action == "assess verdict":
        from .assessment import record_verdicts

        answer = args.value or args.path  # --path stays as the tasks spelling
        require(args.agree != bool(answer), "Use either --agree or --value.")
        try:
            ids = [int(item) for item in comma_list(args.id)]
        except ValueError as error:
            raise AifwError("MANIFEST_INVALID", "--id takes assessment numbers, such as 1,2,3.") from error
        return record_verdicts(root, ids, args.by, answer, args.note or "", feature=args.feature), 0
    if action == "change classify":
        signals = {}
        for flag in SIGNALS:
            parts = flag.split("-")
            signals[parts[0] + "".join(p.title() for p in parts[1:])] = getattr(args, flag.replace("-", "_"))
        if args.complexity:
            signals["semanticComplexity"] = args.complexity
        if not args.diff:
            return routing.classify_change(signals), 0
        derived = routing.derive_signals(root, args.base)
        signals.update({k: True for k in derived["signals"]})
        return dict(routing.classify_change(signals), derived=derived), 0
    if action == "secrets scan":
        from .secrets import scan

        value = scan(root, args.history)
        return value, 0 if value["status"] == "pass" else 2
    if action.startswith("template "):
        if action == "template list":
            return specs.list_templates(), 0
        return specs.copy_template(root, args.name, args.change, args.output), 0
    if action == "runs show":
        from .hook_session import summarize_runs

        value = summarize_runs(root, args.session)
        return value, 2 if any(s["status"] != "pass" for s in value) else 0
    if action.startswith("claude "):
        from . import claude

        if action == "claude check":
            value = claude.check_project(root)
            return value, 0 if value["status"] == "pass" else 2
        if action == "claude install":
            return claude.install_command(), 0
        if action == "claude projects":
            return claude.projects_instructions(), 0
        if action == "claude disable":
            return claude.disable_project(root), 0
        return claude.enable_project(root, graphify=not args.no_graphify), 0
    if action.startswith("impasse "):
        from . import impasse

        if action == "impasse status":
            cases = [impasse.load_case(root, args.id)] if args.id else impasse.load_cases(root)
            frozen = sorted(c["id"] for c in cases if c["state"] in {"OPEN", "HUMAN_REVIEW"})
            return dict(cases=cases, frozen=frozen), 2 if frozen else 0
        if action == "impasse open":
            case = impasse.create_impasse_case(impasse.impasse_id(args.id), args.impact)
            return impasse.save_case(root, case, exclusive=True), 0
        case = impasse.load_case(root, args.id)
        if action == "impasse attempt":
            new = dict(
                id=f"attempt-{len(case['attempts']) + 1}",
                hypothesis=args.hypothesis,
                intervention=args.intervention,
                evidence=comma_list(args.evidence),
                outcome=args.outcome,
                occurredAt=at,
            )
            case = impasse.record_attempt(case, new)
        elif action == "impasse review":
            case = impasse.request_human_review(
                case,
                dict(suspectedRuleId=args.rule, explanation=args.explanation, proposedChange=args.proposal),
            )
        elif action == "impasse decide":
            record = project_path(root, args.record, file=True).relative_to(root.resolve()).as_posix()
            case = impasse.apply_human_decision(
                case, dict(approved=not args.reject, decisionRecord=record, decidedBy=args.by, decidedAt=at)
            )
        elif action == "impasse close":
            case = impasse.close_case(case, dict(closedBy=args.by, closedAt=at, reason=args.reason))
        else:
            case = impasse.record_revalidation(
                case,
                dict(
                    passed=args.result == "passed",
                    evidence=comma_list(args.evidence),
                    updatedArtifacts=comma_list(args.artifacts),
                ),
            )
        impasse.save_case(root, case)
        return case, 2 if case["state"] in {"OPEN", "HUMAN_REVIEW"} else 0
    if action == "doctor":
        value = gates.run_doctor()
        if (root / "aifw.yaml").is_file():
            from .claude import check_project

            # Informational: CI has no Claude Code, so this never changes the exit code.
            try:
                value["claude"] = check_project(root)
            except AifwError as error:
                value["claude"] = dict(status="error", error=f"{error.code}: {error}")
        return value, 0 if value["healthy"] else 2
    if action == "validate":
        require(bool(args.level) != bool(args.change), "Use either --level or --change.")
        require(not args.write or args.change, "--write records evidence for a --change.")
        from .hook_session import record_validation

        if args.change:
            level = specs.load_change(root, args.change)["metadata"]["level"]
            command = f"aifw validate --change {args.change}"
            run = partial(gates.validate_change_workspace, root, args.change, args.write)
        else:
            level, command = args.level, f"aifw validate --level {args.level}"
            run = partial(gates.validate_workspace, root, args.level)
        value = record_validation(root, command, level, run)
        return value, 2 if value["status"] == "blocked" else 0
    raise AifwError("MANIFEST_INVALID", f"Unknown command: {action}")


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    try:
        parser = create_parser()
        args = parser.parse_args(argv)
        if not hasattr(args, "action"):
            parser.print_help()
            return 0
        cwd = Path.cwd()
        root = find_root(cwd)
        if args.action == "init" and root not in {None, cwd}:
            raise AifwError(
                "POLICY_CONFLICT", f"{root / 'aifw.yaml'} already makes this folder part of a project."
            )
        if root is None:
            require(
                args.action in ROOTLESS or (args.action == "change classify" and not args.diff),
                "No aifw.yaml in this folder or above: run `aifw init` first.",
                "NOT_READY",
            )
        value, status = execute(args, root or cwd)
        if value != "":
            print(value if isinstance(value, str) else json_text(value))
        return status
    except AifwError as error:
        print(f"{error.code}: {error}", file=sys.stderr)
        for detail in error.details:
            print(f"- {detail}", file=sys.stderr)
        return 2 if error.code in BLOCKERS else 1
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(str(error), file=sys.stderr)
        return 1
