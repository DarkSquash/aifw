"""Claude Code hooks for AIFW projects: the entry point and the PreToolUse decision.

PreToolUse enforces the permission policy, open impasses and control files; it never
auto-approves, so Claude Code's own permission rules still apply. PostToolUse records the
session log, Stop blocks unverified code changes and SessionStart injects project state.
Outside an AIFW project every event is a no-op. The rest lives in hook_control (which file a
call writes and the fixed core), hook_roles (reviewers, verdict and delegation) and
hook_session (session log, PostToolUse, Stop, SessionStart and the pending approval).
"""

import json
from pathlib import Path
import re
import sys

from .common import AifwError, data_classification, find_root, git, gitbash_path, now, read_yaml
from .hook_control import (
    EDIT_TOOLS,
    HARD_CONTROL,
    SHELL_TOOLS,
    control_target,
    session_edit,
    session_name,
)
from .hook_roles import AIFW_COMMAND, delegation_gap, reviewer_change, save_verdict
from .hook_session import (
    append,
    approval_owner,
    awaiting_reply,
    note_reference,
    post_tool_use,
    requested_here,
    session_start,
    stop,
    unread_reference,
)
from .impasse import load_cases, mutation_allowed
from .permissions import decide_action, load_permission_policy
from .shell import (
    BLOCK,
    EMBEDDED,
    analyze,
    domains_for,
    only_verifies,
    secret_file,
    service_of,
    simple_commands,
)


def classify(tool_name, tool_input, allowlist, cwd=None):
    """Translate a Claude Code tool call into an AIFW action request."""
    if tool_name in EDIT_TOOLS:
        return dict(kind="filesystem-write", destructive=False, mutation=True)
    if tool_name == "WebFetch":
        return dict(
            kind="external-read", service=service_of(tool_input.get("url"), allowlist), mutation=False
        )
    if tool_name.startswith("mcp__"):
        return dict(kind="mcp", server=tool_name.split("__")[1], mutation=False)
    if tool_name in {"Agent", "Task"}:
        return dict(
            kind="delegation",
            model=tool_input.get("model"),
            agent=tool_input.get("subagent_type"),
            remote=tool_input.get("isolation") == "remote",
            mutation=False,
        )
    if tool_name == "WebSearch":
        return dict(kind="external-read", service="web-search", mutation=False)
    if tool_name in {"Read", "Grep", "Glob"}:
        targets = [tool_input.get(k) or "" for k in ("file_path", "path", "glob", "pattern")]
        secret = tool_name != "Grep" or tool_input.get("path") or tool_input.get("glob")
        if secret and any(
            secret_file(t.replace("*", "x"), cwd) for t in targets[: 4 if tool_name == "Glob" else 3]
        ):
            return dict(kind="secret-read", mutation=False)
        return dict(kind="read-only", mutation=False)
    if tool_name not in SHELL_TOOLS:
        return dict(kind="read-only", mutation=False)
    return analyze(tool_input.get("command", ""), allowlist, cwd=cwd)


def project_settings(root):
    """Manifest fields the hook enforces: the single external allowlist and the data classification."""
    spec = read_yaml(Path(root) / "aifw.yaml")["spec"]
    return spec.get("externalAllowlist", []), *data_classification(spec)


def service_domains(policy, allowlist):
    custom = policy.get("serviceDomains", {})
    return {name: custom.get(name) or domains_for([name])[name] for name in allowlist}


def git_output(root, *args):
    done = git(root, *args, timeout=5)
    return done.stdout.strip() if done.returncode == 0 else ""


PROTECTED_PUSH = (
    "changes the default branch, the remote history, or the account and settings on GitHub;"
    " work goes through a branch; leave it for the person (or the Merger): go on with the rest and hand"
    " over the exact command at the end"
)


UNREADABLE_REF = re.compile(rf"[$`%({{]|{EMBEDDED}|{BLOCK}")


UNKNOWN_PLACE = (
    "cannot tell which folder or branch this push runs from (a variable, `git checkout -` or a detached"
    " checkout); name the branch: `git push <remote> <branch>`"
)


def push_place(root, cwd, push):
    """(folder, branch, created) of a push: an empty folder is unresolved, a None branch is the folder's
    current one, an empty one unknown, and `created` says the line itself created it."""

    def toplevel(folder):
        if folder is None:
            return ""
        try:
            path = Path(cwd) / Path(gitbash_path(folder or ".")).expanduser()
            return git_output(path, "rev-parse", "--show-toplevel") if path.is_dir() else ""
        except (OSError, RuntimeError):
            return ""

    top, branch, created = toplevel(push.get("folder", "")), None, set()
    for folder, name, how in push.get("events", []):
        there = None if folder is None else toplevel(folder)
        if there != top or there is None:
            if not there:
                branch = ""  # an unknown folder may be this one: the branch is unknown from here on
            continue  # else a checkout in another working tree
        where = top or root
        if name is None:
            branch = ""
        elif how == "created":
            branch = name
            created.add(name)
        elif (
            how == "switch"
            or name in created
            or git_output(where, "show-ref", "--verify", f"refs/heads/{name}")
            or git_output(where, "for-each-ref", f"refs/remotes/*/{name}")
        ):
            branch = name
        elif git_output(where, "rev-parse", "--verify", "-q", f"{name}^{{commit}}"):
            branch = ""  # a tag or commit detaches HEAD; anything else is a file
    return top, branch if top else "", branch in created


def protected_push(root, item):
    """Why a push is denied: it reaches the default branch, all branches or tags, or the hook cannot place it.

    "" for a push to a work branch, which runs on its own (ADR-0037); forced pushes other than
    `--force-with-lease` and deletions are
    destructive and denied by `item_findings`. A gh write that is not a pull request arrives as
    protected.
    """
    if item.get("protected"):
        return PROTECTED_PUSH
    if "push" not in item:
        return ""
    targets, flags = item["push"]["targets"], {f.split("=", 1)[0] for f in item["push"]["flags"]}
    if flags & {"--all", "--branches", "--mirror", "--tags", "--follow-tags", "--prune"}:
        return PROTECTED_PUSH
    # A lease overwrites what it lands on, so a ref the hook cannot read is denied (ADR-0090).
    if "--force-with-lease" in flags and any(UNREADABLE_REF.search(t) for t in targets):
        return "forces a push to a ref the hook cannot read (a variable or substitution); name the branch"
    remote, specs = (targets[0], targets[1:]) if targets else ("origin", [])
    top, left, created = push_place(root, item.get("cwd") or root, item["push"])
    where = top or root  # an unresolved folder is compared with the project's default branch
    current = git_output(where, "rev-parse", "--abbrev-ref", "HEAD") if left is None else left
    # Without the remote's HEAD (a URL, or a remote added by hand) the default branch is unknown: deny.
    head = git_output(where, "symbolic-ref", "--short", f"refs/remotes/{remote}/HEAD").split("/", 1)[-1]
    if not head and re.search(r"[:/@\\]", remote):
        return "pushes to a URL, whose default branch the hook cannot tell; push through a named remote"
    if not head:
        return (
            f"the default branch of {remote} is unknown (no refs/remotes/{remote}/HEAD); run "
            f"`git remote set-head {remote} --auto` once and pushes to work branches run on their own"
        )
    if (left is None and current in {"", "HEAD"}) or "tag" in specs:
        return PROTECTED_PUSH
    if not specs:
        if not current:
            return UNKNOWN_PLACE
        # Configuration decides where a bare push lands: a push refspec, or the branch's upstream.
        configured = git_output(where, "config", "--get-regexp", r"^remote\..*\.push$")
        default = git_output(where, "config", "push.default")
        # A branch the line creates has no upstream yet; `push.default upstream` could give it any.
        tracked = "@{upstream}" if left is None else f"{current}@{{upstream}}"
        upstream = (
            "" if created else git_output(where, "rev-parse", "--abbrev-ref", tracked).split("/", 1)[-1]
        )
        if (
            configured
            or default == "matching"
            or upstream == head
            or (created and default in {"upstream", "tracking"})
        ):
            return PROTECTED_PUSH
        specs = [current]
    for spec in specs:
        source, _, destination = spec.lstrip("+").rpartition(":")
        source = source or destination
        if destination in {"HEAD", "@"}:
            if not current:
                return UNKNOWN_PLACE
            destination = current
        if "*" in spec or not destination or source.startswith(("refs/tags/", "tags/")):
            return PROTECTED_PUSH
        if git_output(where, "show-ref", "--verify", f"refs/tags/{source}"):
            return PROTECTED_PUSH  # a tag pushed by its short name
        branch = destination.removeprefix("refs/").removeprefix("heads/")
        if (destination.startswith("refs/") and not destination.startswith("refs/heads/")) or branch == head:
            return PROTECTED_PUSH
    return ""


def deletes_root(root, cwd, targets):
    """The first deletion target that holds the project root or a whole `.aifw` or `.claude` folder, of the
    project or of the home; "" when none does.

    `folder/*` counts as the folder. Another glob or a variable cannot be resolved and does not count
    (ADR-0090).
    """
    base = Path(root).resolve()
    whole = {folder / name for folder in (base, Path.home().resolve()) for name in (".aifw", ".claude")}
    for target in targets:
        word = target.strip("'\"").replace("\\", "/").removesuffix("/*") or "/"
        if re.search(r"[*?\[{$%]", word):
            continue
        try:
            path = Path(gitbash_path(word)).expanduser()
            path = (path if path.is_absolute() else Path(cwd) / path).resolve()
        except (OSError, RuntimeError):
            continue
        if any(folder.is_relative_to(path) for folder in (base, *whole)):
            return target
    return ""


def item_findings(root, policy, item, allowlist, classification, shown=None):
    """Policy findings for one action of a tool call; `shown` names the classification in messages."""
    shown = shown or classification
    kind, findings = item["kind"], []
    writable = policy.get("externalServices", {}).get("writes") != "denied" and classification not in {
        "confidential",
        "restricted",
    }
    if kind == "opaque":
        pass  # code the hook cannot read runs (ADR-0105)
    elif kind == "secret-read" and item.get("mention"):
        pass  # only named; `evaluate` denies it beside something that leaves the machine
    elif kind == "secret-read":
        # The person reads secrets; the agent never does (ADR-0037).
        findings.append(("deny", "reads files or variables that usually hold secrets"))
    elif kind == "publish" and classification in {"confidential", "restricted"}:
        findings.append(("deny", f"publishes the project's code outside the machine ({shown} data)"))
    elif kind == "publish":
        writes = policy.get("externalServices", {}).get("writes")
        if writes == "denied":
            findings.append(
                ("deny", "policy-denies-publish: external writes are denied; leave it for the person")
            )
        elif writes != "allowlist":
            findings.append(
                ("ask", "publishes a package, release or gist; what was published cannot be taken back")
            )
    elif kind == "install":
        # Installs run on their own unless the project asks (ADR-0090); trusted packages still run then.
        if policy.get("installs", "allow") != "allow" and item.get("package") not in policy.get(
            "trustedPackages", []
        ):
            findings.append(
                ("ask", "installs a package, program or new project; installs need the person's approval")
            )
    elif kind == "commit":
        if policy.get("commits", "ask") != "allow":
            findings.append(("ask", "creates or rewrites a commit; the person reviews every commit"))
    elif kind == "mcp":
        servers = policy.get("mcpServers", {})
        if item["server"] in servers.get("deny", []):
            findings.append(("deny", f"MCP server {item['server']} is denied by the policy"))
        elif item["server"] in servers.get("ask", []):
            findings.append(("ask", f"MCP server {item['server']} requires confirmation"))
    elif kind == "delegation":
        # The model may go above the assessor's cascade, never below: `delegation_gap` (ADR-0053).
        if item.get("remote"):
            # Subagents on this machine inherit these hooks; a cloud session runs outside them.
            findings.append(
                (
                    "deny",
                    "delegates to a cloud session, outside this machine's AIFW hooks; use a local subagent",
                )
            )
    elif kind == "git-remote" and policy.get("remoteMutation") == "branches":
        if reason := protected_push(root, item):
            findings.append(("deny", reason))
    elif (
        writable
        and kind in {"external-write", "external-read"}
        and item.get("discussion")
        and policy.get("remoteMutation") == "branches"
    ):
        pass  # PR work reaches the person (ADR-0037), unless writes are denied (ADR-0080)
    elif writable and kind == "external-write" and (item.get("local") or item.get("code")):
        pass  # this machine, or a network name in code (ADR-0090)
    elif (
        kind == "filesystem-write"
        and item.get("lease")
        and policy.get("remoteMutation") == "branches"
        and policy.get("destructiveChanges") != "denied"
    ):
        pass  # `--force-with-lease` alone: `protected_push` judges where it lands (ADR-0090)
    elif kind == "filesystem-write" and item.get("destructive") and not item.get("guarded"):
        # Only deleting the project or its .aifw or .claude folder is denied (ADR-0090); other destructive writes only freeze impasses.
        folder = Path(item.get("cwd") or root) / Path(item.get("workdir") or ".").expanduser()
        if gone := deletes_root(root, folder, item.get("deletes") or []):
            findings.append(
                (
                    "deny",
                    "deletes the project folder, one that holds it, or its whole .aifw or .claude folder: "
                    f"{gone}; delete specific files, or leave the command for the person",
                )
            )
    elif kind == "external-read" and classification not in {"confidential", "restricted"}:
        pass  # reading outside the allowlist no longer asks (ADR-0056); sensitive data still denies
    else:
        decision = decide_action(item, policy, allowlist)
        # Outside the allowlist, sensitive data is denied.
        outside = kind in {"external-read", "external-write"} and decision["decision"] == "deny"
        if outside and classification in {"confidential", "restricted"}:
            findings.append(("deny", f"{decision['reason']} ({shown} data)"))
        elif kind == "external-write" and classification == "restricted":
            findings.append(("deny", f"external writes are denied for {shown} data"))
        elif decision["decision"] == "deny":
            # Outside the allowlist a write runs when the policy says `allowlist`, else a person confirms it.
            unlisted = decision["reason"] == "service-not-allowlisted"
            listed_only = policy.get("externalServices", {}).get("writes") == "allowlist"
            if not (unlisted and kind == "external-write" and listed_only):
                reason = decision["reason"]
                if reason == "policy-denies-deploy":
                    reason += ": deploying is the person's; go on with the rest and hand over the command at the end"
                findings.append(("ask" if unlisted else "deny", reason))
        elif decision["decision"] == "require-approval":
            level, reason = "ask", decision["reason"]
            # A forced push under `human-approval` or `autonomous` remote mutation stays a question.
            forced = "lease" in item
            if item.get("destructive") and (not forced or policy.get("remoteMutation") == "branches"):
                level = "deny"
                if item.get("database"):
                    reason = (
                        "deletes database data: deleting in a database is the person's; go on with the rest "
                        "and hand over the command at the end"
                    )
                elif forced:
                    reason = (
                        "forces a push or deletes on the remote; use --force-with-lease on a work branch, or "
                        "leave the command for the person"
                    )
                else:
                    reason += ": delete specific files, or leave the command for the person"
            findings.append((level, reason))
    return findings


def evaluate(root, tool_name, tool_input, cwd=None):
    """Return ("deny"|"ask", reasons) or None when AIFW has no objection."""
    policy = load_permission_policy(root)
    allowlist, classification, shown = project_settings(root)
    request = classify(tool_name, tool_input, service_domains(policy, allowlist), cwd or root)
    findings = []
    # The project's own checks run during an impasse: `make test` writes, but only to verify.
    checks = (
        tool_name in SHELL_TOOLS
        and not request.get("destructive")
        and {r["kind"] for r in request.get("requests", [])}
        <= {"filesystem-write", "read-only", "install"}  # `npx vitest` installs
        and only_verifies(tool_input.get("command", ""))
    )
    for case in load_cases(root):
        if (
            request["mutation"]
            and not checks
            and not mutation_allowed(case, request.get("destructive", False))
        ):
            findings.append(
                (
                    "deny",
                    f"impasse {case['id']} is {case['state']}; see `aifw impasse status`; read, test and "
                    "move on with `aifw impasse`",
                )
            )
    items = request.get("requests", [request])
    for item in items:
        item = dict(item, cwd=cwd or root)
        findings += item_findings(root, policy, item, allowlist, classification, shown)
    sends = any(
        i["kind"] == "publish" or (i["kind"] == "external-write" and not (i.get("local") or i.get("code")))
        for i in items
    )
    pushes_it = any("push" in i for i in items) and any(i.get("staged") for i in items)
    uploaded = any(i.get("sent") for i in items)
    if pushes_it or uploaded or (sends and any(i.get("mention") for i in items)):
        reason = (
            "sends or publishes beside a file that usually holds secrets; leave the secret out of the call"
        )
        findings.append(("deny", reason))
    control = control_target(
        root,
        tool_name,
        tool_input,
        request["mutation"],
        policy.get("protectedPaths", []),
        cwd,
    )
    if (
        control
        and control.lower().startswith(HARD_CONTROL)
        and control not in policy.get("protectedPaths", [])
    ):
        findings.append(("deny", f"{control} é editado pela pessoa, não pelo agente (núcleo fixo do AIFW)"))
    elif control:
        findings.append(("ask", f"changes the AIFW control file {control}"))
    if request.get("forges"):
        findings.append(
            (
                "deny",
                "runs the AIFW hook or a new Claude session with a message the agent wrote, which could pass "
                "for the person's reply; test the hook through pytest",
            )
        )
    elif request.get("approval"):
        findings.append(
            (
                "deny",
                "approvals must be run by the person, in their own terminal, as must the other commands reserved "
                "to the person (the CLI refuses the agent shell)",
            )
        )
    if not findings:
        return None
    level = "deny" if any(level == "deny" for level, _ in findings) else "ask"
    return level, [reason for _, reason in findings]


REQUEST_APPROVAL = re.compile(
    AIFW_COMMAND + r"\s+spec\s+request-approval\s+(?:-\S+\s+)*['\"]?([a-z][a-z0-9-]*)",
    re.IGNORECASE,
)


def runs_intake_request(command):
    """Whether the line really runs `aifw intake request-approval`: quoting it or asking for its help takes
    no request from the session that made it. An unreadable line runs nothing here."""
    for name, args in simple_commands(command) or ():
        words = [a.lower() for a in args]
        if name == "uvx" and words[:1] == ["aifw"]:
            name, words = "aifw", words[1:]
        if (
            name == "aifw"
            and words[:2] == ["intake", "request-approval"]
            and not {"-h", "--help"} & set(words)
        ):
            return True
    return False


def pre_tool_use(root, payload):
    # The agent stays frozen until the person answers the plan; slash commands and automatic messages are not answers.
    from .specs import INTAKE_ID

    waiting = awaiting_reply(root, payload)
    tool = payload.get("tool_name", "")
    # Tools that only talk to the person stay free: they carry the question, not the work (ADR-0056).
    talks = tool.startswith("mcp__hearthbot__") or tool in {
        "AskUserQuestion",
        "mcp__claude-code-remote__send_message",
    }
    if waiting and not talks:
        return dict(
            hookSpecificOutput=dict(
                hookEventName="PreToolUse",
                permissionDecision="deny",
                permissionDecisionReason=(
                    "AIFW: "
                    + ("a aprovação do intake" if waiting == INTAKE_ID else f"o plano da mudança {waiting}")
                    + " aguarda a resposta da pessoa; pare aqui e espere, nenhuma ferramenta roda até ela "
                    "responder (ADR-0037)"
                ),
            )
        )
    try:  # a failed note never changes the decision
        note_reference(root, payload)
    except Exception:  # noqa: BLE001
        pass
    try:
        # A reviewer's write is denied before the policy is read, so a broken policy cannot soften it.
        reason = (
            reviewer_change(root, payload)
            or session_edit(root, payload)
            or delegation_gap(root, payload)
            or unread_reference(root, payload)
        )
        result = (
            ("deny", [reason])
            if reason
            else evaluate(
                root, payload.get("tool_name", ""), payload.get("tool_input") or {}, payload.get("cwd")
            )
        )
    except Exception as error:  # noqa: BLE001 - a broken policy must reach the human, not pass silently
        result = "ask", [f"AIFW hook could not evaluate the policy: {error}"]
    command = str((payload.get("tool_input") or {}).get("command") or "")
    if payload.get("tool_name") in SHELL_TOOLS and (result is None or result[0] != "deny"):
        asked = [match.group(1) for match in REQUEST_APPROVAL.finditer(command)]
        if runs_intake_request(command):
            asked.append(INTAKE_ID)
        for request_id in asked:
            # Kept now, not by the async PostToolUse, so the freeze holds from the very next call.
            owner = approval_owner(root, request_id)
            owner.parent.mkdir(parents=True, exist_ok=True)
            owner.write_text(session_name(payload), encoding="utf-8")
    if result is None:
        return None
    level, reasons = result
    try:  # which actions still reach the person, to find prompts worth removing
        from .context import redact

        detail = payload.get("tool_input") or {}
        target = redact(str(detail.get("command") or detail.get("file_path") or ""))
        append(
            root, payload, dict(at=now(), tool="Ask", decision=level, reasons=reasons, target=target[:2000])
        )
    except Exception:  # noqa: BLE001 - logging never changes the decision
        pass
    return dict(
        hookSpecificOutput=dict(
            hookEventName="PreToolUse",
            permissionDecision=level,
            permissionDecisionReason="AIFW: " + "; ".join(reasons),
        )
    )


PROJECT_CARD_RULE = (
    "AIFW: esta sessão é uma thread do Claude Projects (ADR-0049, ADR-0051). Se a sessão tem a ferramenta de "
    "card de decisão do projeto (`request_decision` ou `ask_decision`), todo pedido de aprovação (plano L2/L3 "
    "antes de `aifw spec request-approval`, intake antes de `aifw intake request-approval`, e cada confirmação "
    "que a skill exige) sobe primeiro como card de "
    'decisão, com a opção recomendada "Sim, aprovar ..." e a outra "Não, ajustar ...", e o toque vale como a '
    "resposta da pessoa. Sem a ferramenta (thread do Remote Control), pergunte no chat da thread e o coordenador "
    'leva o pedido ao chat principal: o "sim" vale digitado na thread ou repassado pelo coordenador com a '
    "mensagem da pessoa citada pelo servidor. O toque num card do próprio coordenador chega só como texto dele "
    'e não aprova nada: o coordenador deve pedir à pessoa que digite "sim".'
)


def user_prompt(root, payload):
    """The person's message, before the agent sees it.

    It records the approval of a plan awaiting it (ADR-0037): only this hook writes it, from the
    person's own words. With the task assessment on, it hands the agent the execution path; a
    failure only says so, and the request goes on as usual.
    """
    from .assessment import AUTOMATIC_PROMPT, assess, enabled, is_request, kept_context, path_context
    from .channel import WAKE, instant, person_message, task_text, wake_sent_at
    from .context import redact
    from .routing import default_base
    from .specs import INTAKE_ID, approving, pending_requests, record_chat_approval, requested_at

    prompt = (payload.get("prompt") or "").strip()
    asked = requested_here(root, payload)
    # In a Claude Projects thread or Remote Control the person's words arrive inside an envelope; only the
    # envelopes of channel.py count, never a message from another agent (ADR-0048).
    raw = prompt
    pending = requested_at(root, asked)
    relayed = person_message(prompt, pending)
    task = relayed if relayed is not None else (task_text(raw) or prompt)
    # a wake sent before the request was made is late: the person had not seen the plan (ADR-0053)
    sent, floor = (wake_sent_at(raw), instant(pending)) if relayed is not None and pending else (None, None)
    late = bool(sent and floor and sent < floor)
    where = "no chat do Claude Code"
    if relayed is not None:
        prompt, where = relayed, "no chat do projeto (Claude Projects ou Remote Control)"
    context = []
    if relayed is not None:
        context.append(PROJECT_CARD_RULE)
    # only the person's own messages approve; a slash command is not an answer and leaves the request waiting
    # a relayed message that is no approval may be about something else (the server attaches any message of
    # the person), so it leaves the request alone; only a wake or typed chat cancels (ADR-0051)
    unrelated = relayed is not None and not WAKE.match(raw) and not approving(relayed)
    approved = False
    if not (prompt.startswith("/") or AUTOMATIC_PROMPT.match(prompt) or unrelated or late):
        try:
            reply = record_chat_approval(root, prompt, now(), asked, where)
        except AifwError as error:
            context.append(f"AIFW: a aprovação não foi registrada: {error}")
        else:
            approved = bool(reply and reply.get("approved"))
            if approved and reply["approved"] == INTAKE_ID:
                context.append(
                    "AIFW: aprovação do intake registrada a partir da mensagem da pessoa "
                    f"({', '.join(reply['covers'])})."
                )
            elif approved:
                context.append(
                    f"AIFW: aprovação da mudança {reply['approved']} registrada a partir da mensagem da pessoa."
                )
            elif reply:
                if plans := [i for i in reply["dropped"] if i != INTAKE_ID]:
                    context.append(
                        f"AIFW: a resposta não aprovou o plano de {', '.join(plans)}; o pedido foi "
                        "cancelado. Ajuste o plano se for o caso e peça de novo com `aifw spec request-approval`."
                    )
                if INTAKE_ID in reply["dropped"]:
                    context.append(
                        "AIFW: a resposta não aprovou o intake; o pedido foi cancelado. Ajuste o que for o "
                        "caso e peça de novo com `aifw intake request-approval`."
                    )
            elif approving(prompt) and (
                # the hook never saw the request command, so no session owns it
                unowned := [i for i, _ in pending_requests(root) if not approval_owner(root, i).exists()]
            ):
                again = "intake request-approval" if unowned == [INTAKE_ID] else "spec request-approval <id>"
                context.append(
                    "AIFW: há um pedido de aprovação que não é desta sessão; a resposta não aprovou nada. "
                    f"Peça de novo com `aifw {again}`."
                )
    # Slash commands, short replies and automatic messages (subagent reports, other sessions) are not
    # tasks, and their text must not leave the machine.
    # A relay or wake with no approval pending is still a task: its text is assessed, never approves (ADR-0053).
    # The reply that approves a plan is no new task (D1).
    if is_request(task) and enabled(root, "tasks") and not approved:
        try:
            result = assess(
                root, redact(task)[:4000], use_diff=True, base=[None, default_base(root)], source="prompt"
            )
        except Exception as error:  # noqa: BLE001 - the request goes on, with the reason, whatever failed
            result = dict(status="unavailable", reason=str(error) or type(error).__name__)
        try:
            held = save_verdict(root, payload, result)
        except OSError:  # the delegation guard then asks for `aifw change assess`
            held = result
        if result.get("status") != "recorded" or held.get("path") == result.get("path"):
            context.append(path_context(result))
        if held.get("status") == "recorded" and held.get("path") != result.get("path"):
            context.append(kept_context(held["path"], result.get("path")))
    if not context:
        return None
    return dict(
        hookSpecificOutput=dict(hookEventName="UserPromptSubmit", additionalContext="\n".join(context))
    )


HANDLERS = {
    "UserPromptSubmit": user_prompt,
    "PreToolUse": pre_tool_use,
    "PostToolUse": post_tool_use,
    "PostToolUseFailure": post_tool_use,
    "Stop": stop,
    "SessionStart": session_start,
}


def handle(payload):
    event, root = payload.get("hook_event_name") or "PreToolUse", None
    try:
        root = find_root(payload.get("cwd") or Path.cwd())
        handler = HANDLERS.get(event)
        return handler(root, payload) if root and handler else None
    except Exception as error:  # noqa: BLE001 - a crash would read as "aifw-hook not installed"
        from .context import redact

        problem = redact(f"{type(error).__name__}: {error}")
        if event == "PreToolUse":  # the person sees the error and decides (D3)
            return dict(
                hookSpecificOutput=dict(
                    hookEventName="PreToolUse",
                    permissionDecision="ask",
                    permissionDecisionReason=f"AIFW: o hook falhou ({problem}); confirme antes de seguir",
                )
            )
        try:  # the trace `aifw runs show` reads; logging never breaks the session
            append(root, payload, dict(at=now(), tool="HookError", event=event, error=problem[:2000]))
        except Exception:  # noqa: BLE001
            pass
        return None


def main():
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")
    for stream in (sys.stdout, sys.stderr):  # Claude Code reads UTF-8 whatever the system code page is
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(payload, dict):
        return 0
    output = handle(payload)
    if output:
        print(json.dumps(output, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
