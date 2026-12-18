"""aifw claude enable --headroom on|off and the claude check warning (change headroom-proxy); no real network."""

import http.client
import json
import shutil

import pytest

from aifw import claude, cli
from aifw.claude import HEADROOM_URL, check_project, enable_project
from test_workflows import init

REAL_WHICH = shutil.which
REAL_UP = claude.headroom_up
OTHER = {"permissions": {"allow": ["Bash(ls)"]}}


@pytest.fixture
def proxy(monkeypatch):
    """headroom on PATH and /health answering; `proxy.up = False` makes it fail. Records the probes."""

    class Proxy:
        up, calls = True, []

    state = Proxy()
    monkeypatch.setattr(
        shutil,
        "which",
        lambda cmd, *a, **k: "/fake/headroom" if cmd == "headroom" else REAL_WHICH(cmd, *a, **k),
    )
    monkeypatch.setattr(claude, "headroom_up", lambda url: state.calls.append(url) or state.up)
    return state


def local(root):
    return root / ".claude/settings.local.json"


def seed(root, text):
    local(root).parent.mkdir(exist_ok=True)
    local(root).write_text(text, encoding="utf-8")


def test_on_writes_keys_keeps_others_and_is_idempotent(tmp_path, proxy):
    init(tmp_path)
    seed(tmp_path, json.dumps(OTHER))
    assert "headroom on" in enable_project(tmp_path, headroom="on")["headroom"]
    data = json.loads(local(tmp_path).read_text())
    assert data["env"] == {"ANTHROPIC_BASE_URL": HEADROOM_URL, "ENABLE_TOOL_SEARCH": "true"}
    assert data["permissions"] == OTHER["permissions"]
    assert ".claude/settings.local.json" in (tmp_path / ".gitignore").read_text().splitlines()
    first = local(tmp_path).read_bytes()
    enable_project(tmp_path, headroom="on")
    assert local(tmp_path).read_bytes() == first


@pytest.mark.parametrize(
    "case", ["no-headroom", "health-fails", "other-url", "other-tool-search", "malformed", "not-dict"]
)
def test_on_refused_leaves_file_untouched(tmp_path, proxy, monkeypatch, case):
    init(tmp_path)
    text = {
        "other-url": '{"env": {"ANTHROPIC_BASE_URL": "http://elsewhere"}}',
        "other-tool-search": '{"env": {"ENABLE_TOOL_SEARCH": "false"}}',
        "malformed": "{not json",
        "not-dict": "[]",
    }.get(case, json.dumps(OTHER))
    seed(tmp_path, text)
    if case == "no-headroom":
        monkeypatch.setattr(
            shutil, "which", lambda cmd, *a, **k: None if cmd == "headroom" else REAL_WHICH(cmd)
        )
    proxy.up = case != "health-fails"
    before = local(tmp_path).read_bytes()
    result = enable_project(tmp_path, headroom="on")
    assert result["status"] == "enabled" and result["headroom"]
    assert not result["headroom"].startswith("headroom on")
    assert local(tmp_path).read_bytes() == before


def test_off_restores_content_and_enable_without_option_is_inert(tmp_path, proxy):
    init(tmp_path)
    seed(tmp_path, json.dumps(OTHER, indent=2) + "\n")
    before = local(tmp_path).read_text()
    enable_project(tmp_path, headroom="on")
    enable_project(tmp_path, headroom="off")
    assert json.loads(local(tmp_path).read_text()) == OTHER
    assert "env" not in json.loads(local(tmp_path).read_text())
    assert json.loads(before) == OTHER
    proxy.calls.clear()
    on_disk = local(tmp_path).read_bytes()
    assert "headroom" not in enable_project(tmp_path)
    assert proxy.calls == [] and local(tmp_path).read_bytes() == on_disk


def test_off_deletes_file_when_empty_and_keeps_foreign_values(tmp_path, proxy):
    init(tmp_path)
    enable_project(tmp_path, headroom="on")
    enable_project(tmp_path, headroom="off")
    assert not local(tmp_path).exists()
    assert "nothing" in enable_project(tmp_path, headroom="off")["headroom"]
    seed(tmp_path, '{"env": {"ANTHROPIC_BASE_URL": "http://elsewhere"}}')
    before = local(tmp_path).read_bytes()
    enable_project(tmp_path, headroom="off")
    assert local(tmp_path).read_bytes() == before


def test_check_warns_only_when_on_and_proxy_down(tmp_path, proxy):
    init(tmp_path)
    enable_project(tmp_path, graphify=False)
    proxy.calls.clear()
    assert not [f for f in check_project(tmp_path, tmp_path)["findings"] if "headroom" in f]
    assert proxy.calls == []
    enable_project(tmp_path, graphify=False, headroom="on")
    proxy.up = False
    findings = [f for f in check_project(tmp_path, tmp_path)["findings"] if "headroom" in f]
    assert (
        len(findings) == 1 and "--headroom off" in findings[0] and "headroom proxy --port 8787" in findings[0]
    )
    proxy.up = True
    assert not [f for f in check_project(tmp_path, tmp_path)["findings"] if "headroom" in f]


@pytest.fixture
def garbage_proxy(monkeypatch, proxy):
    """Something answers on the port but not with HTTP: the real headroom_up runs and gets BadStatusLine."""

    class Opener:
        def open(self, *args, **kwargs):
            raise http.client.BadStatusLine("garbage")

    monkeypatch.setattr(claude, "headroom_up", REAL_UP)
    monkeypatch.setattr(claude.urllib.request, "build_opener", lambda *handlers: Opener())


def test_non_http_answer_counts_as_proxy_down(tmp_path, garbage_proxy):
    init(tmp_path)
    assert claude.headroom_up(HEADROOM_URL) is False
    result = enable_project(tmp_path, headroom="on")
    assert "not responding" in result["headroom"] and not local(tmp_path).exists()
    seed(tmp_path, json.dumps({"env": {"ANTHROPIC_BASE_URL": HEADROOM_URL}}))
    findings = [f for f in check_project(tmp_path, tmp_path)["findings"] if "headroom" in f]
    assert len(findings) == 1 and "not responding" in findings[0]


def test_check_tolerates_malformed_local_settings(tmp_path, proxy):
    init(tmp_path)
    seed(tmp_path, "{bad")
    check_project(tmp_path, tmp_path)
    seed(tmp_path, "[]")
    check_project(tmp_path, tmp_path)


@pytest.mark.parametrize("up", [True, False])
def test_scn_headroom_default_enable_without_option(tmp_path, proxy, monkeypatch, capsys, up):
    """SCN-HEADROOM-DEFAULT: `aifw claude enable` without --headroom behaves like `--headroom on`."""
    init(tmp_path)
    monkeypatch.chdir(tmp_path)
    proxy.up = up
    assert cli.main(["claude", "enable", "--no-graphify", "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    if up:
        assert json.loads(local(tmp_path).read_text())["env"] == {
            "ANTHROPIC_BASE_URL": HEADROOM_URL,
            "ENABLE_TOOL_SEARCH": "true",
        }
    else:
        assert not local(tmp_path).exists()
        assert "not responding" in result["headroom"]
