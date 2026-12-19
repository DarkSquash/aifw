import subprocess
import sys
import time

import pytest

from aifw import gates

# The child starts a grandchild that sleeps; a timeout that kills only the child waits for the grandchild.
GRANDCHILD = "import subprocess, sys; subprocess.run([sys.executable, '-c', 'import time; time.sleep(30)'])"


def test_timeout_kills_the_process_tree_within_the_limit():
    started = time.monotonic()
    result = gates.run_command(sys.executable, ["-c", GRANDCHILD], timeout=2)
    assert time.monotonic() - started < 6
    assert set(result) == {"ok", "stdout", "stderr"} and result["ok"] is False
    assert "timed out" in result["stderr"]


def test_normal_run_keeps_the_result_shape():
    result = gates.run_command(sys.executable, ["-c", "print('hi')"], timeout=30)
    assert result["ok"] is True and result["stdout"].strip() == "hi"
    assert gates.run_command(sys.executable, ["-c", "raise SystemExit(3)"], timeout=30)["ok"] is False
    assert gates.run_command("aifw-no-such-program", [], timeout=30)["ok"] is False


def test_interrupt_kills_the_child_and_propagates(monkeypatch):  # SCN-AIFW-GATE-TIMEOUT
    started, real = [], subprocess.Popen.communicate

    def interrupted(self, *args, **kwargs):
        if not started:
            started.append(self)
            raise KeyboardInterrupt
        return real(self, *args, **kwargs)

    monkeypatch.setattr(subprocess.Popen, "communicate", interrupted)
    with pytest.raises(KeyboardInterrupt):
        gates.run_command(sys.executable, ["-c", "import time; time.sleep(30)"], timeout=30)
    child = started[0]
    child.wait(timeout=5)
    assert child.returncode is not None
