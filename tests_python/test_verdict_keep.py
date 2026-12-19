"""The session's verdict only rises (D1), the assessor fails fast, and its text is redacted (audit-hook-reliability)."""

import io
import json
import urllib.error

import pytest

from aifw import assessment, hooks, secrets, specs
from aifw.common import AifwError
from aifw.context import redact
from test_agent_autonomy import AT, requested
from test_assessor_active import project, prompt, use  # noqa: F401
from test_delegation_verdict import TASK, assessed, delegate, failed_assess, verdict_file

FOLLOW_UP = "agora ajusta também o texto da mensagem"


def saved(root):
    return json.loads(verdict_file(root).read_text(encoding="utf-8"))


def l3_critical(root, monkeypatch):
    use(monkeypatch)  # L2 risk, high complexity: L3-CRITICAL
    prompt(root, TASK)
    assert saved(root)["path"] == "L3-CRITICAL"


def offline(*_):
    raise AifwError("NOT_READY", "offline")


# SCN-ASSESSOR-VERDICT-KEEP


def test_a_lower_message_keeps_the_saved_verdict(project, monkeypatch):  # noqa: F811
    l3_critical(project, monkeypatch)
    use(monkeypatch, risk="L0", complexity="simples")  # L1-FAST
    context = prompt(project, FOLLOW_UP)["hookSpecificOutput"]["additionalContext"]
    assert saved(project)["path"] == "L3-CRITICAL"
    assert "L3 CRITICAL" in context and "L1 FAST" in context and "continua" in context
    assert "revisão só por testes" not in context  # the lower path's rule never reaches the agent
    assert delegate(project, "aifw-quick")["permissionDecision"] == "deny"
    assert delegate(project, "aifw-executor")["permissionDecision"] == "deny"


def test_an_unavailable_assessor_erases_nothing(project, monkeypatch):  # noqa: F811
    l3_critical(project, monkeypatch)
    monkeypatch.setattr(assessment, "decide", offline)
    context = prompt(project, "pode continuar com o próximo passo do plano")["hookSpecificOutput"][
        "additionalContext"
    ]
    assert saved(project)["status"] == "recorded" and saved(project)["path"] == "L3-CRITICAL"
    assert "indisponível" in context and "L3 CRITICAL" in context
    assert delegate(project, "aifw-quick")["permissionDecision"] == "deny"
    failed_assess(project)  # a failed `aifw change assess` erases nothing either
    assert saved(project)["path"] == "L3-CRITICAL"


def test_each_axis_keeps_its_higher_value(project, monkeypatch):  # noqa: F811
    use(monkeypatch, risk="L2", complexity="moderada")  # L2-CRITICAL
    prompt(project, TASK)
    use(monkeypatch, risk="L1", complexity="alta")  # L3-SAFE
    prompt(project, FOLLOW_UP)
    assert saved(project)["path"] == "L3-CRITICAL"


def test_a_higher_message_raises_the_verdict(project, monkeypatch):  # noqa: F811
    use(monkeypatch, risk="L0", complexity="simples")
    prompt(project, TASK)
    assert saved(project)["path"] == "L1-FAST"
    assert delegate(project, "aifw-quick") is None
    use(monkeypatch)
    context = prompt(project, FOLLOW_UP)["hookSpecificOutput"]["additionalContext"]
    assert saved(project)["path"] == "L3-CRITICAL" and "continua" not in context
    assert delegate(project, "aifw-quick")["permissionDecision"] == "deny"


def test_the_assess_command_replaces_on_purpose(project, monkeypatch):  # noqa: F811
    l3_critical(project, monkeypatch)
    assessed(project, "L2-SAFE")
    assert saved(project)["path"] == "L2-SAFE"
    assert delegate(project, "aifw-executor") is None


def test_the_message_that_approves_a_plan_is_not_assessed(project, monkeypatch):  # noqa: F811
    use(monkeypatch)
    specs.create_change(project, dict(id="big", title="Big", summary="S", level="L3", createdAt=AT))
    requested(project, "big")
    reply = "sim, pode seguir, perfeito, valeu"  # five words: long enough to be assessed as a request
    assert assessment.is_request(reply) and specs.approving(reply)
    context = prompt(project, reply)["hookSpecificOutput"]["additionalContext"]
    assert "aprovação da mudança big registrada" in context
    assert not (project / assessment.SHADOW_LOG).exists()
    assert not verdict_file(project).exists()


# SCN-ASSESSOR-FAIL-FAST


@pytest.fixture
def clock(monkeypatch):
    """Counts the calls and adds up every timeout and pause, without waiting."""
    spent = dict(calls=0, seconds=0.0)

    def sleep(seconds):
        spent["seconds"] += seconds

    monkeypatch.setattr(assessment.time, "sleep", sleep)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    return spent


def failing(spent, error):
    def urlopen(request, timeout=None):
        spent["calls"] += 1
        spent["seconds"] += timeout
        raise error

    return urlopen


@pytest.mark.parametrize("code", [400, 401, 403, 404])
def test_a_permanent_error_is_not_repeated(clock, monkeypatch, code):
    error = urllib.error.HTTPError(assessment.URL, code, "no", {}, io.BytesIO(b""))
    monkeypatch.setattr(assessment.urllib.request, "urlopen", failing(clock, error))
    with pytest.raises(AifwError):
        assessment.decide("m", "state", {})
    assert clock["calls"] == 1


@pytest.mark.parametrize(
    "error",
    [
        TimeoutError("timed out"),
        urllib.error.URLError("offline"),
        urllib.error.HTTPError(assessment.URL, 429, "slow down", {}, io.BytesIO(b"")),
        urllib.error.HTTPError(assessment.URL, 503, "down", {}, io.BytesIO(b"")),
    ],
)
def test_a_passing_error_waits_at_most_ten_seconds(clock, monkeypatch, error):
    monkeypatch.setattr(assessment.urllib.request, "urlopen", failing(clock, error))
    with pytest.raises(AifwError):
        assessment.decide("m", "state", {})
    assert clock["calls"] == 2 and clock["seconds"] <= 10


def test_a_malformed_answer_never_breaks_the_impasse_attempt(tmp_path, monkeypatch):
    from aifw.common import read_yaml, write_yaml
    from test_hooks import run
    from test_workflows import init

    init(tmp_path)
    manifest = read_yaml(tmp_path / "aifw.yaml")
    manifest["spec"].update(
        assessment=dict(mode="shadow", features=["tasks", "impasse"]), externalAllowlist=["openrouter"]
    )
    write_yaml(tmp_path / "aifw.yaml", manifest)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(assessment, "decide", lambda *_: ({}, 0.0))  # KeyError: 'same'
    run(tmp_path, "impasse", "open", "--id", "login", "--impact", "L2")
    for n in (1, 2):
        case, _ = run(
            tmp_path,
            *("impasse", "attempt", "--id", "login", "--outcome", "failure", "--at", AT),
            *("--hypothesis", f"cause {n}", "--intervention", f"fix {n}", "--evidence", "log.txt"),
        )
    assert len(case["attempts"]) == 2


# SCN-ASSESSOR-REDACT

# Synthetic values, built at run time so the repository holds no secret-looking literal.
SAMPLES = {
    "private-key": "-----BEGIN RSA "
    + "PRIVATE KEY-----\nMIIEow"
    + "IBAAKCAQEA\n-----END RSA "
    + "PRIVATE KEY-----",
    "aws-access-key": "AK" + "IA" + "Q" * 16,
    "github-token": "gh" + "p_" + "a1" * 18,
    "api-key": "s" + "k-" + "b2" * 12,
    "slack-token": "xo" + "xb-" + "1234567890-abc",
    "google-api-key": "AI" + "za" + "c3" * 17 + "d",
    "assigned-secret": "client_secret = '" + "e4" * 6 + "'",
}


def test_every_scan_pattern_has_a_sample():
    assert set(SAMPLES) == set(secrets.PATTERNS)
    assert all(secrets.PATTERNS[rule].search(value) for rule, value in SAMPLES.items())


@pytest.mark.parametrize("rule", sorted(secrets.PATTERNS))
def test_redact_erases_what_the_scan_finds(rule):
    text = redact(f"rode com {SAMPLES[rule]} agora")
    assert not secrets.PATTERNS[rule].search(text)
    assert "MIIEow" not in text  # the key's body goes too, not just its header
    assert "rode com" in text and "agora" in text


@pytest.mark.parametrize(
    "line, value",
    [
        ("DB_PASSWORD=" + "hunter2" * 2, "hunter2"),
        ("export OPENAI_API_KEY=" + "f5" * 10, "f5f5"),
        ("CLIENT_SECRET: " + "g6" * 5, "g6g6"),
        ("MY_ACCESS_TOKEN=" + "abc" * 3, "abcabc"),
    ],
)
def test_redact_erases_secrets_named_by_a_variable(line, value):
    assert value not in redact(line)


def test_text_leaving_the_machine_is_redacted(monkeypatch):
    sent = []

    def urlopen(request, timeout=None):
        sent.append(request.data.decode())
        return io.BytesIO(json.dumps(dict(answers={})).encode())

    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(assessment.urllib.request, "urlopen", urlopen)
    assessment.decide("m", f"hipótese com {SAMPLES['github-token']}", {})
    assert sent and SAMPLES["github-token"] not in sent[0]


def test_an_asked_command_is_logged_redacted(project):  # noqa: F811
    token = SAMPLES["github-token"]
    command = f"git push https://x:{token}@example.com/r.git"
    hooks.handle(dict(cwd=str(project), session_id="s", tool_name="Bash", tool_input=dict(command=command)))
    log = (project / ".aifw/runs/s.jsonl").read_text(encoding="utf-8")
    assert '"Ask"' in log and token not in log


def test_a_hook_error_with_a_secret_is_redacted(project, monkeypatch):  # noqa: F811
    token = SAMPLES["github-token"]

    def broken(root, payload):
        raise RuntimeError(f"curl -H 'Authorization: token {token}' falhou")

    monkeypatch.setitem(hooks.HANDLERS, "PreToolUse", broken)
    monkeypatch.setitem(hooks.HANDLERS, "PostToolUse", broken)
    out = hooks.handle(dict(cwd=str(project), session_id="s", tool_name="Bash", tool_input=dict(command="x")))
    assert token not in json.dumps(out)
    hooks.handle(dict(cwd=str(project), session_id="s", hook_event_name="PostToolUse", tool_name="Bash"))
    log = (project / ".aifw/runs/s.jsonl").read_text(encoding="utf-8")
    assert "HookError" in log and token not in log
