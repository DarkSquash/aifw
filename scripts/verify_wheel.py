"""Exercise an installed release outside the checkout, with Node absent from PATH.

Usage: <isolated-env-python> scripts/verify_wheel.py
The caller installs the wheel in that environment first.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib

# The source version the installed wheel must carry.
VERSION = tomllib.loads((Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8"))[
    "project"
]["version"]


def verify():
    # Keep only Python scripts and the OS tools needed to start Python on Windows.
    scripts = Path(sys.executable).parent
    command = scripts / ("aifw.exe" if os.name == "nt" else "aifw")
    env = dict(os.environ, PATH=str(scripts), PYTHONPATH="", PYTHONUTF8="1")
    assert shutil.which("node", path=env["PATH"]) is None
    with tempfile.TemporaryDirectory(prefix="aifw-wheel-") as directory:
        command_count = 0

        def run(*args, expected=0):
            nonlocal command_count
            command_count += 1
            result = subprocess.run(
                [str(command), *args],
                cwd=directory,
                env=env,
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=60,
            )
            assert result.returncode == expected, result.stderr or result.stdout
            return result.stdout

        assert run("--version").strip() == VERSION
        run("init", "--id", "installed", "--name", "Installed", "--python", "--json")
        run("map", "check", "--json")
        run("intake", "status", "--json", expected=2)
        project = Path(directory)
        (project / "docs").mkdir(exist_ok=True)
        (project / "docs/login.md").write_text("# Login\n", encoding="utf-8")
        run("context", "index", "--json")
        run("context", "check", "--json")
        import aifw
        from aifw.common import assets

        assert Path(aifw.__file__).is_relative_to(Path(sys.prefix))
        assert (assets() / "templates/project-scaffold.json").is_file()
        assert (assets() / "templates/project-blueprint.md").is_file()
        assert (assets() / "schemas/project-manifest.schema.json").is_file()
        print(
            json.dumps(
                dict(
                    status="pass",
                    version=VERSION,
                    nodeOnPath=False,
                    isolatedPackage=str(aifw.__file__),
                    commands=command_count,
                ),
                indent=2,
            )
        )


if __name__ == "__main__":
    verify()
