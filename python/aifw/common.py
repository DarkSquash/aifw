"""Strict document boundaries, deterministic encoding and project paths."""

from copy import deepcopy
from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import unicodedata

import yaml

if os.name == "nt":
    import msvcrt
else:
    import fcntl

API = "aifw.dev/v1alpha1"
SLUG = re.compile(r"^[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?$")
CLASSIFICATIONS = ("public", "internal", "confidential", "restricted")
GITBASH_DRIVE = re.compile(r"/([A-Za-z])(/.*)?")


def data_classification(spec):
    """(the level the rules apply, how messages name it); a value outside the list counts as restricted."""
    value = spec.get("dataClassification", "internal")
    if value in CLASSIFICATIONS:
        return value, value
    return "restricted", f"restricted, for the unknown dataClassification {value!r}"


def gitbash_path(word, windows=os.name == "nt"):
    """A Git Bash path as Windows reads it (/c/x is C:/x, /tmp the temporary folder); the text as is elsewhere."""
    if not windows:
        return word
    if word == "/tmp" or word.startswith("/tmp/"):
        return tempfile.gettempdir().replace("\\", "/") + word[4:]
    drive = GITBASH_DRIVE.fullmatch(word)
    return f"{drive[1].upper()}:{drive[2] or '/'}" if drive else word


class AifwError(Exception):
    def __init__(self, code, message, details=()):
        super().__init__(message)
        self.code, self.details = code, list(details)


def require(condition, message, code="MANIFEST_INVALID", details=()):
    if not condition:
        raise AifwError(code, message, details)


def find_root(cwd):
    for folder in [Path(cwd), *Path(cwd).parents]:
        if (folder / "aifw.yaml").is_file():
            return folder
    return None


def git(root, *args, timeout=None):
    """The package's one git call: UTF-8 text, paths unquoted; never raises.

    Returns the CompletedProcess; when git cannot run (missing, timeout) a CompletedProcess with
    returncode -1 and empty stdout.
    """
    command = ["git", "-c", "core.quotepath=off", *args]
    try:
        return subprocess.run(
            command, cwd=root, stdin=subprocess.DEVNULL, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        )  # fmt: skip
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(command, -1, "", str(error))


def git_lines(root, *args, timeout=None):
    """Path list from a git command run with -z; None when git fails."""
    done = git(root, *args, "-z", timeout=timeout)
    return [p for p in done.stdout.split("\0") if p] if done.returncode == 0 else None


def _lock(stream, wait=1.0):
    """Exclusive lock on the open log; False after `wait` seconds without it."""
    deadline = time.monotonic() + wait
    while True:
        try:
            if os.name == "nt":
                stream.seek(0)  # every writer locks the same byte
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            if time.monotonic() > deadline:
                return False
            time.sleep(0.005)


def append_jsonl(file, entry, number=False):
    """Append one JSON line under a file lock; without the lock in ~1 s it writes anyway.

    `number` sets entry["id"] to the highest id in the log plus one, read under the same lock; on Windows,
    without the lock that read raises PermissionError and nothing is written (so does any write to an
    empty log, whose first byte is the locked one).
    """
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("a+b" if number else "ab", buffering=0) as stream:
        locked = _lock(stream)
        try:
            if number:
                stream.seek(0)  # same handle: a Windows lock blocks every other one
                logged = _objects(stream.read().decode("utf-8", errors="replace"))
                # The highest id, not the line count: a skipped bad line must not repeat an id.
                entry["id"] = max((e.get("id", 0) for e in logged), default=0) + 1
            data = (json.dumps(entry, ensure_ascii=False) + "\n").encode("utf-8")
            stream.write(data)  # unbuffered: one write call per line
        finally:
            if locked and os.name == "nt":  # flock is released by close
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def read_jsonl(file, wait=1.0):
    """Objects of a JSON-lines file; splits on \\n only (U+2028 and U+0085 live inside values) and skips bad lines."""
    file = Path(file)
    if not file.is_file():
        return []
    deadline = time.monotonic() + wait
    while True:
        try:
            text = file.read_text(encoding="utf-8", errors="replace")
            break
        except PermissionError:  # Windows: a writer's lock also blocks readers, for as long as append waits
            if time.monotonic() > deadline:
                raise
            time.sleep(0.005)
    return _objects(text)


def _objects(text):
    entries = []
    for line in text.split("\n"):
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            entries.append(value)
    return entries


class CoreLoader(yaml.SafeLoader):
    """YAML core booleans; dates remain strings; duplicate keys are errors."""


CoreLoader.yaml_implicit_resolvers = deepcopy(yaml.SafeLoader.yaml_implicit_resolvers)
for key, resolvers in CoreLoader.yaml_implicit_resolvers.items():
    CoreLoader.yaml_implicit_resolvers[key] = [
        (tag, regex)
        for tag, regex in resolvers
        if tag
        not in {
            "tag:yaml.org,2002:bool",
            "tag:yaml.org,2002:timestamp",
            "tag:yaml.org,2002:int",
            "tag:yaml.org,2002:float",
        }
    ]
CoreLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool", re.compile(r"^(?:true|false|True|False|TRUE|FALSE)$"), list("tTfF")
)
CoreLoader.add_implicit_resolver(
    "tag:yaml.org,2002:int", re.compile(r"^(?:[-+]?[0-9]+|0o[0-7]+|0x[0-9a-fA-F]+)$"), list("-+0123456789")
)
CoreLoader.add_implicit_resolver(
    "tag:yaml.org,2002:float",
    re.compile(
        r"^(?:[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))$"
    ),
    list("-+0123456789."),
)
CoreLoader.add_constructor(
    "tag:yaml.org,2002:int",
    lambda loader, node: int(
        node.value, 8 if node.value.startswith("0o") else 16 if node.value.startswith("0x") else 10
    ),
)


def _mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, (str, int, float, bool, type(None))):
            raise yaml.YAMLError("Unsupported mapping key")
        if key in result:
            raise yaml.YAMLError(f"Duplicate YAML key: {key}")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


CoreLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


class CoreDumper(yaml.SafeDumper):
    """Quotes text that YAML 1.1 or CoreLoader would read as another type, so it reads back as text."""


# Union, not CoreLoader's alone: keeps today's quoting of dates, yes/no and the like (no churn in
# versioned files) and adds the forms only CoreLoader resolves, such as 1e5, 08 and 0o17.
CoreDumper.yaml_implicit_resolvers = {
    key: yaml.SafeDumper.yaml_implicit_resolvers.get(key, [])
    + CoreLoader.yaml_implicit_resolvers.get(key, [])
    for key in {*yaml.SafeDumper.yaml_implicit_resolvers, *CoreLoader.yaml_implicit_resolvers}
}


def parse_yaml(source, label="document"):
    try:
        return yaml.load(source, Loader=CoreLoader)
    except yaml.YAMLError as error:
        raise AifwError("YAML_INVALID", f"{label}: {error}") from error


def read_yaml(file):
    return parse_yaml(Path(file).read_text(encoding="utf-8-sig"), str(file))


def write_yaml(file, value, exclusive=False):
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("x" if exclusive else "w", encoding="utf-8", newline="\n") as stream:
        yaml.dump(value, stream, Dumper=CoreDumper, allow_unicode=True, sort_keys=False, width=100000)


def read_json(file):
    try:
        return json.loads(
            Path(file).read_text(encoding="utf-8-sig"),
            parse_constant=lambda value: require(False, f"Invalid JSON number: {value}"),
        )
    except (ValueError, TypeError) as error:
        raise AifwError("MANIFEST_INVALID", f"Invalid JSON in {file}: {error}") from error


def json_text(value, pretty=True):
    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        indent=2 if pretty else None,
        separators=None if pretty else (",", ":"),
    )


def write_json(file, value):
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json_text(value) + "\n", encoding="utf-8", newline="\n")


def sort_key(value):
    normalized = unicodedata.normalize("NFD", str(value))
    return ("".join(c for c in normalized if not unicodedata.combining(c)).casefold(), str(value))


def stable(value):
    if isinstance(value, dict):
        return {key: stable(value[key]) for key in sorted(value, key=sort_key)}
    if isinstance(value, list):
        return [stable(item) for item in value]
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def digest(value):
    return sha256(json_text(stable(value), False).encode()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def timestamp(value):
    require(isinstance(value, str), "A timestamp must be a string.")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise AifwError("MANIFEST_INVALID", f"Invalid timestamp: {value}") from error


def slug(value):
    require(isinstance(value, str) and SLUG.fullmatch(value), f"Invalid project-safe id: {value}")
    return value


def human(identity):
    require(
        isinstance(identity, str) and re.fullmatch(r"human:\S+", identity),
        "Approval requires an identified human.",
        "APPROVAL_REQUIRED",
    )


def assets():
    bundled = Path(__file__).parent / "data"
    return bundled if bundled.is_dir() else Path(__file__).resolve().parents[2]


@lru_cache(maxsize=None)
def schema_validator(schema_name):
    import jsonschema
    from referencing import Registry, Resource

    resources = []
    for file in (assets() / "schemas").glob("*.json"):
        content = read_json(file)
        if "$id" in content:
            resources.append((content["$id"], Resource.from_contents(content)))
    schema = read_json(assets() / "schemas" / schema_name)
    return jsonschema.Draft202012Validator(schema, registry=Registry().with_resources(resources))


def validate(value, schema_name):
    validator = schema_validator(schema_name)
    errors = sorted(validator.iter_errors(value), key=lambda error: str(list(error.path)))
    require(
        not errors,
        f"Document does not match {schema_name}.",
        details=[f"{list(e.path)}: {e.message}" for e in errors[:20]],
    )
    return deepcopy(value)


def read_valid_yaml(file, schema_name):
    """read_yaml + validate, remembering validated content so short-lived hooks skip loading jsonschema.

    The cache only records that some content passed a schema; values always come from the file itself.
    """
    data = Path(file).read_bytes()
    # The schema's own hash is in the key, so a schema change never reuses an old verdict.
    schema = sha256((assets() / "schemas" / schema_name).read_bytes()).hexdigest()[:16]
    key = f"{schema_name}:{schema}:{sha256(data).hexdigest()}"
    # Per user: in a shared temp folder another account could plant entries or a symlink.
    cache = Path.home() / ".cache/aifw/validated.txt"
    try:
        known = key in cache.read_text(encoding="utf-8").split()
    except OSError:
        known = False
    value = read_yaml(file)
    if not known:
        validate(value, schema_name)
        try:
            cache.parent.mkdir(parents=True, exist_ok=True)
            with cache.open("a", encoding="utf-8") as stream:
                stream.write(key + "\n")
        except OSError:
            pass
    return value


def project_path(root, relative, *, file=False):
    root = Path(root).resolve()
    candidate = (root / relative).resolve()
    require(
        candidate != root and candidate.is_relative_to(root),
        f"Path must remain inside project: {relative}",
        "PERMISSION_DENIED",
    )
    if file:
        require(candidate.is_file(), f"Project file does not exist: {relative}", "NOT_READY")
    return candidate


LOCAL_LOGS = (".aifw/runs/", ".aifw/assessments/")


def ignore_local_logs(root, entries=LOCAL_LOGS, name=".gitignore", header="AIFW local files (not versioned)"):
    """Add the missing lines to an ignore file (by default AIFW's local logs to .gitignore); returns them."""
    file = project_path(root, name)
    try:
        text = file.read_text(encoding="utf-8") if file.is_file() else ""
    except UnicodeDecodeError as error:
        raise AifwError(
            "POLICY_CONFLICT", f"{file} is not UTF-8: save {name} as UTF-8 and run the command again."
        ) from error
    present = {line.strip().lstrip("/").rstrip("/") for line in text.splitlines()}
    missing = []
    for entry in entries:
        # the last matching rule wins: a negation is written again after an exclusion appended now
        if entry.rstrip("/") not in present or (
            entry.startswith("!") and any(not line.startswith("!") for line in missing)
        ):
            missing.append(entry)
    if missing:
        lines = [f"# {header}", *missing]
        prefix = "\n" if text and not text.endswith("\n") else ""
        with file.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(prefix + "\n".join(lines) + "\n")
    return missing


def file_state(root, relative):
    if not isinstance(relative, str) or not relative.strip():
        return "missing"
    try:
        candidate = project_path(root, relative)
    except AifwError:
        return "outside"
    return "valid" if candidate.is_file() else "missing"


def normalize(source):
    return source.replace("\r\n", "\n").rstrip()
