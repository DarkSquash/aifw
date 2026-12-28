"""TEST-VERIFY: only a test run that finished well counts as a verification (ADR-0089)."""

import os
import shutil
import threading

import pytest

from aifw import cli, gates, specs
from aifw.common import append_jsonl, read_jsonl, read_yaml, write_yaml
from test_hardening import commit, event
from test_workflows import init

LOG = ".aifw/runs/s.jsonl"


@pytest.fixture(scope="module")
def committed(tmp_path_factory):
    """Built once: init and the git commit cost more than the tests; each test gets its own copy."""
    root = tmp_path_factory.mktemp("committed")
    init(root)
    (root / "app.py").write_text("x = 1\n")
    commit(root)
    return root


@pytest.fixture
def edited(tmp_path, committed):
    """A session with a code file edited and not yet verified."""
    shutil.copytree(committed, tmp_path, dirs_exist_ok=True)
    event(tmp_path, "SessionStart")
    (tmp_path / "app.py").write_text("x = 2\n")
    return tmp_path


def run(root, command, tool="Bash", name="PostToolUse", response=None, **tool_input):
    event(
        root,
        name,
        tool_name=tool,
        tool_input=dict(tool_input, command=command),
        **(dict(tool_response=response) if response is not None else {}),
    )


# SCN-HOOK-BACKGROUND-LAUNCH


@pytest.mark.parametrize("tool", ["Bash", "PowerShell"])
@pytest.mark.parametrize(
    "launch", [dict(run_in_background=True), dict(response=dict(stdout="", backgroundTaskId="b1"))]
)
def test_a_background_test_does_not_verify(edited, tool, launch):
    run(edited, "python -m pytest -q", tool, **launch)
    reason = event(edited, "Stop")["reason"]
    assert "app.py" in reason and "background" in reason
    assert "Run the tests or `aifw validate` before" in reason
    assert "use `aifw validate`, which records its own result." in reason
    entry = read_jsonl(edited / LOG)[-1]
    assert entry["ok"] is None and entry["background"] and "tree" not in entry


def test_a_background_launch_that_fails_stays_a_failure(edited):
    run(edited, "pytest", name="PostToolUseFailure", run_in_background=True)
    assert read_jsonl(edited / LOG)[-1]["ok"] is False


def test_the_stop_reason_mentions_background_only_after_one(edited):
    assert "background" not in event(edited, "Stop")["reason"]


# SCN-HOOK-TEST-NOT-RUN


@pytest.mark.parametrize(
    "command",
    [
        "pytest --version",
        "pytest --help",
        "pytest -h",
        "pytest -V",
        "pytest --collect-only",
        "pytest --co -q",
        "pytest --fixtures",
        "pytest --markers",
        "python -m unittest --help",
        "npx jest --version",
        "npx --help vitest",
        "aifw validate --level L0",
        "aifw validate --level=L0",
        "aifw validate --help",
        "npm run lint",
        "npm test:unit",
        "make build",
        "playwright install",
        "npx create-vite",
        "bun run build",
        "jest --listTests",
        "dotnet test --list-tests",
        "playwright test --list",
        "nox --list",
        "nox -l",
        "vitest list",
        "npx vitest list",
        "tox -l",
        "tox list",
        "cargo test -- --list",
        "vitest -v",
        "npx vitest -v",
        "jest -v",
        "npx jest -v",
        "make test -v",
        "gmake test -v",
        "mingw32-make test -v",
        "mvn test -v",
        "gradle test -v",
        "gradlew test -v",
        "tox l",
        "tox --showconfig",
        "jest --showConfig",
        "nox --list-sessions",
        "make test -n",
        "make test --dry-run",
        "make test --just-print",
        "gradle test --dry-run",
        "gradlew test -m",
    ],
)
def test_a_command_that_runs_no_test_does_not_verify(edited, command):
    run(edited, command)
    assert "app.py" in event(edited, "Stop")["reason"]


# SCN-HOOK-TEST-RUNNERS


@pytest.mark.parametrize(
    "command",
    [
        "pytest -v",
        "python -m unittest",
        "uv run python -m unittest discover -s tests",
        "vitest run",
        "jest",
        "mocha",
        "playwright test",
        "tox",
        "nox -s unit",
        "bun test",
        "deno test",
        "make test",
        "gmake test",
        "mingw32-make test",
        "npm run test:unit",
        "pnpm test:unit",
        "pnpm run test:unit",
        "yarn test:unit",
        "yarn run test:unit",
        "bun test:unit",
        "bun run test:unit",
        "bun run test",
        "npx vitest run",
        "npx --yes jest@29",
        "pnpx mocha",
        "bunx playwright test",
        "aifw validate --level L1",
        "aifw validate --change x",
        "mvn test -V",
        "pytest -l",
        "python -m unittest -v",
        "tox -v",
        "nox -v",
        "go test -v ./...",
        "pytest -m unit",
    ],
)
def test_a_test_runner_that_passes_verifies(edited, command):
    run(edited, command)
    assert event(edited, "Stop") is None


def test_a_hidden_exit_status_of_a_new_runner_does_not_verify(edited):
    run(edited, "tox | tail -5")
    assert "hides its exit status" in event(edited, "Stop")["reason"]


# SCN-HOOK-VALIDATE-RECORDS


def validate(root, monkeypatch, status="pass", args=("--level", "L1"), during=None, session="s"):
    def gates_run(*_, **__):
        if during:
            during()
        return dict(status=status, blockers=[], warnings=[], passed=[])

    monkeypatch.setattr(gates, "validate_workspace", gates_run)
    monkeypatch.setattr(gates, "validate_change_workspace", gates_run)
    monkeypatch.chdir(root)
    if session:
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", session)
    return cli.main(["validate", *args])


@pytest.mark.parametrize("status", ["pass", "warning"])
def test_validate_records_its_own_verification(edited, monkeypatch, status):
    # as when the hook saw only the background launch
    run(edited, "aifw validate --level L1", run_in_background=True)
    assert validate(edited, monkeypatch, status) == 0
    assert event(edited, "Stop") is None
    entry = read_jsonl(edited / LOG)[-1]
    assert entry["tool"] == "Validate" and entry["command"] == "aifw validate --level L1"


def test_validate_of_a_change_records_too(edited, monkeypatch):
    specs.create_change(
        edited, dict(id="x", title="X", summary="S", level="L1", createdAt="2026-12-24T00:00:00.000Z")
    )
    assert validate(edited, monkeypatch, args=("--change", "x")) == 0
    assert read_jsonl(edited / LOG)[-1]["command"] == "aifw validate --change x"
    assert event(edited, "Stop") is None


def test_code_edited_while_validate_runs_stays_pending(edited, monkeypatch):
    validate(edited, monkeypatch, during=lambda: (edited / "app.py").write_text("x = 3\n"))
    assert "app.py" in event(edited, "Stop")["reason"]


# the PostToolUse of a foreground validate follows the entry that validate wrote itself


def foreground(root, monkeypatch, command):
    validate(root, monkeypatch, during=lambda: (root / "app.py").write_text("x = 3\n"))
    run(root, command)
    return event(root, "Stop")


def test_code_edited_during_a_foreground_validate_stays_pending(edited, monkeypatch):
    assert "app.py" in foreground(edited, monkeypatch, "aifw validate --level L1")["reason"]


def test_another_test_beside_validate_takes_its_own_baseline(edited, monkeypatch):
    assert foreground(edited, monkeypatch, "aifw validate --level L1 && pytest") is None


@pytest.mark.parametrize(("status", "args"), [("blocked", ("--level", "L1")), ("pass", ("--level", "L0"))])
def test_validate_that_verifies_nothing_records_nothing(edited, monkeypatch, status, args):
    before = (edited / LOG).read_bytes()
    validate(edited, monkeypatch, status, args)
    assert (edited / LOG).read_bytes() == before


@pytest.mark.parametrize("session", [None, "other"])
def test_validate_outside_a_logged_session_creates_no_log(edited, monkeypatch, session):
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    before = (edited / LOG).read_bytes()
    assert validate(edited, monkeypatch, session=session) == 0
    assert (edited / LOG).read_bytes() == before
    assert [f.name for f in (edited / ".aifw/runs").glob("*.jsonl")] == ["s.jsonl"]


def test_the_session_id_cannot_leave_the_runs_folder(edited, monkeypatch):
    assert validate(edited, monkeypatch, session="../s") == 0
    assert read_jsonl(edited / LOG)[-1]["tool"] == "Validate"


@pytest.mark.parametrize("status,code", [("pass", 0), ("blocked", 2)])
def test_a_log_that_cannot_be_written_changes_nothing(edited, monkeypatch, capsys, status, code):
    def broken(*_):
        raise OSError("no space")

    monkeypatch.setattr("aifw.hook_session.append_jsonl", broken)
    assert validate(edited, monkeypatch, status) == code
    out = capsys.readouterr()
    assert status in out.out and "no space" not in out.out + out.err


@pytest.mark.parametrize("form", ["--change x", "--change=x"])
def test_validate_of_an_l0_change_does_not_verify(edited, monkeypatch, form):
    specs.create_change(
        edited, dict(id="x", title="X", summary="S", level="L0", createdAt="2026-12-24T00:00:00.000Z")
    )
    monkeypatch.chdir(edited)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s")
    assert cli.main(["validate", *form.split()]) == 0
    run(edited, f"aifw validate {form}")
    assert "app.py" in event(edited, "Stop")["reason"]


@pytest.mark.parametrize(
    "line",
    [
        "pytest; aifw validate --change x",
        "pytest || aifw validate --change x",
        "pytest && aifw validate --change=x",
    ],
)
def test_a_line_with_an_l0_validate_does_not_verify(edited, line):
    specs.create_change(
        edited, dict(id="x", title="X", summary="S", level="L0", createdAt="2026-12-24T00:00:00.000Z")
    )
    run(edited, line)
    assert "app.py" in event(edited, "Stop")["reason"]


# SCN-HOOK-TEST-NO-GATE: without the `tests` gate the suite is CI's, so validate runs no test


@pytest.fixture
def no_gate(edited):
    file = edited / ".aifw/gates.yaml"
    value = read_yaml(file)
    value["gates"] = [g for g in value["gates"] if g["id"] != "tests"]
    write_yaml(file, value)
    specs.create_change(
        edited, dict(id="x", title="X", summary="S", level="L1", createdAt="2026-12-24T00:00:00.000Z")
    )
    return edited


@pytest.mark.parametrize("args", [("--level", "L1"), ("--level=L1",), ("--change", "x")])
def test_validate_without_a_test_gate_does_not_verify(no_gate, monkeypatch, args):
    command = " ".join(("aifw validate", *args))
    run(no_gate, command)  # foreground
    assert "app.py" in event(no_gate, "Stop")["reason"]
    run(no_gate, command, run_in_background=True)
    before = (no_gate / LOG).read_bytes()
    assert validate(no_gate, monkeypatch, args=args) == 0  # no entry of its own
    assert (no_gate / LOG).read_bytes() == before
    run(no_gate, "pytest -q", run_in_background=True)
    reason = event(no_gate, "Stop")["reason"]
    assert "app.py" in reason and "Run the tests before" in reason
    assert reason.endswith("run it in the foreground.") and "aifw validate" not in reason
    run(no_gate, "pytest -q")
    assert event(no_gate, "Stop") is None


@pytest.mark.parametrize(
    "line",
    ["pytest && aifw validate --level L1", "aifw validate --change x; pytest -q"],
)
def test_a_test_beside_validate_counts_without_a_test_gate(no_gate, line):
    run(no_gate, line)
    assert event(no_gate, "Stop") is None


@pytest.mark.parametrize("line", ["pytest; aifw validate --level L1", "pytest || aifw validate --change x"])
def test_validate_without_a_test_gate_hides_no_exit_status(no_gate, line):
    run(no_gate, line)
    assert "hides its exit status" in event(no_gate, "Stop")["reason"]


UNKNOWN_LEVEL = [
    '--change "$ID"',
    "--change $ID",
    "--lev L1",
    "--ch x",
    "--change inexistente",
    '--level "$L"',
]


@pytest.mark.parametrize("args", UNKNOWN_LEVEL)
def test_validate_of_an_unknown_level_does_not_verify_without_a_test_gate(no_gate, args):
    run(no_gate, f"aifw validate {args}")
    assert "app.py" in event(no_gate, "Stop")["reason"]


def test_validate_of_an_unknown_level_verifies_with_a_test_gate(edited):
    run(edited, 'aifw validate --change "$ID"')
    assert event(edited, "Stop") is None
    (edited / "app.py").write_text("x = 3\n")
    run(edited, 'aifw validate --level "$L"')
    assert event(edited, "Stop") is None


def test_an_unreadable_gates_file_keeps_validate_counting(no_gate, monkeypatch):
    (no_gate / ".aifw/gates.yaml").write_text("gates: [", encoding="utf-8")
    run(no_gate, "aifw validate --level L1")
    assert event(no_gate, "Stop") is None
    assert validate(no_gate, monkeypatch) == 0
    assert read_jsonl(no_gate / LOG)[-1]["tool"] == "Validate"


# SCN-HOOK-LOG-LOCKED


@pytest.fixture
def lock():
    """Hold the writers' lock on a log; only Windows makes a locked byte unreadable."""
    if os.name != "nt":
        pytest.skip("flock is advisory: it never blocks a read")
    import msvcrt

    held = []

    def release():
        while held:
            stream = held.pop()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            stream.close()

    def take(file, seconds=None):
        stream = file.open("rb+")
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        held.append(stream)
        if seconds:
            threading.Timer(seconds, release).start()

    yield take
    release()


def test_stop_waits_for_a_locked_log(edited, lock):
    lock(edited / LOG, 0.3)
    assert "app.py" in event(edited, "Stop")["reason"]


def test_a_lock_past_the_limit_still_raises(tmp_path, lock):
    log = tmp_path / "s.jsonl"
    append_jsonl(log, dict(n=1))
    lock(log)
    with pytest.raises(PermissionError):
        read_jsonl(log, wait=0.05)


# Two rules that had no test


def test_change_validation_blocks_on_a_missing_artifact(tmp_path):
    init(tmp_path)
    from test_cuts_decisions import ID, l2_change, passing

    l2_change(tmp_path, "aprovado")
    assert gates.validate_change_workspace(tmp_path, ID, run=passing)["blockers"] == []
    (specs.change_dir(tmp_path, ID) / "design.md").write_text("# Risky\n\n## Approach\n\nDo it.\n")
    report = gates.validate_change_workspace(tmp_path, ID, run=passing)
    assert [b["gateId"] for b in report["blockers"]] == ["artifact:rollback"]
    assert report["status"] == "blocked"
