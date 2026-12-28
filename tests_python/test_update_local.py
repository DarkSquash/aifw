"""scripts/update-local.ps1 run for real in Windows PowerShell with git repositories and uv/aifw/msg/powershell doubles
(REQ-LOCAL-UPDATE, REQ-LOCAL-UPDATE-PRESERVE)."""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from test_hardening import GIT

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" or not shutil.which("powershell"), reason="Windows PowerShell script"
)

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "update-local.ps1"
POWERSHELL = shutil.which("powershell")


def git(cwd, *args):
    return subprocess.run(
        [*GIT, *args], cwd=cwd, check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL
    ).stdout.strip()


def commit(repo, name, text):
    (repo / name).write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", f"edit {name}")
    return git(repo, "rev-parse", "HEAD")


class Box:
    """origin (non-bare, main), root (clone), doubles that log every call, and a temporary LOCALAPPDATA."""

    def __init__(self, tmp, root_name="root"):
        self.tmp = tmp
        self.origin = tmp / "origin"
        self.root = tmp / root_name
        self.local = tmp / "local"
        self.state = self.local / "aifw"
        self.bin = tmp / "bin"
        self.calls = tmp / "calls.log"
        self.bin.mkdir()
        self.local.mkdir()
        self.calls.write_text("", encoding="utf-8")
        self.origin.mkdir()
        git(self.origin, "init", "-q", "-b", "main")
        commit(self.origin, "f.txt", "um\n")
        git(tmp, "clone", "-q", str(self.origin), str(self.root))
        for tool in ("uv", "aifw", "msg", "powershell"):
            # %CD% shows where aifw ran; uv exits with FAKE_UV_EXIT.
            (self.bin / f"{tool}.cmd").write_text(
                f'@echo off\r\necho {tool} %CD% %*>>"%FAKE_CALLS%"\r\n'
                + ("exit /b %FAKE_UV_EXIT%\r\n" if tool == "uv" else ""),
                encoding="ascii",
            )
        self.uv_exit = "0"

    def env(self):
        # The doubles come first; System32 stays (git needs it) but holds the real msg.exe, so box() checks the order.
        system32 = str(Path(os.environ["SystemRoot"]) / "System32")
        exec_path = Path(
            git(self.tmp, "--exec-path")
        )  # <git>/mingw64/libexec/git-core; git needs mingw64/bin and usr/bin
        git_root = exec_path.parents[2]
        dirs = [self.bin, git_root / "cmd", git_root / "mingw64" / "bin", git_root / "usr" / "bin", system32]
        path = os.pathsep.join(str(d) for d in dirs)
        return {
            **os.environ,
            "PATH": path,
            "LOCALAPPDATA": str(self.local),
            "FAKE_CALLS": str(self.calls),
            "FAKE_UV_EXIT": self.uv_exit,
        }

    def run(self, *args, script=SCRIPT, root=True):
        env = self.env()
        cmd = [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]
        if root:
            cmd += ["-Root", str(self.root)]
        done = subprocess.run(
            [*cmd, *args], env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120
        )
        return done

    def lines(self, tool):
        return [x for x in self.calls.read_text(encoding="utf-8").splitlines() if x.startswith(tool + " ")]

    def applied(self):
        f = self.state / "applied"
        return f.read_text(encoding="ascii").strip() if f.exists() else None

    def log(self):
        f = self.state / "update.log"
        return f.read_text(encoding="utf-8") if f.exists() else ""

    def session(self, where, age_minutes):
        runs = where / ".aifw" / "runs"
        runs.mkdir(parents=True)
        f = runs / "s.jsonl"
        f.write_text("{}\n", encoding="utf-8")
        old = time.time() - age_minutes * 60
        os.utime(f, (old, old))


def make_box(tmp, root_name="root"):
    box = Box(tmp, root_name)
    found = subprocess.run(
        [
            POWERSHELL,
            "-NoProfile",
            "-Command",
            "'uv','aifw','msg','powershell' | ForEach-Object { (Get-Command $_).Source }",
        ],
        env=box.env(),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
    ).stdout.split()
    assert found == [str(box.bin / f"{tool}.cmd") for tool in ("uv", "aifw", "msg", "powershell")]
    return box


@pytest.fixture
def box(tmp_path):
    return make_box(tmp_path)


def test_applies_the_new_commit_once(box):
    new = commit(box.origin, "f.txt", "dois\n")
    done = box.run()
    assert done.returncode == 0, done.stdout + done.stderr
    assert [x.split(" ", 2)[2] for x in box.lines("uv")] == [
        "tool install --upgrade git+https://github.com/DarkSquash/aifw@main"
    ]
    assert [x.split(" ", 2)[2] for x in box.lines("aifw")] == ["claude enable", "claude install"]
    assert box.lines("aifw")[0].split(" ")[1] == str(box.root)
    assert (box.root / "f.txt").read_text() == "dois\n"
    assert box.applied() == new
    assert box.run().returncode == 0
    assert len(box.lines("uv")) == 1 and len(box.lines("aifw")) == 2
    (toast,) = box.lines("powershell")
    assert "aifw atualizado" in toast and f"Commit {new[:7]} instalado." in toast


def test_waits_while_a_worktree_session_is_recent(box):
    commit(box.origin, "f.txt", "dois\n")
    box.session(box.root / ".claude" / "worktrees" / "w1", age_minutes=3)
    assert box.run().returncode == 0
    assert box.lines("uv") == [] and box.lines("aifw") == [] and box.lines("powershell") == []
    assert (box.root / "f.txt").read_text() == "um\n"
    assert box.applied() is None
    # Once the record is older than 5 minutes the next run goes ahead.
    box.session(box.root, age_minutes=60)
    for f in (box.root / ".claude").rglob("s.jsonl"):
        os.utime(f, (time.time() - 3600,) * 2)
    assert box.run().returncode == 0
    assert len(box.lines("uv")) == 1 and box.applied() is not None


@pytest.mark.parametrize("age_minutes, updates", [(3, False), (7, True)])
def test_session_is_active_for_five_minutes(box, age_minutes, updates):
    commit(box.origin, "f.txt", "dois\n")
    box.session(box.root, age_minutes)
    assert box.run().returncode == 0
    assert len(box.lines("uv")) == int(updates)


def test_waits_while_the_installed_aifw_is_running(box):
    commit(box.origin, "f.txt", "dois\n")
    # An .exe wins over the .cmd double on PATH; ping stands in for a long aifw validate.
    exe = box.bin / "aifw.exe"
    shutil.copy(Path(os.environ["SystemRoot"]) / "System32" / "PING.EXE", exe)
    running = subprocess.Popen([str(exe), "-n", "120", "127.0.0.1"], stdout=subprocess.DEVNULL)
    try:
        done = box.run()
        assert running.poll() is None
    finally:
        running.kill()
        running.wait()
    assert done.returncode == 0, done.stdout + done.stderr
    assert box.lines("uv") == [] and box.lines("msg") == [] and box.lines("powershell") == []
    assert box.applied() is None and "postponed" in box.log()


def test_other_branch_keeps_the_folder_and_completes_when_back_on_main(box):
    new = commit(box.origin, "f.txt", "dois\n")
    git(box.root, "switch", "-q", "-c", "feature")
    before = git(box.root, "rev-parse", "HEAD")
    assert box.run().returncode == 0
    assert len(box.lines("uv")) == 1 and box.lines("aifw") == [] and box.lines("powershell") == []
    assert git(box.root, "branch", "--show-current") == "feature"
    assert git(box.root, "rev-parse", "HEAD") == before
    assert box.applied() is None
    git(box.root, "switch", "-q", "main")
    assert box.run().returncode == 0
    assert len(box.lines("aifw")) == 2 and box.applied() == new
    assert (box.root / "f.txt").read_text() == "dois\n"


def test_global_install_failure_is_a_failed_update(box):
    commit(box.origin, "f.txt", "dois\n")
    (box.bin / "aifw.cmd").write_text(
        '@echo off\r\necho aifw %CD% %*>>"%FAKE_CALLS%"\r\nif "%2"=="install" exit /b 1\r\n', encoding="ascii"
    )
    assert box.run().returncode != 0
    assert box.applied() is None
    assert len(box.lines("msg")) == 1
    assert "FAILED at aifw claude install" in box.log()
    assert box.lines("powershell") == []


def test_toast_failure_does_not_fail_the_update(box):
    new = commit(box.origin, "f.txt", "dois\n")
    (box.bin / "powershell.cmd").write_text("@exit /b 1\r\n", encoding="ascii")
    done = box.run()
    assert done.returncode == 0, done.stdout + done.stderr
    assert box.applied() == new


def test_local_change_that_conflicts_stays_intact(box):
    commit(box.origin, "f.txt", "dois\n")
    (box.root / "f.txt").write_text("minha\n", encoding="utf-8")
    assert box.run().returncode != 0
    assert (box.root / "f.txt").read_text() == "minha\n"
    assert box.lines("aifw") == [] and box.applied() is None
    assert "merge" in box.log()
    assert box.lines("powershell") == []
    assert len(box.lines("msg")) == 1


def test_uv_failure_is_retried_and_warned_once_per_commit(box):
    new = commit(box.origin, "f.txt", "dois\n")
    box.uv_exit = "1"
    assert box.run().returncode != 0
    assert box.run().returncode != 0
    assert len(box.lines("uv")) == 2
    assert box.lines("aifw") == [] and box.applied() is None
    assert len(box.lines("msg")) == 1 and box.lines("powershell") == []
    box.uv_exit = "0"
    assert box.run().returncode == 0
    assert box.applied() == new


def test_fetch_failure_only_goes_to_the_log(box):
    box.origin.rename(box.tmp / "gone")
    assert box.run().returncode == 0
    assert box.lines("uv") == [] and box.lines("msg") == []
    assert "fetch" in box.log()


def test_copy_of_the_script_is_renewed_after_a_merge(box):
    (box.origin / "scripts").mkdir()
    (box.origin / "scripts" / "update-local.ps1").write_bytes(SCRIPT.read_bytes() + b"# new\n")
    commit(box.origin, "x.txt", "x\n")
    box.state.mkdir(parents=True)
    stale = box.state / "update-local.ps1"
    shutil.copy(SCRIPT, stale)
    assert box.run(script=stale).returncode == 0
    assert stale.read_text().splitlines()[-1] == "# new"  # git may have changed the line endings
    assert box.applied() is not None


def install_wrapper(box, root=None, register='Add-Content $env:FAKE_CALLS "register $TaskName $Force"'):
    """A script that fakes the ScheduledTasks cmdlets (the real ones would register a task) and runs -Install."""
    fakes = box.tmp / "fakes.ps1"
    fakes.write_text(
        "function New-ScheduledTaskAction { param($Execute, $Argument) "
        'Add-Content $env:FAKE_CALLS "action $Execute $Argument" }\n'
        "function New-ScheduledTaskTrigger { param([switch]$Once, $At, $RepetitionInterval) "
        'Add-Content $env:FAKE_CALLS "trigger $RepetitionInterval" }\n'
        "function New-ScheduledTaskSettingsSet { param($MultipleInstances, $ExecutionTimeLimit, "
        "[switch]$StartWhenAvailable, [switch]$AllowStartIfOnBatteries, [switch]$DontStopIfGoingOnBatteries) "
        'Add-Content $env:FAKE_CALLS "settings $MultipleInstances $ExecutionTimeLimit $AllowStartIfOnBatteries '
        '$DontStopIfGoingOnBatteries" }\n'
        f"function Register-ScheduledTask {{ param($TaskName, $Action, $Trigger, $Settings, [switch]$Force) {register} }}\n"
        f"& '{SCRIPT}' -Install -Root '{root or box.root}'\n"
        "exit $LASTEXITCODE\n",
        encoding="ascii",
    )
    return fakes


def test_install_registers_the_task_and_installs_from_github(box):
    fakes = install_wrapper(box)
    for _ in range(2):  # running it again must not fail
        done = box.run(script=fakes, root=False)
        assert done.returncode == 0, done.stdout + done.stderr
    assert [x.split(" ", 2)[2] for x in box.lines("uv")][
        0
    ] == "tool install git+https://github.com/DarkSquash/aifw@main"
    action = box.lines("action")[0]
    assert (
        "conhost.exe --headless powershell.exe" in action and "-Root" in action and str(box.state) in action
    )
    assert box.lines("trigger")[0].endswith("00:10:00")
    assert box.lines("settings")[0].startswith("settings IgnoreNew ") and box.lines("settings")[0].endswith(
        "True True"
    )
    assert box.lines("register")[0] == "register aifw-update True"
    assert (box.state / "update-local.ps1").read_bytes() == SCRIPT.read_bytes()


def test_install_fails_when_the_task_cannot_be_registered(box):
    done = box.run(script=install_wrapper(box, register='throw "denied"'), root=False)
    assert done.returncode == 1
    assert "registered" not in done.stdout


def test_missing_uv_is_a_failure_not_a_success(box):
    # git ran before, so a stale exit code 0 would look like success if the missing uv left it alone.
    new = commit(box.origin, "f.txt", "dois\n")
    (box.bin / "uv.cmd").unlink()
    found = subprocess.run(
        [POWERSHELL, "-NoProfile", "-Command", "Get-Command uv -ErrorAction SilentlyContinue"],
        env=box.env(),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
    ).stdout
    assert found.strip() == ""  # the real uv is not on the test PATH either
    assert box.run().returncode != 0
    assert box.applied() != new and box.lines("aifw") == []
    assert len(box.lines("msg")) == 1


def test_install_refuses_a_worktree(box):
    worktree = box.tmp / "wt"
    git(box.root, "worktree", "add", "-q", str(worktree), "-b", "other")
    done = box.run(script=install_wrapper(box, root=worktree), root=False)
    assert done.returncode == 1
    assert "main folder" in done.stdout + done.stderr
    assert box.lines("uv") == [] and box.lines("register") == []
    assert not (box.state / "update-local.ps1").exists()


def test_copy_keeps_the_old_script_when_the_local_one_differs_from_origin(box):
    (box.origin / "scripts").mkdir()
    (box.origin / "scripts" / "update-local.ps1").write_bytes(SCRIPT.read_bytes())
    commit(box.origin, "x.txt", "x\n")
    git(box.root, "pull", "-q")
    (box.root / "scripts" / "update-local.ps1").write_bytes(SCRIPT.read_bytes() + b"# local\n")
    commit(box.origin, "y.txt", "y\n")  # the merge goes through and the local edit survives it
    box.state.mkdir(parents=True)
    stale = box.state / "update-local.ps1"
    stale.write_bytes(SCRIPT.read_bytes())
    assert box.run(script=stale).returncode == 0
    assert box.applied() is not None
    assert stale.read_bytes() == SCRIPT.read_bytes()
    assert "copy" in box.log()


def test_merge_never_overwrites_an_ignored_local_file(box):
    (box.origin / ".gitignore").write_text("ign.txt\n", encoding="utf-8")
    commit(box.origin, "x.txt", "x\n")
    git(box.root, "pull", "-q")
    (box.root / "ign.txt").write_text("meu\n", encoding="utf-8")
    (box.origin / "ign.txt").write_text("deles\n", encoding="utf-8")
    git(box.origin, "add", "-f", "ign.txt")
    git(box.origin, "commit", "-qm", "track ign.txt")
    assert box.run().returncode != 0
    assert (box.root / "ign.txt").read_text() == "meu\n"
    assert box.applied() is None and box.lines("aifw") == []
    assert len(box.lines("msg")) == 1


def test_session_in_a_folder_with_brackets_postpones(tmp_path):
    box = make_box(tmp_path, "proj [x]")
    commit(box.origin, "f.txt", "dois\n")
    box.session(box.root, age_minutes=1)
    assert box.run().returncode == 0
    assert box.lines("uv") == [] and box.applied() is None


def test_folder_with_brackets_is_applied_to_the_end(tmp_path):
    box = make_box(tmp_path, "proj [x]")
    new = commit(box.origin, "f.txt", "dois\n")
    done = box.run()
    assert done.returncode == 0, done.stdout + done.stderr
    assert len(box.lines("aifw")) == 2 and box.applied() == new


def test_install_registers_a_clean_absolute_root(box):
    done = box.run(script=install_wrapper(box, root=f"{box.root}\\"), root=False)
    assert done.returncode == 0, done.stdout + done.stderr
    assert f'-Root "{box.root}"' in box.lines("action")[0]
