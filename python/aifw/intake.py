"""Human product intent and agent-owned readiness assessments."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import re

from .brownfield import approve_mapping, assess_adoption, candidate_entities, load_files
from .common import (
    AifwError,
    assets,
    digest,
    human,
    parse_yaml,
    project_path,
    read_json,
    read_yaml,
    require,
    timestamp,
    validate,
    write_yaml,
)
from .context import require_relative
from .discovery import BLUEPRINT, project_files
from .gates import APPROVED, marked_lines, review_verdict
from .specs import drop_intake_request, intake_request
from .workspace import build_workspace_map, load_catalog, write_catalog

INTAKE_REVIEW = ".aifw/intake-review.md"
# What a chat approval covers: none of these may change between the request and the reply.
APPROVAL_FILES = (
    ".aifw/charter.yaml",
    BLUEPRINT,
    INTAKE_REVIEW,
    ".aifw/catalog.yaml",
    ".aifw/adoption/status.yaml",
    ".aifw/adoption/discovery.json",
)
REVIEW_DIGEST = re.compile(r"^[\s*_-]*digest[*_]*\s*:[\s*_`]*([a-f0-9]{64})[\s*_`.]*$", re.IGNORECASE)

PROMPTS = {
    "problem": "Qual problema este projeto precisa resolver?",
    "audiences": "Quem usará ou será afetado pelo resultado?",
    "outcomes": "Como reconheceremos que o projeto teve sucesso?",
    "scope.in": "O que precisa fazer parte da primeira entrega?",
    "scope.out": "O que explicitamente não faz parte desta entrega?",
    "dataClassification": "Que classificação possuem os dados envolvidos?",
    "autonomy": "Quais ações o agente pode executar sem nova aprovação?",
    "documents": "Quais documentos o projeto precisa? Lista de {id, path}; [] para nenhum.",
}

# Narrow on purpose: an auth tokens.ts is no design token, and the scaffold's folder READMEs are no document.
DOCUMENT_PATTERNS = {
    name: re.compile(r"(^|/)(" + pattern + r")$", re.IGNORECASE)
    for name, pattern in {
        "c4": r"c4([-_.][\w.-]*)?\.(md|puml|mmd|dsl)|[\w-]+\.c4|c4/[^/]+\.(puml|mmd|dsl|md)|workspace\.dsl",
        "openapi": r"([\w-]+[-.])?(openapi|swagger)\.(ya?ml|json)",
        "asyncapi": r"([\w-]+[-.])?asyncapi\.(ya?ml|json)",
        "design-tokens": r"design[-_]?tokens(\.[\w-]+)*\.(json|ya?ml|js|ts|css|scss)"
        r"|design[-_]tokens/[^/]+\.(json|ya?ml)|[\w-]+\.tokens\.json",
        "storybook": r"\.storybook/main\.(js|cjs|mjs|ts|tsx)",
        "runbook": r"runbook[\w-]*\.md|runbooks/(?!readme\.md$)[^/]+\.md",
        "observability": r"observability[\w-]*\.(md|ya?ml)|observability/(?!readme\.md$)[^/]+\.(md|ya?ml|json)",
    }.items()
}


def assess_charter(charter):
    missing = []
    if not charter["problem"].strip():
        missing.append("problem")
    for key in ("audiences", "outcomes"):
        if not charter[key]:
            missing.append(key)
    for key in ("in", "out"):
        if not charter["scope"][key]:
            missing.append("scope." + key)
    for key in ("dataClassification", "autonomy", "documents"):
        if key not in charter:
            missing.append(key)
    unknowns = sorted(u["id"] for u in charter["unknowns"] if u["blocking"])
    return dict(
        ready=not missing and not unknowns,
        questions=[dict(field=key, prompt=PROMPTS[key]) for key in missing],
        blockingUnknownIds=unknowns,
    )


def load_charter(root):
    return validate(read_yaml(Path(root) / ".aifw/charter.yaml"), "charter.schema.json")


def blueprint_sections(text):
    """`##` heading (casefold) to whether it has text of its own; comments and subtitles are not text."""
    text = re.sub(r"(?s)<!--.*?-->", "", text)
    # a fenced block is text, and a heading inside it is no heading
    text = re.sub(r"(?ms)^ {0,3}(`{3,}|~{3,}).*?^ {0,3}\1[^\n]*", "code", text)
    parts = re.split(r"(?m)^(##?)[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$", text)
    sections = {}
    for level, title, body in zip(parts[1::3], parts[2::3], parts[3::3]):
        if level == "#":
            continue
        filled = any(line.strip() and not re.match(r"\s*#{1,6}(\s|$)", line) for line in body.splitlines())
        sections[title.casefold()] = filled or sections.get(title.casefold(), False)
    return sections


def assess_blueprint(root):
    result = dict(
        id="project-blueprint",
        owner="agent",
        blockingHumanApproval=True,
        status="current",
        artifact=BLUEPRINT,
    )
    fill = f"Fill the missing sections in {BLUEPRINT}."
    try:
        # utf-8-sig: Windows editors add a BOM, which would hide a heading on the first line.
        text = (Path(root) / BLUEPRINT).read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return dict(
            result,
            status="pending",
            reason="The project blueprint does not exist.",
            nextAction=f"aifw template copy --name project-blueprint.md --output {BLUEPRINT}",
        )
    except (OSError, UnicodeDecodeError):
        # never raise: the session start hook calls this
        return dict(result, status="invalid", reason=f"{BLUEPRINT} cannot be read.", nextAction=fill)
    sections = blueprint_sections(text)
    template = (assets() / "templates/project-blueprint.md").read_text(encoding="utf-8")
    required = re.findall(r"(?m)^##[ \t]+(.+?)[ \t]*$", template)
    if missing := [title for title in required if not sections.get(title.casefold())]:
        reason = f"Missing or empty blueprint sections: {'; '.join(missing)}."
        return dict(result, status="invalid", reason=reason, nextAction=fill)
    return dict(result, reason="Every blueprint section is filled.")


def review_digest(root, charter):
    """What the content check covers; approving does not change it, and neither do line endings."""
    content = {k: v for k, v in charter.items() if k not in ("approval", "state")}
    text = (Path(root) / BLUEPRINT).read_text(encoding="utf-8-sig")
    return digest(dict(charter=content, blueprint=text))


def review_gap(root, current):
    """What the content check of `current` still lacks; None when nothing."""
    try:
        text = (Path(root) / INTAKE_REVIEW).read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return f"The content check {INTAKE_REVIEW} does not exist."
    except (OSError, UnicodeDecodeError):
        # never raise: the session start hook calls this
        return f"{INTAKE_REVIEW} cannot be read."
    if current not in [match.group(1).lower() for match in marked_lines(text, REVIEW_DIGEST)]:
        return f"{INTAKE_REVIEW} has no line `Digest: {current}` for the current Charter and blueprint."
    verdict = review_verdict(text)
    if verdict not in APPROVED:
        found = f"says {verdict}" if verdict else "has no line `Resultado:`"
        return f"{INTAKE_REVIEW} {found}; it must say aprovado or aprovado com ressalvas."
    return None


def assess_intake(root):
    charter = load_charter(root)
    assessment = assess_charter(charter)
    agents = []
    if charter["projectType"] == "existing":
        agents.append(assess_adoption(root))
    blueprint = assess_blueprint(root)
    agents.append(blueprint)
    for question in assessment["questions"]:
        if question["field"] == "documents":
            files = project_files(root)
            question["found"] = {
                name: hits
                for name, pattern in DOCUMENT_PATTERNS.items()
                if (hits := [f for f in files if pattern.search(f)])
            }
    approved = charter_approved(charter)
    result = dict(
        assessment,
        charterApproved=approved,
        complete=assessment["ready"] and approved and all(a["status"] == "current" for a in agents),
        agentAssessments=agents,
    )
    if assessment["ready"] and not approved and blueprint["status"] == "current":
        blueprint["reviewDigest"] = review_digest(root, charter)
        gap = review_gap(root, blueprint["reviewDigest"])
        result["nextAction"] = (
            f"Delegate the content check to aifw-qa and write {INTAKE_REVIEW}: {gap}"
            if gap
            else "aifw intake request-approval (fallback, in the person's terminal: "
            "aifw intake approve --by human:<identity>)"
        )
        # the request would fail until the discovery is applied and current
        if (
            not gap
            and charter["projectType"] == "existing"
            and agents[0]["status"] not in ("current", "review-required")
        ):
            result["nextAction"] = agents[0]["nextAction"]
    return result


def charter_approved(charter):
    """Approved and unchanged since: editing an approved Charter requires approving it again."""
    approval = charter.get("approval") or {}
    content = {k: v for k, v in charter.items() if k != "approval"}
    return charter.get("state") == "approved" and approval.get("contentDigest") == digest(content)


def require_ready(charter):
    assessment = assess_charter(charter)
    require(
        assessment["ready"],
        "Project Charter is not ready.",
        "NOT_READY",
        [q["field"] for q in assessment["questions"]] + assessment["blockingUnknownIds"],
    )


def approve_charter(charter, by, at):
    human(by)
    timestamp(at)
    require_ready(charter)
    approved = dict(deepcopy(charter), state="approved")
    approved.pop("approval", None)
    approved["approval"] = dict(approvedBy=by, approvedAt=at, contentDigest=digest(approved))
    return approved


def require_reviewed(root, charter):
    """Charter ready, map filled and content checked: the intake approval minus the adoption."""
    require_ready(charter)
    blueprint = assess_blueprint(root)
    require(blueprint["status"] == "current", blueprint["reason"], "NOT_READY")
    gap = review_gap(root, review_digest(root, charter))
    require(not gap, gap, "NOT_READY")


def approve_workspace(root, by, at):
    charter = approve_charter(load_charter(root), by, at)
    require_reviewed(root, charter)
    write_yaml(Path(root) / ".aifw/charter.yaml", charter)
    catalog = load_catalog(root)
    catalog["project"]["purpose"] = charter["problem"]
    write_catalog(root, catalog)
    drop_intake_request(root)  # answered here: the waiting session unfreezes
    return dict(charter=charter, projectMapDigest=build_workspace_map(root, write=True)["digest"])


def approval_covers(root):
    """What one reply would approve now; NOT_READY says what is still missing."""
    charter = load_charter(root)
    covers = []
    # once the Charter is approved the map is a living document: only the adoption is checked
    if not charter_approved(charter):
        require_reviewed(root, charter)
        covers = ["charter", "blueprint"]
    if charter["projectType"] == "existing":
        adoption = assess_adoption(root)
        require(
            adoption["status"] in ("current", "review-required"),
            f"{adoption['reason']} Next: {adoption.get('nextAction')}",
            "NOT_READY",
        )
        if adoption["status"] == "review-required":
            candidate_entities(load_files(root)[0], load_catalog(root))
            covers.append("adoption")
    require(covers, "The Charter is approved and no adoption is pending: nothing to approve.", "NOT_READY")
    return covers


def approval_digest(root):
    files = {name: Path(root) / name for name in APPROVAL_FILES}
    return digest({name: sha256(f.read_bytes()).hexdigest() for name, f in files.items() if f.is_file()})


def request_approval(root, at):
    """Mark the intake as waiting for the person's reply in the chat."""
    try:
        covers = approval_covers(root)
        seen = approval_digest(root)
    except Exception:
        drop_intake_request(root)  # a failed request leaves neither a request nor its owner
        raise
    write_yaml(intake_request(root), dict(requestedAt=at, digest=seen))
    return dict(status="awaiting-approval", covers=covers)


def approve_from_chat(root, seen, by, at):
    """Called for the person's reply only; everything is checked before the first write."""
    try:
        covers = approval_covers(root)
        require(approval_digest(root) == seen, "The intake files changed after the request.", "NOT_READY")
    except Exception as error:  # noqa: BLE001 - a file gone or garbled must reach the person too
        raise AifwError(
            getattr(error, "code", "NOT_READY"),
            f"{error} Nada foi aprovado; peça de novo com `aifw intake request-approval`.",
        ) from error
    if "adoption" in covers:
        approve_mapping(root, by, at)
    if "charter" in covers:
        approve_workspace(root, by, at)
    return covers


EDITABLE_FIELDS = {
    "problem",
    "audiences",
    "outcomes",
    "scope.in",
    "scope.out",
    "constraints",
    "dataClassification",
    "autonomy",
    "documents",
    "technicalPreference",
    "unknowns",
}


def parse_charter_value(field, raw):
    """Text fields keep the person's words; lists and objects are YAML, a lone text becomes a list."""
    require(field in EDITABLE_FIELDS, f"Editable fields: {', '.join(sorted(EDITABLE_FIELDS))}.")
    schema = read_json(assets() / "schemas/charter.schema.json")
    node = schema
    for key in field.split("."):
        node = node["properties"][key]
        if "$ref" in node:
            node = schema["definitions"][node["$ref"].rsplit("/", 1)[-1]]
    if node.get("type") == "string":
        return raw
    value = parse_yaml(raw, "--value")
    # A text that YAML does not read as a list goes in as written: YAML would cut `#...` or map `a: b`.
    return [raw] if node.get("type") == "array" and not isinstance(value, list) else value


def set_charter_field(root, field, value):
    """Record one human decision in the Charter; editing an approved Charter reopens it."""
    require(field in EDITABLE_FIELDS, f"Editable fields: {', '.join(sorted(EDITABLE_FIELDS))}.")
    charter = load_charter(root)
    target, *parents = charter, *field.split(".")[:-1]
    for key in parents:
        target = target.setdefault(key, {})
    target[field.split(".")[-1]] = value
    reopened = charter.get("state") == "approved"
    if reopened:
        charter["state"] = "draft"
        charter.pop("approval", None)
    validate(charter, "charter.schema.json")
    if field == "documents":
        ids = [d["id"] for d in value]
        require(len(ids) == len(set(ids)), "Each document id can appear only once.")
        for document in value:
            require(document["path"].strip(), "A document path cannot be blank.")
            # Stored with `/`: a `\\` path written on Windows would not resolve on POSIX.
            document["path"] = require_relative(document["path"])
            project_path(root, document["path"])
    write_yaml(Path(root) / ".aifw/charter.yaml", charter)
    return dict(field=field, reopened=reopened, **assess_charter(charter))
