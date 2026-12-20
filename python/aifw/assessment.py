"""Assessments by a decision model: in shadow mode they only record what the model suggests.

Each feature asks the Decider through OpenRouter and writes its suggestion to a local log:

- tasks: risk, importance and complexity of a request, turned into an execution path by a fixed rule
  (complexity L1/L2/L3 and level FAST/SAFE/CRITICAL, ADR-0048); facts from the git diff set a floor for
  risk that the model cannot lower.
- impasse: whether a new correction attempt repeats an earlier one in other words.

With the tasks feature on, each request reaches the agent with its path (ADR-0036, ADR-0037). The
other features stay in shadow mode; a person may record whether they agree with any of them.
"""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.request

from .common import FEATURES, AifwError, digest, git, now, read_yaml, require
from .common import append_jsonl as append
from .common import read_jsonl as read_lines

URL = "https://openrouter.ai/api/alpha/decisions"
DEFAULT_MODEL = "perplexity/pplx-decider-v1.3:free"
LOGS = {
    "tasks": (".aifw/assessments/shadow.jsonl", ".aifw/assessments/verdicts.jsonl"),
    "impasse": (".aifw/assessments/impasse.jsonl", ".aifw/assessments/impasse-verdicts.jsonl"),
    "intake": (".aifw/assessments/intake.jsonl", ".aifw/assessments/intake-verdicts.jsonl"),
    "traceability": (".aifw/assessments/traceability.jsonl", ".aifw/assessments/traceability-verdicts.jsonl"),
}
SHADOW_LOG, VERDICTS = LOGS["tasks"]
ACTIVATION = dict(requests=50, agreement=0.9)
MIN_TASK_WORDS = 5  # shorter prompts are replies, not tasks, and are not assessed automatically
# Messages the session receives without the person typing them: subagent reports, notices from
# other sessions, background tasks and hooks, and the brief of a session another one started.
AUTOMATIC_PROMPT = re.compile(r"\s*(<[a-z][\w-]*[\s>]|Background \(from the session|Stop hook feedback)")


def is_request(prompt):
    """A request the person typed: not a slash command, a short reply or an automatic message."""
    text = prompt.strip()
    return (
        not text.startswith("/") and len(text.split()) >= MIN_TASK_WORDS and not AUTOMATIC_PROMPT.match(text)
    )


REPEAT_THRESHOLD = 0.7
LEVELS = ["L0", "L1", "L2", "L3"]
IMPORTANCE = ["baixa", "média", "alta", "crítica"]
COMPLEXITY = ["trivial", "simples", "moderada", "alta"]
# The execution path is the complexity (L1, L2, L3) and the level, which is the risk (ADR-0048).
COMPLEXITY_LEVELS = ["L1", "L2", "L3"]
RISK_LEVELS = ["FAST", "SAFE", "CRITICAL"]
PATHS = [f"{c}-{r}" for c in COMPLEXITY_LEVELS for r in RISK_LEVELS]
VALUES = {
    "tasks": PATHS,
    "impasse": ["repeat", "distinct"],
    "intake": ["right", "wrong"],
    "traceability": ["right", "wrong"],
}
WEAK_TRACE_THRESHOLD = 0.5
SPECIFICITY = ["vaga", "parcial", "específica"]
INTAKE_FIELDS = ("problem", "audiences", "outcomes", "scope.in", "scope.out")
QUESTIONS = {
    "risk": dict(
        type="choice",
        instructions="Qual o nível de risco desta mudança?",
        criteria={
            "L0": "só documentação ou leitura, sem mudar comportamento",
            "L1": "muda comportamento dentro de um único módulo, sem contrato compartilhado, dados sensíveis, autorização, produção ou custo externo",
            "L2": "atravessa módulos, muda contrato compartilhado, dados sensíveis, design system global, custo externo, produção ou autorização",
            "L3": "núcleo do framework ou constituição, fronteira de segurança, migração destrutiva, quebra de contrato público ou efeito irreversível em produção",
        },
    ),
    "importance": dict(
        type="score",
        instructions="Qual a importância desta tarefa para o negócio?",
        criteria=[
            "baixa: pode esperar, efeito pequeno",
            "média: útil, prazo normal",
            "alta: afeta usuários ou receita",
            "crítica: bloqueia a operação ou tem prazo inadiável",
        ],
    ),
    "complexity": dict(
        type="score",
        instructions="Qual a dificuldade técnica desta tarefa?",
        criteria=[
            "trivial: uma alteração óbvia",
            "simples: poucos arquivos, solução conhecida",
            "moderada: vários passos ou alguma investigação",
            "alta: desenho novo, várias partes ou causa desconhecida",
        ],
    ),
}
SAME_ATTEMPT = dict(
    type="noul",
    instructions="A nova tentativa repete, na prática, a estratégia da tentativa anterior?",
    criteria={
        "true": "mesma hipótese e mesma intervenção, ainda que escritas com outras palavras",
        "false": "a hipótese ou a intervenção é realmente diferente",
    },
)
SPECIFIC_ANSWER = dict(
    type="score",
    instructions="A resposta é específica o bastante para guiar decisões de produto?",
    criteria=[
        "vaga: genérica, adiada ou sem conteúdo verificável (por exemplo, a definir, todos, melhorar o sistema)",
        "parcial: dá uma direção, mas falta quem, quanto ou o limite",
        "específica: concreta e verificável, dá para decidir com ela",
    ],
)
COVERS = dict(
    type="noul",
    instructions="Este cenário verifica o comportamento exigido por este requisito?",
    criteria={
        "true": "passar no cenário mostra que o requisito foi cumprido",
        "false": "o cenário testa outra coisa, ou só uma parte irrelevante do requisito",
    },
)
# Trivial and simple tasks share L1 (ADR-0048); the risk the model gives (L0-L3) becomes the level.
COMPLEXITY_LEVEL = {"trivial": "L1", "simples": "L1", "moderada": "L2", "alta": "L3"}
RISK_LEVEL = {"L0": "FAST", "L1": "SAFE", "L2": "CRITICAL", "L3": "CRITICAL"}
RISK_WORD = {"L0": "baixo", "L1": "médio", "L2": "alto", "L3": "crítico"}


def split_path(path):
    """The complexity and the level of a path such as L2-SAFE."""
    complexity, level = path.split("-")
    return complexity, level


def plan_rule(complexity, level):
    if complexity == "L1":
        return "sem etapa de planejamento: delegue a tarefa inteira direto"
    if complexity == "L2" and level != "CRITICAL":
        return (
            "sem etapa de planejamento nem plano do agente principal: "
            "delegue a tarefa inteira direto ao `aifw-executor`, que planeja e executa"
        )
    return "você (o agente principal) planeja e divide o trabalho em tarefas"


def execute_rule(complexity, level):
    if complexity == "L1" and level != "CRITICAL":
        return "`aifw-quick` (Haiku) executa"
    if complexity == "L3" and level == "CRITICAL":
        return "`aifw-executor` (Sonnet) executa, chamado com o modelo do topo (`model: opus` ou superior)"
    return "`aifw-executor` (Sonnet) executa"


def review_rule(complexity, level):
    if complexity == "L1" or complexity == "L2" and level == "FAST":
        return "revisão só por testes e gates"
    if complexity == "L3" and level == "FAST" or complexity == "L2" and level == "SAFE":
        return "`aifw-qa` revisa, sem adversário"
    return "`aifw-adversary` revisa e, sem achado provado, depois `aifw-qa`"


def path_rule(path):
    complexity, level = split_path(path)
    return (
        f"{plan_rule(complexity, level)}; {execute_rule(complexity, level)}; {review_rule(complexity, level)}"
    )


# One fixed cascade per path of complexity (L1-L3) and level (FAST, SAFE, CRITICAL) (ADR-0048).
PATH_RULE = {path: path_rule(path) for path in PATHS}
# Where the adversary runs and the level is not CRITICAL, one reviewer may do (ADR-0046); only L3 SAFE.
LIGHT_REVIEW = (
    "Perfil de revisão interface ou texto declarado no chat: só o aifw-qa revisa; sem declaração, os dois."
)


# Conditional reviewers (ADR-0069): aifw-security for sensitive code, aifw-tester for UI in the diff.
DOC_FILE = re.compile(r"(^|/)docs/|\.(md|txt|rst)$", re.I)
SENSITIVE_FILES = {"python/aifw/hooks.py", "python/aifw/shell.py", ".aifw/permissions.yaml"}
SENSITIVE_WORDS = {
    "oauth", "login", "logout", "signin", "signup", "session", "sessions", "token", "tokens", "jwt",
    "permission", "permissions",
    "password", "passwords", "passwd", "cookie", "cookies", "form", "forms", "input", "inputs", "api", "apis",
    "route", "routes", "router", "controller", "controllers", "sql", "query", "queries", "crypto", "secret",
    "secrets", "http", "https", "fetch",
}  # fmt: skip
SENSITIVE_CODE = re.compile(
    r"\b(passwords?|passwd|tokens?|jwt|cookies?|set-cookie|httponly|samesite|localstorage|sessionstorage"
    r"|innerhtml|dangerouslysetinnerhtml|csrf|cors|bcrypt|argon2|hashlib|crypto|secrets?|api[_-]?key"
    r"|subprocess|os\.system|eval\(|exec\(|select\s.+\sfrom|insert\s+into|delete\s+from|fetch\(|axios"
    r"|xmlhttprequest|urllib|requests\.(get|post|put|patch|delete))",
    re.I,
)
UI_FILE = re.compile(
    r"\.(tsx|jsx|vue|svelte|astro|html?|css|scss|sass|less)$|(^|/)(components|pages|views|screens|layouts)/",
    re.I,
)


def path_words(path):
    """The words of a path, camelCase split: app/LoginForm.tsx is app, login, form, tsx."""
    return {w.lower() for w in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+", path)}


def review_triggers(files, added):
    """Which conditional reviewers a diff calls: files that touch sensitive code and UI (docs never count)."""
    code = [f for f in files if not DOC_FILE.search(f)]
    # auth is a prefix: authentication, authorization, authz; author, authors and authoring are not
    security = [
        f
        for f in code
        if f in SENSITIVE_FILES
        or path_words(f) & SENSITIVE_WORDS
        or any(re.match(r"auth(?!or(s|ing)?$)", w) for w in path_words(f))
    ]
    if not security and SENSITIVE_CODE.search(added):
        security = ["conteúdo do diff"]
    return dict(security=security[:3], ui=[f for f in code if UI_FILE.search(f)][:3])


def added_text(root, base, files):
    """Added lines of the code files in the diff, plus the content of new untracked ones."""
    diff = git(root, "diff", base or "HEAD").stdout
    lines, keep, seen = [], False, set()
    for line in diff.splitlines():
        if line.startswith("+++ "):
            name = line[6:] if line.startswith("+++ b/") else ""
            seen.add(name)
            keep = name in files
        elif keep and line.startswith("+"):
            lines.append(line[1:])
    for name in set(files) - seen:
        try:
            lines.append((Path(root) / name).read_text(encoding="utf-8", errors="replace")[:100_000])
        except OSError:
            pass  # deleted, or not a file
    return "\n".join(lines)


def diff_triggers(root, base=None):
    """The conditional reviewers the current diff calls; None without git."""
    from .routing import changed_files

    try:
        files = changed_files(root, base)
    except AifwError:
        return None
    code = [f for f in files if not DOC_FILE.search(f)]
    return review_triggers(code, added_text(root, base, code) if code else "")


def review_extras(complexity, level, triggers):
    """Context for the conditional reviewers on top of the class's cascade; security and adversary together in round 1, then tester, qa (ADR-0069, ADR-0073)."""
    sensitive, ui = (triggers or {}).get("security") or [], (triggers or {}).get("ui") or []
    rule = review_rule(complexity, level)
    adversary = "aifw-adversary" in rule
    notes, order = [], ["aifw-adversary"] * adversary + ["aifw-qa"] * ("aifw-qa" in rule)
    if level == "CRITICAL" or sensitive:
        why = "nível CRITICAL" if level == "CRITICAL" else "diff em código sensível: " + ", ".join(sensitive)
        parallel = ", na rodada 1, em paralelo com o `aifw-adversary`" if adversary else ""
        notes.append(f"`aifw-security` revisa a segurança do código, back e front{parallel} ({why})")
        order.insert(0, "aifw-security")  # same round as the adversary: listed first, runs in parallel
    if ui:
        notes.append(
            "`aifw-tester` sobe o app e testa as telas, depois do security e do adversário e antes do `aifw-qa`, "
            f"os que rodarem (UI no diff: {', '.join(ui)})"
        )
        order.insert(len(order) - ("aifw-qa" in order), "aifw-tester")
    if not notes:
        return ""
    rounds = (
        " Rodada 1 em paralelo: security e adversary; depois: tester, qa."
        if adversary and order[0] == "aifw-security"
        else ""
    )
    return (
        "Revisores por gatilho: "
        + "; ".join(notes)
        + "."
        + rounds
        + " Revisores desta mudança: "
        + ", ".join(order)
        + " (só os que a cascata e os gatilhos pedem)."
    )


def settings(root):
    spec = read_yaml(Path(root) / "aifw.yaml")["spec"]
    config = spec.get("assessment") or {}
    return dict(
        mode=config.get("mode", "off"),
        model=config.get("model", DEFAULT_MODEL),
        features=config.get("features", ["tasks"]),
        allowlist=spec.get("externalAllowlist", []),
        classification=spec.get("dataClassification", "internal"),
    )


def enabled(root, feature):
    """The project turned this shadow assessment on; outputs stay unchanged otherwise."""
    if not (Path(root) / "aifw.yaml").is_file():
        return False
    config = settings(root)
    return config["mode"] == "shadow" and feature in config["features"]


def blocker(config, feature="tasks"):
    """Why this feature must not call the API, or None."""
    if config["mode"] != "shadow":
        return "assessment is off: set spec.assessment.mode to shadow in aifw.yaml"
    if feature not in config["features"]:
        return f"the {feature} assessment is not in spec.assessment.features"
    if "openrouter" not in config["allowlist"]:
        return "openrouter is not in spec.externalAllowlist; the text would leave the machine"
    if config["classification"] in {"confidential", "restricted"}:
        return f"{config['classification']} projects never send text to an external model"
    if not os.environ.get("OPENROUTER_API_KEY"):
        return "OPENROUTER_API_KEY is not set"
    return None


def decide(model, state, questions):
    """Questions about one state; returns the answers and the cost. Raises AifwError when the service fails.

    The one place text leaves the machine: it is redacted here. A permanent error (4xx but 429) is not
    repeated; a passing one is retried once, so a request waits at most 4 + 1 + 4 = 9 s.
    """
    from .context import redact

    body = json.dumps(dict(model=model, state=redact(state), questions=questions)).encode()
    request = urllib.request.Request(
        URL,
        data=body,
        headers={
            "Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"],
            "Content-Type": "application/json",
        },
    )
    for attempt in range(2):
        try:
            # shortcut: timeout bounds each socket wait, not a reply that trickles in; enough for a hung service
            with urllib.request.urlopen(request, timeout=4) as response:
                data = json.load(response)
            return data["answers"], data.get("usage", {}).get("cost", 0)
        except (urllib.error.URLError, OSError, ValueError, KeyError) as error:
            permanent = (
                isinstance(error, urllib.error.HTTPError) and 400 <= error.code < 500 and error.code != 429
            )
            if attempt == 1 or permanent:
                raise AifwError("NOT_READY", f"Decision model unavailable: {error}") from error
            time.sleep(1)


def ask(model, state, key):
    """One task question; separate requests keep the questions from influencing each other."""
    answers, cost = decide(model, state, {key: QUESTIONS[key]})
    return answers[key], cost


def most_likely(answer, names):
    probabilities = list(answer["probabilities"].values())
    return names[max(range(len(names)), key=lambda i: probabilities[i])]


def path_for(risk, importance, complexity):
    """The execution path: complexity (L1-L3) and level (FAST, SAFE, CRITICAL, from the risk); importance is only logged."""
    return f"{COMPLEXITY_LEVEL.get(complexity, 'L3')}-{RISK_LEVEL[risk]}"


def diff_floor(root, base=None):
    """The risk level verifiable facts in the diff already imply; None without git."""
    from .routing import classify_change, derive_signals

    try:
        derived = derive_signals(root, base)
    except AifwError:
        return None, []
    return classify_change(derived["signals"])["level"], derived["reasons"]


def assess(root, task, use_diff=False, base=None, call=ask, source="manual"):
    require(isinstance(task, str) and task.strip(), "Describe the task with --task.")
    config = settings(root)
    reason = blocker(config)
    if reason:
        return dict(status="unavailable", reason=reason, recorded=False)
    with ThreadPoolExecutor(3) as pool:
        results = dict(zip(QUESTIONS, pool.map(lambda key: call(config["model"], task, key), QUESTIONS)))
    risk = results["risk"][0]
    importance = results["importance"][0]
    complexity = results["complexity"][0]
    floor, floor_reasons = diff_floor(root, base) if use_diff else (None, [])
    model_risk = risk["choice"]
    final_risk = max(model_risk, floor or "L0", key=LEVELS.index)
    record = dict(
        at=now(),
        model=config["model"],
        task=task.strip(),
        source=source,
        risk=dict(value=model_risk, confidence=round(risk.get("confidence", 0), 3)),
        importance=dict(value=most_likely(importance, IMPORTANCE), level=round(importance["score"], 2)),
        complexity=dict(value=most_likely(complexity, COMPLEXITY), level=round(complexity["score"], 2)),
        floor=dict(level=floor, reasons=floor_reasons),
        finalRisk=final_risk,
        cost=round(sum(cost for _, cost in results.values()), 8),
        mode="active",
    )
    if use_diff and (triggers := diff_triggers(root, base)) is not None:
        record["triggers"] = triggers
    record["path"] = path_for(final_risk, record["importance"]["value"], record["complexity"]["value"])
    return dict(status="recorded", recorded=True, **store(root, "tasks", record))


def active(root, feature="tasks"):
    """The tasks assessor hands each request its path whenever the feature is on (ADR-0037)."""
    try:
        return feature == "tasks" and enabled(root, feature)
    except (OSError, KeyError, TypeError, AifwError):
        return False


def path_context(result):
    """What the agent reads with the request in active mode."""
    if result.get("status") != "recorded":
        return f"AIFW: avaliador de tarefas indisponível ({result.get('reason')}); siga a classificação de sempre."
    path, final, risk = result["path"], result["finalRisk"], result["risk"]["value"]
    complexity, level = split_path(path)
    raised = ", elevado pelo diff" if final != risk else ""
    parts = [
        f"AIFW, avaliador de tarefas (modo ativo): {complexity} {level}. "
        f"Complexidade {complexity} ({result['complexity']['value']}), "
        f"nível {level} (risco {RISK_WORD[final]}, {final}{raised}), importância {result['importance']['value']}. "
        f"{PATH_RULE[path]}."
    ]
    if extras := review_extras(complexity, level, result.get("triggers")):
        parts.append(extras)
    if complexity == "L3" and level == "SAFE":
        parts.append(LIGHT_REVIEW)
    if level == "CRITICAL":
        parts.append(
            f"Risco {RISK_WORD[final]}: apresente o plano e peça a aprovação no chat "
            "(aifw spec request-approval), com spec e ADR."
        )
    parts.append(
        "O agente principal só orquestra e planeja: delegue pelo nome do subagente. "
        "Subir de modelo é permitido, descer nunca."
    )
    return " ".join(parts)


def higher_path(old, new):
    """Each axis keeps its higher value: complexity L1 < L2 < L3, level FAST < SAFE < CRITICAL (D1)."""
    (c1, l1), (c2, l2) = split_path(old), split_path(new)
    return f"{max(c1, c2, key=COMPLEXITY_LEVELS.index)}-{max(l1, l2, key=RISK_LEVELS.index)}"


def kept_context(path, new=None):
    """The session's verdict, kept when a later message comes out lower or the assessor fails (D1)."""
    complexity, level = split_path(path)
    got = f"saiu {' '.join(split_path(new))}" if new else "não foi avaliada"
    text = (
        f"AIFW: o veredito desta sessão continua {complexity} {level} (esta mensagem {got}): dentro da sessão "
        f"ele só sobe, e só `aifw change assess` o substitui. {PATH_RULE[path]}."
    )
    if level == "CRITICAL":
        text += " Apresente o plano e peça a aprovação no chat (aifw spec request-approval), com spec e ADR."
    return text


def fingerprint(attempt):
    """Same normalization as impasse.record_attempt, kept here so this module never changes the hook's imports."""
    text = "\n".join(" ".join(attempt[k].lower().split()) for k in ("hypothesis", "intervention"))
    return sha256(text.encode()).hexdigest()


def attempt_text(attempt):
    return f"Hipótese: {attempt['hypothesis']}\nIntervenção: {attempt['intervention']}"


def pair_state(earlier, attempt):
    return f"Tentativa anterior:\n{attempt_text(earlier)}\n\nNova tentativa:\n{attempt_text(attempt)}"


def answer_state(field, answer):
    from .intake import PROMPTS

    return f"Pergunta: {PROMPTS[field]}\nResposta: {answer}"


def compare_attempt(root, case, attempt, call=None):
    """Shadow check: how likely the new attempt repeats each earlier one. Never changes the case."""
    call = call or decide
    config = settings(root)
    reason = blocker(config, "impasse")
    previous = case["attempts"]
    if reason or not previous:
        return dict(status="unavailable" if reason else "nothing-to-compare", reason=reason, recorded=False)

    def same(earlier):
        answers, cost = call(config["model"], pair_state(earlier, attempt), {"same": SAME_ATTEMPT})
        return answers["same"]["noul"], cost

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(same, previous))
    comparisons = [
        dict(attempt=earlier["id"], probability=round(p, 3)) for earlier, (p, _) in zip(previous, results)
    ]
    top = max(c["probability"] for c in comparisons)
    record = dict(
        at=now(),
        model=config["model"],
        case=case["id"],
        attempt=dict(hypothesis=attempt["hypothesis"], intervention=attempt["intervention"]),
        comparisons=comparisons,
        maxProbability=top,
        wouldRepeat=top >= REPEAT_THRESHOLD,
        exactRepeat=fingerprint(attempt) in case["attemptFingerprints"],
        cost=round(sum(cost for _, cost in results), 8),
    )
    return dict(status="recorded", mode="shadow", recorded=True, **store(root, "impasse", record))


def charter_answer(charter, field):
    value = charter
    for key in field.split("."):
        value = value.get(key) if isinstance(value, dict) else None
    if isinstance(value, list):
        return "; ".join(str(v) for v in value)
    return str(value or "").strip()


def review_intake(root, charter, call=None):
    """Shadow check of `intake status`: Charter answers too vague to guide decisions. Never blocks.

    The result is cached by the Charter's content, so the model runs only when the Charter changes.
    """
    from .intake import PROMPTS

    call = call or decide
    config = settings(root)
    reason = blocker(config, "intake")
    if reason:
        return dict(status="unavailable", reason=reason, recorded=False)
    content = digest({k: v for k, v in charter.items() if k not in {"approval", "state"}})
    previous = next(
        (e for e in reversed(read_lines(Path(root) / LOGS["intake"][0])) if e["charter"] == content), None
    )
    if previous:
        return dict(status="cached", mode="shadow", recorded=False, **previous)
    fields = [f for f in INTAKE_FIELDS if charter_answer(charter, f)]

    def judge(field):
        state = answer_state(field, charter_answer(charter, field))
        answers, cost = call(config["model"], state, {"specific": SPECIFIC_ANSWER})
        return most_likely(answers["specific"], SPECIFICITY), cost

    with ThreadPoolExecutor(5) as pool:
        results = list(pool.map(judge, fields))
    levels = {field: level for field, (level, _) in zip(fields, results)}
    record = dict(
        at=now(),
        model=config["model"],
        charter=content,
        levels=levels,
        weakAnswers=[
            dict(field=f, level=v, prompt=PROMPTS[f]) for f, v in levels.items() if v != "específica"
        ],
        cost=round(sum(cost for _, cost in results), 8),
    )
    return dict(status="recorded", mode="shadow", recorded=True, **store(root, "intake", record))


def trace_text(requirement, scenario):
    steps = "\n".join(
        f"{label}: {'; '.join(scenario.get(key, []))}"
        for label, key in (("Dado", "given"), ("Quando", "when"), ("Então", "then"))
    )
    return (
        f"Requisito ({requirement.get('strength', 'MUST')}): {requirement['statement']}\n\nCenário:\n{steps}"
    )


def review_traces(root, change_id, call=None):
    """Shadow check of `spec analyze`: requirement and scenario pairs where the scenario may not verify it.

    Cached by the text of the pairs, so the model runs again only when the spec changes.
    """
    from .specs import load_artifacts

    call = call or decide
    config = settings(root)
    reason = blocker(config, "traceability")
    if reason:
        return dict(status="unavailable", reason=reason, recorded=False)
    _, deltas, _, _ = load_artifacts(root, change_id)
    pairs = [
        (requirement, scenario)
        for delta in deltas
        for requirement in delta["operations"]["added"] + delta["operations"]["modified"]
        for scenario in requirement["scenarios"]
    ]
    content = digest([trace_text(r, s) for r, s in pairs])
    log = read_lines(Path(root) / LOGS["traceability"][0])
    previous = next((e for e in reversed(log) if e["change"] == change_id and e["specs"] == content), None)
    if previous:
        return dict(status="cached", mode="shadow", recorded=False, **previous)

    def covers(pair):
        answers, cost = call(config["model"], trace_text(*pair), {"covers": COVERS})
        return answers["covers"]["noul"], cost

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(covers, pairs))
    checked = [
        dict(requirement=r["id"], scenario=s["id"], probability=round(p, 3))
        for (r, s), (p, _) in zip(pairs, results)
    ]
    record = dict(
        at=now(),
        model=config["model"],
        change=change_id,
        specs=content,
        pairs=checked,
        weakTraces=[c for c in checked if c["probability"] < WEAK_TRACE_THRESHOLD],
        cost=round(sum(cost for _, cost in results), 8),
    )
    return dict(status="recorded", mode="shadow", recorded=True, **store(root, "traceability", record))


def store(root, feature, record):
    log = Path(root) / LOGS[feature][0]
    # The highest id, not the line count: a skipped bad line must not repeat an id.
    record["id"] = max((e.get("id", 0) for e in read_lines(log)), default=0) + 1
    append(log, record)
    return record


def suggestion(feature, entry):
    """What the model suggested for this entry, in the vocabulary of its verdicts."""
    if feature == "tasks":
        return entry["path"]
    if feature in {"intake", "traceability"}:
        return "right"
    return "repeat" if entry["wouldRepeat"] else "distinct"


def record_verdicts(root, ids, by, value=None, note="", feature="tasks"):
    """The person's view on recorded assessments: agree with the suggestion, or name the right answer."""
    require(feature in FEATURES, f"--feature must be one of {', '.join(FEATURES)}.")
    log, verdicts = LOGS[feature]
    entries = {e["id"]: e for e in read_lines(Path(root) / log)}
    missing = sorted(set(ids) - set(entries))
    require(not missing, f"No recorded {feature} assessment with id {missing}.", "NOT_READY")
    choices = VALUES[feature]
    require(value is None or value in choices, f"The answer must be one of {', '.join(choices)}.")
    written = []
    for assessment_id in ids:
        verdict = dict(
            id=assessment_id,
            value=value or suggestion(feature, entries[assessment_id]),
            by=by,
            at=now(),
            note=note,
        )
        append(Path(root) / verdicts, verdict)
        written.append(verdict)
    return dict(status="recorded", feature=feature, verdicts=written)


def report(root, feature="tasks"):
    """Every assessment with the person's latest verdict, and whether the activation criteria hold."""
    require(feature in FEATURES, f"--feature must be one of {', '.join(FEATURES)}.")
    log, verdict_log = LOGS[feature]
    # Automatic messages recorded before the hook ignored them are not requests; ids stay as recorded.
    entries = [
        e
        for e in read_lines(Path(root) / log)
        if feature != "tasks" or e.get("source") != "prompt" or is_request(e.get("task", ""))
    ]
    verdicts = {v["id"]: v for v in read_lines(Path(root) / verdict_log)}
    rows = [dict(e, suggestion=suggestion(feature, e), verdict=verdicts.get(e["id"])) for e in entries]
    judged = [r for r in rows if r["verdict"]]
    agreed = [r for r in judged if r["verdict"]["value"] == r["suggestion"]]
    # O veredito da pessoa é de caminho; só a complexidade L3 rebaixada conta, o risco tem o piso do diff.
    demoted = [
        r
        for r in judged
        if r["verdict"]["value"] in PATHS
        and r["suggestion"] in PATHS
        and split_path(r["verdict"]["value"])[0] == "L3"
        and split_path(r["suggestion"])[0] != "L3"
    ]
    agreement = len(agreed) / len(judged) if judged else 0
    ready = len(judged) >= ACTIVATION["requests"] and agreement >= ACTIVATION["agreement"] and not demoted
    return dict(
        feature=feature,
        questions=SHAPES[feature]["questions"],
        rule=SHAPES[feature]["rule"],
        rows=rows,
        summary=dict(
            assessments=len(rows),
            judged=len(judged),
            agreement=round(agreement, 3),
            criticalDemoted=[r["id"] for r in demoted],
            cost=round(sum(r.get("cost", 0) for r in rows), 6),
            criteria=dict(ACTIVATION, criticalDemoted=0),
            criteriaMet=ready,
            active=active(root, feature),
        ),
    )


def cell(text, size=90):
    return text.replace("|", "/").replace("\n", " ")[:size]


def render_report(value):
    """The report as Markdown, in the same shape as the manual review."""
    s, feature = value["summary"], value["feature"]
    shape = SHAPES[feature]
    title = shape["title"]
    lines = [
        f"# {title}: relatório da sombra",
        "",
        f"- Avaliações: {s['assessments']} (meta: {s['criteria']['requests']})",
        f"- Com seu veredito: {s['judged']}",
        f"- Concordância: {s['agreement']:.0%} (meta: {s['criteria']['agreement']:.0%})",
    ]
    if feature == "tasks":
        lines.append(
            f"- Complexidade L3 rebaixada: {len(s['criticalDemoted'])} {s['criticalDemoted'] or ''}".rstrip()
        )
    lines += [
        f"- Critério de ativação atingido: {'sim' if s['criteriaMet'] else 'não'}",
        f"- Modo ativo: {'sim' if s.get('active') else 'não'}",
        f"- Custo total: US$ {s['cost']:.6f}",
        "",
        "## Perguntas",
        "",
    ]
    for question in value["questions"].values():
        options = question["criteria"]
        items = options.items() if isinstance(options, dict) else (o.split(": ", 1) for o in options)
        lines.append(f"**{question['instructions']}**")
        lines += [f"- {name}: {text}" for name, text in items]
        lines.append("")
    lines += ["## Regra", ""]
    lines += [f"- {name}: {text}" for name, text in value["rule"].items()]
    lines += ["", "## Avaliações", ""]
    lines += ["| " + " | ".join(shape["columns"]) + " |", "|" + " --- |" * len(shape["columns"])]
    for r in value["rows"]:
        verdict = r["verdict"]
        mark = (
            "" if not verdict else ("concorda" if verdict["value"] == r["suggestion"] else verdict["value"])
        )
        lines.append("| " + " | ".join([*shape["row"](r), mark or "pendente"]) + " |")
    example = shape["example"]
    lines += [
        "",
        f"Para registrar: `aifw assess verdict --feature {feature} --id 1,2,3 --agree --by human:<nome>` "
        f"ou `aifw assess verdict --feature {feature} --id 4 {example} --by human:<nome>`, no seu terminal.",
    ]
    return "\n".join(lines) + "\n"


# How each feature appears in the report: questions, rule, table columns and one row per assessment.
SHAPES = {
    "tasks": dict(
        title="Avaliador de tarefas",
        questions=QUESTIONS,
        rule=PATH_RULE,
        columns=["#", "Pedido", "Risco (confiança)", "Piso do diff", "Importância", "Complexidade", "Caminho"]
        + ["Seu veredito"],
        row=lambda r: [
            str(r["id"]),
            cell(r["task"]),
            f"{r['risk']['value']} ({r['risk']['confidence']:.0%})",
            r["floor"]["level"] or "—",
            r["importance"]["value"],
            r["complexity"]["value"],
            r["path"],
        ],
        example="--value L2-SAFE",
    ),
    "impasse": dict(
        title="Impasse: tentativa repetida",
        questions={"same": SAME_ATTEMPT},
        rule={"repeat": f"probabilidade de {REPEAT_THRESHOLD} ou mais"},
        columns=[
            "#",
            "Caso",
            "Nova tentativa",
            "Mais parecida",
            "Probabilidade",
            "Sugestão",
            "Texto idêntico",
        ]
        + ["Seu veredito"],
        row=lambda r: [
            str(r["id"]),
            r["case"],
            cell(attempt_text(r["attempt"]), 120),
            max(r["comparisons"], key=lambda c: c["probability"])["attempt"],
            f"{r['maxProbability']:.0%}",
            r["suggestion"],
            "sim" if r["exactRepeat"] else "não",
        ],
        example="--value distinct",
    ),
    "intake": dict(
        title="Intake: respostas do Charter",
        questions={"specific": SPECIFIC_ANSWER},
        rule={
            "fraca": "resposta avaliada como vaga ou parcial; vira pergunta da entrevista, sem bloquear a aprovação",
            "right": "seu veredito quando as respostas marcadas como fracas (e só elas) estão certas",
            "wrong": "seu veredito quando o modelo marcou uma resposta boa como fraca, ou deixou passar uma fraca",
        },
        columns=["#", "Charter", "Avaliação por campo", "Respostas fracas", "Seu veredito"],
        row=lambda r: [
            str(r["id"]),
            r["charter"][:12],
            ", ".join(f"{f}: {v}" for f, v in r["levels"].items()) or "—",
            ", ".join(w["field"] for w in r["weakAnswers"]) or "nenhuma",
        ],
        example="--value wrong",
    ),
    "traceability": dict(
        title="Rastreabilidade da spec",
        questions={"covers": COVERS},
        rule={
            "fraco": f"par requisito e cenário com probabilidade abaixo de {WEAK_TRACE_THRESHOLD}; aviso, nunca bloqueio",
            "right": "seu veredito quando os pares marcados como fracos, e só eles, estão certos",
            "wrong": "seu veredito quando o modelo marcou um par bom como fraco, ou deixou passar um fraco",
        },
        columns=["#", "Mudança", "Pares avaliados", "Pares fracos", "Seu veredito"],
        row=lambda r: [
            str(r["id"]),
            r["change"],
            str(len(r["pairs"])),
            ", ".join(
                f"{w['requirement']} → {w['scenario']} ({w['probability']:.0%})" for w in r["weakTraces"]
            )
            or "nenhum",
        ],
        example="--value wrong",
    ),
}


def pending_notices(root):
    """Session-start reminders for features that reached the shadow goal with verdicts still missing."""
    try:
        config = settings(root)
    except (OSError, KeyError, TypeError):
        return []
    if config["mode"] != "shadow":
        return []
    notices = []
    # The tasks assessor is always active (ADR-0037); verdicts on it are optional quality tracking.
    for feature in (f for f in FEATURES if f in config["features"] and f != "tasks"):
        summary = report(root, feature)["summary"]
        if summary["assessments"] >= ACTIVATION["requests"] and summary["judged"] < summary["assessments"]:
            notices.append(
                f"{feature} assessor: {summary['assessments']} shadow assessments recorded. Run "
                f"`aifw assess report --feature {feature}` and show it to the person so they can record verdicts."
            )
    return notices
