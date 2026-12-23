import pytest

from aifw.shell import analyze

TEXT = "open('n.txt', 'w').write('socket and requests')"


@pytest.mark.parametrize(
    "command",
    [
        f'python -c "{TEXT}"',
        f"python - <<'E'\n{TEXT}\nE",
        "python - <<'E'\n# requests and socket are mentioned here\nprint(1)\nE",
        "python3 - <<'E'\nx = 'urllib.request'\nE",
    ],
)
def test_network_names_in_text_or_comments_are_not_external(command):  # SCN-HOOK-NETWORK-TEXT
    assert analyze(command)["kind"] in {"read-only", "filesystem-write"}


@pytest.mark.parametrize(
    "code",
    [
        "import socket",
        "import http.client",
        "from urllib import request",
        "from http import client",
        "import urllib.request as u",
        "import requests",
        "x = urllib.request.urlopen(u)",
        "def f(: socket",  # unreadable: whole text
        "x = 'socket'; import importlib",  # RUNS_PROGRAMS matches: whole text (also opaque)
    ],
)
def test_network_imports_and_uses_are_external(code):  # SCN-HOOK-NETWORK-IMPORT
    for command in (f"python - <<'E'\n{code}\nE", f'python -c "{code}"'):
        assert analyze(command)["kind"] in {"external-write", "opaque"}
        assert any(r["kind"] == "external-write" for r in analyze(command)["requests"])


def test_javascript_is_still_read_from_the_text():
    assert analyze("node -e \"var s = 'requests'\"")["kind"] == "external-write"


@pytest.mark.parametrize(
    "code",
    [
        "import zmq; zmq.Context().socket(zmq.PUSH)",  # the attribute after a call still counts
        "d[0].socket.go()",  # and after an index
        'timeit.timeit("requests.post(u)", setup="import requests")',  # code run from a string: whole text
        'cProfile.run("import requests")',
        'runpy.run_module("requests")',
        "page.evaluate(\"fetch('u')\")",
        'import imaplib; m = imaplib.IMAP4_SSL("h"); m.fetch("1", "(RFC822)")',  # a call with a string argument
        'import tornado.httpclient as t; t.HTTPClient().fetch("https://x")',
        'import myapp; myapp.session().http.request("POST", u)',
        'import urllib.request as u; u.urlopen(f"{u.Request(x)}")',  # an f-string keeps its expression
        'x = f"{requests.get(u)}"',
        'timeit.timeit("requests.post(u)")',
        'pdb.run("import requests")',
        'trace.Trace().run("import requests")',
        'doctest.run_docstring_examples("requests.get(u)", g)',
        'page.evaluate_handle("fetch(u)")',
        'driver.execute_script("fetch(u)")',
        'driver.execute_async_script("fetch(u)")',
        'page.add_init_script("fetch(u)")',
        'from os import system; system("curl x")  # requests',
        'from os import popen; popen("curl x")  # requests',
        'cProfile.run("x"); import requests',
        'profile.run("import requests")',
    ],
)
def test_network_use_behind_calls_or_strings_still_asks(code):  # SCN-HOOK-NETWORK-IMPORT
    command = f"python - <<'E'\n{code}\nE"
    assert any(r["kind"] == "external-write" for r in analyze(command)["requests"])
