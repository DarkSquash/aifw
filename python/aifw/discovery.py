"""Read-only inventory. Filenames establish facts, never semantic ownership."""

import os
from pathlib import Path, PurePosixPath
import re

from .common import AifwError, git_lines, read_json, read_yaml

BLUEPRINT = "docs/project-blueprint.md"
# Not facts about the code: the `adopt apply` output, and the intake document with what was decided.
GENERATED = {"docs/architecture/discovered.md", BLUEPRINT}


def inventory(root):
    root = Path(root)
    result = []
    for base, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [
            d
            for d in dirs
            if d
            not in {
                "node_modules",
                ".git",
                ".aifw",
                ".venv",
                "venv",
                "__pycache__",
                ".pytest_cache",
                "build",
                ".ruff_cache",
            }
            and not (Path(base) / d).is_symlink()
        ]
        result.extend(
            (Path(base) / name).relative_to(root).as_posix()
            for name in files
            if not (Path(base) / name).is_symlink()
        )
    return sorted(result)


def project_files(root):
    """Files that define the project state: git's view when available, else the inventory."""
    root = Path(root)
    listed = git_lines(root, "ls-files", "-co", "--exclude-standard")
    if listed is None:
        # shortcut: without git, ignored build output outside these folders still counts; use git.
        listed = [
            p for p in inventory(root) if not p.startswith(("dist/", "coverage/")) and ".egg-info/" not in p
        ]
    return sorted(p for p in listed if not p.startswith(".aifw/") and (root / p).is_file())


def read_manifest(root, name, reader, unknowns):
    """A manifest that cannot be read becomes a review item, never an aborted analysis."""
    file = Path(root) / name
    if not file.is_file():
        return {}
    try:
        value = reader(file)
    except (AifwError, OSError, ValueError):
        value = False  # the error text names a local absolute path, which must not reach the report
    if value is None:
        return {}
    if not isinstance(value, dict):
        unknowns.append(f"Manifest {name} could not be read as a mapping; review it by hand.")
        return {}
    return value


def section(manifest, key, name, unknowns):
    value = manifest.get(key, {})
    if isinstance(value, dict):
        return value
    unknowns.append(f"Manifest {name} has `{key}` that is not a mapping; review it by hand.")
    return {}


def uses_flutter(pubspec, unknowns):
    return any(
        [
            isinstance(sdk := section(pubspec, group, "pubspec.yaml", unknowns).get(key), dict)
            and sdk.get("sdk") == "flutter"
            for group, key in [("dependencies", "flutter"), ("dev_dependencies", "flutter_test")]
        ]
    )


def discover_project(root, unknowns=None):
    root = Path(root)
    unknowns = [] if unknowns is None else unknowns
    files = [f for f in project_files(root) if f not in GENERATED]
    package = read_manifest(root, "package.json", read_json, unknowns)
    pubspec = read_manifest(root, "pubspec.yaml", read_yaml, unknowns)
    flutter = uses_flutter(pubspec, unknowns)
    stacks = (
        (["node"] if (root / "package.json").exists() else [])
        + (["dart"] if (root / "pubspec.yaml").exists() else [])
        + (["flutter"] if flutter else [])
        + (["python"] if (root / "pyproject.toml").exists() else [])
    )
    package_manager = next(
        (
            manager
            for file, manager in [
                ("pnpm-lock.yaml", "pnpm"),
                ("yarn.lock", "yarn"),
                ("package-lock.json", "npm"),
                ("bun.lock", "bun"),
                ("bun.lockb", "bun"),
            ]
            if file in files
        ),
        "unknown",
    )
    contracts, ci, adrs, manifests, entrypoints, configs, docs = [], [], [], [], [], [], []
    for file in files:
        p = PurePosixPath(file)
        name = p.name
        if re.fullmatch(r"(?:openapi|asyncapi).*\.(?:yaml|yml|json)", name) or p.suffix in {
            ".graphql",
            ".proto",
        }:
            contracts.append(file)
        if (
            file.startswith(".github/workflows/") and len(p.parts) == 3 and p.suffix in {".yml", ".yaml"}
        ) or file in {".gitlab-ci.yml", "azure-pipelines.yml"}:
            ci.append(file)
        if (
            p.suffix == ".md"
            and name.lower() not in {"readme.md", "template.md", "_template.md", "index.md"}
            and (
                name.lower().startswith("adr-")
                or any(part.lower() in {"adr", "adrs", "decisions"} for part in p.parts[:-1])
            )
        ):
            adrs.append(file)
        if name in {"package.json", "pubspec.yaml", "pyproject.toml", "go.mod", "Cargo.toml"}:
            manifests.append(file)
        script_entry = (
            p.stem in {"index", "main", "app"}
            and p.suffix in {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".py"}
            and (p.parent.name == "src" or len(p.parts) == 1)
        )
        if (
            script_entry
            or file == "manage.py"
            or file.endswith("lib/main.dart")
            or file.endswith("src/main.rs")
            or re.search(r"(?:^|/)cmd/[^/]+/main.go$", file)
            or name == "__main__.py"
        ):
            entrypoints.append(file)
        if name in {
            "package.json",
            "pubspec.yaml",
            "pyproject.toml",
            "analysis_options.yaml",
        } or re.fullmatch(
            r"(?:tsconfig.*\.json|requirements.*\.txt|Dockerfile.*|docker-compose.*\.(?:yaml|yml)|next\.config\..*|vite\.config\..*)",
            name,
        ):
            configs.append(file)
        if re.fullmatch(r"README.*\.md", name) or (file.startswith("docs/") and p.suffix == ".md"):
            docs.append(file)
    roots = set()
    for entry in entrypoints:
        parts = entry.split("/")
        positions = [i for i, part in enumerate(parts[:-1]) if part in {"src", "lib", "app"}]
        if positions:
            roots.add("/".join(parts[: positions[-1] + 1]))
    dependencies = sorted(
        {
            key
            for group in ("dependencies", "devDependencies", "peerDependencies")
            for key in section(package, group, "package.json", unknowns)
        }
    )
    return dict(
        packageManager=package_manager,
        stacks=stacks,
        platformTargets=[
            target
            for target in ("android", "ios", "web", "windows", "macos", "linux")
            if flutter and (root / target).is_dir()
        ],
        scripts=dict(
            sorted(
                (k, v)
                for k, v in section(package, "scripts", "package.json", unknowns).items()
                if isinstance(v, str)
            )
        ),
        dependencies=dependencies,
        contracts=contracts,
        ciFiles=ci,
        adrFiles=adrs,
        moduleManifests=manifests,
        entrypoints=entrypoints,
        configurationFiles=configs,
        documentationFiles=docs,
        sourceRoots=sorted(roots),
    )
