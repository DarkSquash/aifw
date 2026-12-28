"""Project scaffolding and deterministic architecture map generation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import tomllib

from . import __version__
from .common import (
    assets,
    ignore_local_logs,
    normalize,
    read_json,
    read_yaml,
    require,
    sort_key,
    validate,
    write_yaml,
)
from .discovery import read_manifest, uses_flutter


def load_manifest(root):
    return validate(read_yaml(Path(root) / "aifw.yaml"), "project-manifest.schema.json")


def load_catalog(root):
    return validate(read_yaml(Path(root) / ".aifw/catalog.yaml"), "catalog.schema.json")


def write_catalog(root, catalog):
    validate(catalog, "catalog.schema.json")
    write_yaml(Path(root) / ".aifw/catalog.yaml", catalog)


def cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def build_project_map(data):
    entities = sorted(deepcopy(data["entities"]), key=lambda e: (sort_key(e["kind"]), sort_key(e["id"])))
    ids = [e["id"] for e in entities]
    require(len(ids) == len(set(ids)), "Duplicate catalog entity id.")
    lines = [
        f"# PROJECT_MAP — {data['project']['name']}",
        "",
        "> Compiled entrypoint. Edit authoritative sources, then regenerate this file.",
        "",
        "## Project",
        "",
        "| Field | Value |",
        "| --- | --- |",
        f"| Project ID | {cell(data['project']['id'])} |",
        f"| Framework | {cell(data['frameworkVersion'])} |",
        f"| Verified revision | {cell(data['verifiedRevision'])} |",
        "",
        "## Purpose",
        "",
        data["purpose"].strip(),
        "",
        "## Sources of truth",
        "",
        "| Topic | Source |",
        "| --- | --- |",
    ]
    lines.extend(
        f"| {cell(s['topic'])} | {cell(s['source'])} |"
        for s in sorted(data["sourcesOfTruth"], key=lambda s: sort_key(s["topic"]))
    )
    lines.extend(
        [
            "",
            "## Catalog",
            "",
            "| ID | Kind | Name | Owner | Visibility | Origin | Confidence | Verified | Source | Description |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for entity in entities:
        values = [
            entity["id"],
            entity["kind"],
            entity["name"],
            entity["owner"],
            entity["visibility"],
            entity.get("origin", "manual"),
            entity.get("confidence", "confirmed"),
            entity.get("lastVerifiedAt", "not-recorded"),
            entity["source"],
            entity["description"],
        ]
        lines.append("| " + " | ".join(map(cell, values)) + " |")
    lines.extend(["", "## Relationships", "", "| Source | Relation | Target |", "| --- | --- | --- |"])
    for entity in entities:
        for relation in sorted(
            entity["relations"], key=lambda r: (sort_key(r["type"]), sort_key(r["target"]))
        ):
            lines.append(f"| {cell(entity['id'])} | {relation['type']} | {cell(relation['target'])} |")
    body = "\n".join(lines + [""])
    checksum = sha256(body.encode()).hexdigest()
    return {
        "markdown": f"<!-- aifw:project-map digest={checksum} -->\n{body}",
        "digest": checksum,
        "entities": entities,
    }


def build_workspace_map(root, write=False):
    root = Path(root)
    manifest, catalog = load_manifest(root), load_catalog(root)
    generated = build_project_map(
        dict(
            project=manifest["metadata"],
            frameworkVersion=manifest["spec"]["frameworkVersion"],
            entities=catalog["entities"],
            sourcesOfTruth=catalog["sourcesOfTruth"],
            **catalog["project"],
        )
    )
    file = root / "PROJECT_MAP.md"
    current = file.is_file() and normalize(file.read_text(encoding="utf-8")) == normalize(
        generated["markdown"]
    )
    if write and not current:
        file.write_text(generated["markdown"], encoding="utf-8", newline="\n")
        current = True
    return dict(
        current=current, digest=generated["digest"], markdown=generated["markdown"], outputPath=str(file)
    )


def gate_recipe(root, profiles):
    """The gate set shipped by the first selected profile that has one, adapted to the project."""
    for profile in profiles:
        folder = assets() / "profiles" / profile
        if (folder / "gates.yaml").is_file():
            return folder / "gates.yaml"
    return None


LOCKFILES = (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lock", "bun"), ("bun.lockb", "bun"))


def adapt_gates(root, gates):
    """Fit a profile recipe to the project: its package manager, `uv run` and the tools it declares.

    A gate whose script or tool the project does not declare loses its command, so validation says
    "set one" instead of failing on a missing program. Without package.json or pyproject.toml yet
    (a new project), the recipe stays as shipped.
    """
    root = Path(root)
    package = read_json(root / "package.json") if (root / "package.json").is_file() else None
    manager = next((m for lock, m in LOCKFILES if (root / lock).is_file()), "npm")
    manifests = [root / "pyproject.toml", *sorted(root.glob("requirements*.txt"))]
    declared = " ".join(f.read_text(encoding="utf-8", errors="replace") for f in manifests if f.is_file())
    for gate in gates["gates"]:
        command = gate.get("command", [])
        if command[:1] == ["npm"]:
            script = command[2] if command[1:2] == ["run"] else command[1]
            if package is not None and script not in package.get("scripts", {}):
                del gate["command"]
            else:
                gate["command"] = [manager, "run", script]
        elif command[:2] == ["python", "-m"] and command[2] != "aifw":
            if declared and not re.search(rf"\b{command[2]}\b", declared):
                del gate["command"]
            elif (root / "uv.lock").is_file():
                gate["command"] = ["uv", "run", *command]
    return gates


def read_toml(file):
    return tomllib.loads(file.read_text(encoding="utf-8-sig"))


def read_text(file):
    """Empty when the file cannot be read: it then declares nothing."""
    try:
        return file.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def tests_command(root):
    """The test command of the single stack at the root, or None when there is no safe guess."""
    requirements = sorted(f for f in root.glob("requirements*.txt") if f.is_file())

    def has(*names):
        return any((root / name).is_file() for name in names)

    python = requirements or has("pyproject.toml", "setup.py", "setup.cfg", "Pipfile")
    stacks = [
        stack
        for stack, found in [
            ("node", has("package.json")),
            ("dart", has("pubspec.yaml")),
            ("python", python),
            ("go", has("go.mod")),
            ("rust", has("Cargo.toml")),
            ("other", has("pom.xml", "build.gradle", "build.gradle.kts", "composer.json", "Gemfile")),
        ]
        if found
    ]
    if len(stacks) != 1:
        return None
    if stacks[0] == "node":
        scripts = read_manifest(root, "package.json", read_json, []).get("scripts")
        script = scripts.get("test") if isinstance(scripts, dict) else None
        # `npm init` writes a placeholder script that only fails.
        ok = isinstance(script, str) and script.strip() and "no test specified" not in script
        return ["npm", "run", "test"] if ok else None
    if stacks[0] == "dart":
        pubspec = read_manifest(root, "pubspec.yaml", read_yaml, [])
        if not pubspec or not (root / "test").is_dir():
            return None
        return ["flutter" if uses_flutter(pubspec, []) else "dart", "test"]
    if stacks[0] == "python":
        # adapt_gates keeps a command when the manifests are empty, so look for pytest here.
        try:
            project = read_toml(root / "pyproject.toml") if has("pyproject.toml") else {}
        except (OSError, ValueError):  # broken: what it declares is unknown
            return None
        lines = [line.split("#")[0] for f in requirements for line in read_text(f).splitlines()]
        declared = " ".join([str(project), *lines])
        return ["python", "-m", "pytest", "-q"] if re.search(r"\bpytest\b", declared) else None
    if stacks[0] == "go":
        return (
            ["go", "test", "./..."]
            if re.search(r"(?m)^module[ \t]+(?!//)\S", read_text(root / "go.mod"))
            else None
        )
    if stacks[0] == "rust":
        cargo = read_manifest(root, "Cargo.toml", read_toml, [])
        return ["cargo", "test"] if cargo and ("package" in cargo or "workspace" in cargo) else None
    return None


FOLDER_READMES = {"contracts/README.md", "docs/adr/README.md", "docs/runbooks/README.md"}


def initialize_project(root, options):
    root = Path(root)
    template = json.dumps(read_json(assets() / "templates/project-scaffold.json"), ensure_ascii=False)

    # Replace values recursively, never interpolate user text into serialized JSON.
    def substitute(value):
        if isinstance(value, str):
            return value.replace("aifw-template", options["id"]).replace("AIFW Template", options["name"])
        if isinstance(value, dict):
            return {k: substitute(v) for k, v in value.items()}
        if isinstance(value, list):
            return [substitute(v) for v in value]
        return value

    files = substitute(json.loads(template))
    manifest = files["aifw.yaml"]
    manifest["spec"].update(
        frameworkVersion=__version__,
        projectType=options.get("projectType", "new"),
        locale=options.get("locale", "pt-BR"),
        primaryEnvironment=options.get("primaryEnvironment", "windows"),
        validationTargets=list(
            dict.fromkeys(options.get("validationTargets", ["windows", "wsl", "linux-ci"]))
        ),
        profiles=list(dict.fromkeys(options.get("profiles", []))),
    )
    files[".aifw/charter.yaml"]["projectType"] = manifest["spec"]["projectType"]
    recipe = gate_recipe(root, manifest["spec"]["profiles"])
    if recipe:
        files[".aifw/gates.yaml"] = adapt_gates(
            root, validate(read_yaml(recipe), "quality-gates.schema.json")
        )
    elif command := tests_command(root):
        gates = files[".aifw/gates.yaml"]
        tests = next(g for g in gates["gates"] if g["id"] == "tests")
        tests["command"] = command
        adapt_gates(root, {"gates": [tests]})
    validate(manifest, "project-manifest.schema.json")
    # Folder READMEs only decorate the scaffold: an existing project keeps its own.
    files = {n: v for n, v in files.items() if not (n in FOLDER_READMES and (root / n).exists())}
    conflicts = [name for name in [*files, "PROJECT_MAP.md"] if (root / name).exists()]
    require(
        not conflicts,
        "Initialization would overwrite existing framework files.",
        "POLICY_CONFLICT",
        sorted(conflicts),
    )
    ignored = ignore_local_logs(root)  # fails on an unreadable .gitignore before anything is written
    for name, value in files.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(value, str):
            with target.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(value)
        else:
            write_yaml(target, value, exclusive=True)
    build_workspace_map(root, write=True)
    return {"createdFiles": sorted([*files, "PROJECT_MAP.md"]), "gitignored": ignored, "manifest": manifest}
