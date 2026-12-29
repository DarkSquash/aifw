"""`#` no meio da palavra, hosts.yml do gh, GraphQL fora do comando e `-h` depois de alias (PRAC-39, ADR-0084)."""

import pytest

from aifw import impasse
from aifw.common import write_yaml
from aifw.hook_control import writing_text
from aifw.hook_session import reference_steps
from aifw.shell import analyze, readings, segments
from test_gh_writes import project
from test_structure_leftovers import decision

ASK = (
    # SCN-HOOK-HASH-IN-WORD
    "echo a#b && gh pr merge 1",
    "curl https://example.com/x#frag -d y",
    "curl -# -d x https://example.com",
    "gh discussion comment https://github.com/o/r/discussions/1#c-2 --delete",
    "echo 'a'#b; gh pr merge 1",
    "echo ${f#a/}; gh pr merge 1",
    # SCN-HOOK-GRAPHQL-FILE
    "gh api graphql -F query=@m.graphql",
    "gh api graphql --field=query=@m.graphql",
    "gh api graphql -Fquery=@m.graphql",
    "gh api graphql --input m.json",
    "gh api graphql --input=m.json",
    'gh api graphql -f query="$(cat m.graphql)"',
    'gh api graphql -f query="$Q"',
    "gh api graphql -f query='mutation { x }'",
    # SCN-HOOK-GH-HELP
    "gh land -h",
    "gh land --help",
    # SCN-HOOK-HASH-IN-WORD, glued to something the reader splits
    "echo $(date)#b && gh pr merge 1",
    "echo `date`#b && gh pr merge 1",
    "echo $((1+2))#b && gh pr merge 1",
    "cd ~/C\\ #/x && gh pr merge 1",
    "curl https://example.com/$(cat id)#frag -d y",
    "gh discussion comment $(cat url.txt)#c-2 --delete",
    # SCN-HOOK-GRAPHQL-FILE, query not written in the command
    'gh api graphql -f "$Q"',
    "gh api graphql $ARGS",
    'gh api graphql "${args[@]}"',
    'gh api graphql -F owner=o "${QUERY_ARGS[@]}"',
    'gh api graphql -f "$(cat q.txt)"',
    "gh api graphql -f query='# busca\n'$Q",
    "gh api graphql -f query='fragment F on User { login } '$Q",
    "gh api graphql",
    "gh api graphql -X GET",
    # a closing that does not match what the escaped quote opened
    'gh api graphql -f query="{ a(x:\\"b c\\") } $Q"',
)
RUN = (
    # SCN-HOOK-HASH-COMMENT
    "ls # gh pr merge 1",
    "ls;# gh pr merge 1",
    "ls # don't",
    # SCN-HOOK-GRAPHQL-INLINE
    "gh api graphql -f query='query { viewer { login } }'",
    "gh api graphql -f query='{ viewer { login } }'",
    "gh api graphql -f query='query($o:String!){ repository(owner:$o,name:\"r\"){ id } }' -F o=x",
    "gh api graphql -f query='fragment F on User { login }'",
    # SCN-HOOK-GH-HELP
    "gh --help",
    "gh ext list --help",
    # SCN-HOOK-GH-HOSTS
    "cat inventory/hosts.yml",
    # SCN-HOOK-GRAPHQL-INLINE: strings, escaped quotes with spaces and directives
    "gh api graphql -f 'query=query { search(query:\"fix #12\", type:ISSUE) { issueCount } }'",
    "gh api graphql -f 'query=query {\nsearch(query:\"fix #12\", type:ISSUE) { issueCount }\n}'",
    'gh api graphql -f "query=query { search(query:\\"is:pr is:open\\", type:ISSUE) { issueCount } }"',
    "gh api graphql -f 'query=query Q @cached { viewer { login } }'",
    "gh api graphql -f 'query=query ($x: Boolean!) { viewer { login @include(if: $x) } }' -F x=true",
    "cat cli/hosts.yml",
    "gh copilot --help",
    "gh environment --help",
    "gh api graphql -f 'query=query($o:String!){ repository(owner:$o,name:\"r\"){ id } }' -F o=x",
    "gh api graphql -f 'query=query A { viewer { login } } fragment F on User { login } query B { viewer { id } }'",
    "gh api graphql -f 'query=query {\n  # busca\n  viewer { login } # fim\n}'",
    'gh api graphql -f query="query { repository(owner:\\"$O\\", name:\\"r\\") { id } }"',
)
DENY = (
    # SCN-HOOK-GH-HOSTS
    "cat ~/.config/gh/hosts.yml",
    'cat "$APPDATA/GitHub CLI/hosts.yml"',
    "cat packages/gh/hosts.yml",
    "cat ~/AppData/Roaming/GitHub\\ CLI/hosts.yml",
)


@pytest.mark.parametrize("command", ASK)
def test_gaps_ask(tmp_path, command):
    project(tmp_path, writes="human-approval")
    expected = "ask" if command.startswith("curl") else "deny"
    assert decision(tmp_path, "Bash", command=command) == expected


@pytest.mark.parametrize("command", RUN)
def test_gaps_run(tmp_path, command):
    project(tmp_path)
    assert decision(tmp_path, "Bash", command=command) is None


@pytest.mark.parametrize("command", DENY)
def test_hosts_yml_is_denied(tmp_path, command):
    project(tmp_path)
    assert decision(tmp_path, "Bash", command=command) == "deny"


# SCN-HOOK-GH-HOSTS
def test_read_tool_on_hosts_yml_is_denied(tmp_path):
    project(tmp_path)
    assert decision(tmp_path, "Read", file_path="~/.config/gh/hosts.yml") == "deny"


POWERSHELL = (
    "Write-Output \"ok\"# don't\ngh pr merge 1\n# it's",
    "$x = $y# don't\ngh pr merge 1\n# it's",
)


# SCN-HOOK-HASH-IN-WORD
@pytest.mark.parametrize("command", POWERSHELL)
def test_powershell_comment_glued_to_a_word_still_shows_the_merge(tmp_path, command):
    project(tmp_path)
    assert decision(tmp_path, "PowerShell", command=command) == "deny"
    assert decision(tmp_path, "Bash", command=command) == "deny"


# SCN-HOOK-HASH-IN-WORD
@pytest.mark.parametrize(
    "command",
    ("echo PR#1 it\\'s ok\ngh pr merge 1\necho it\\'s done", "echo a#b it\\'s\ngh pr merge 1\necho it\\'s"),
)
def test_unreadable_in_the_old_reading_stays_opaque(command):
    assert "opaque" in [r["kind"] for r in analyze(command)["requests"]]


# SCN-HOOK-HASH-IN-WORD
def test_both_readings_are_kept():
    assert len(readings("echo a#b")) == 2
    assert len(readings("echo ab")) == 1
    assert segments("echo a#b") != segments("echo a#b", True)


# SCN-HOOK-HASH-IN-WORD
def test_writing_text_sees_a_control_file_written_on_the_swallowed_line():
    command = "Write-Output \"ok\"# don't\nSet-Content .aifw/permissions.yaml x\n# it's"
    assert ".aifw/permissions.yaml" in writing_text(command)


@pytest.fixture
def old_reading(monkeypatch):
    """What the main branch saw: `#` a comment anywhere, and nothing else."""
    from aifw import hook_control, shell

    old = lambda command: [shell.segments(command, True)]  # noqa: E731
    monkeypatch.setattr(shell, "readings", old)
    monkeypatch.setattr(hook_control, "readings", old)


def kinds(command):
    return {r["kind"] for r in analyze(command, ["github"])["requests"]}


# SCN-HOOK-HASH-IN-WORD
def test_the_old_reading_really_differs(old_reading):
    assert "git-remote" not in kinds("echo a#b && gh pr merge 1")


# SCN-HOOK-HASH-IN-WORD
def test_the_new_reading_sees_the_merge():
    assert "git-remote" in kinds("echo a#b && gh pr merge 1")


# SCN-HOOK-HASH-IN-WORD
@pytest.mark.parametrize("command", ASK[:6] + POWERSHELL + tuple(RUN[:3]))
def test_every_request_of_the_old_reading_is_still_made(command, monkeypatch):
    new = kinds(command)
    from aifw import shell

    monkeypatch.setattr(shell, "readings", lambda c: [shell.segments(c, True)])
    assert kinds(command) <= new


OLD_SHAPES = (
    "echo PR#1 it\\'s ok\n{step}\necho it\\'s done",
    "Write-Output \"ok\"# don't\n{step}\n# it's",
)


# SCN-HOOK-HASH-IN-WORD
@pytest.mark.parametrize("shape", OLD_SHAPES)
@pytest.mark.parametrize(
    ("step", "name"), (("aifw spec archive x", "mudancas.md"), ("gh pr create --title t", "multica.md"))
)
def test_reference_steps_see_both_readings(shape, step, name):
    assert reference_steps(shape.format(step=step)) == [name]


# SCN-HOOK-HASH-IN-WORD
@pytest.mark.parametrize("state", ("SUSPECTED", "OPEN"))
@pytest.mark.parametrize("command", ('Write-Output "ok"# don\'t\nrm -rf build',))
def test_a_frozen_impasse_still_denies_the_destructive_write(tmp_path, state, command):
    project(tmp_path)
    case = impasse.create_impasse_case("impasse:x", "L3")
    for n in range(1 if state == "SUSPECTED" else 5):
        attempt = dict(
            id=f"a{n}", hypothesis=f"c{n}", intervention=f"f{n}", evidence=["l"],
            outcome="inconclusive", occurredAt="2026-12-19T16:42:32Z",
        )  # fmt: skip
        case = impasse.record_attempt(case, attempt)
    assert case["state"] == state
    (tmp_path / ".aifw/impasses").mkdir(parents=True, exist_ok=True)
    write_yaml(tmp_path / ".aifw/impasses/x.yaml", case)
    assert decision(tmp_path, "Bash", command=command) == "deny"


# SCN-HOOK-HASH-IN-WORD
def test_outside_an_impasse_the_decision_is_the_old_one(tmp_path, monkeypatch):
    project(tmp_path)
    commands = ('Write-Output "ok"# don\'t\nrm -rf build', "rm -rf build", "ls # x")
    now = [decision(tmp_path, "Bash", command=c) for c in commands]
    from aifw import hook_control, shell

    old = lambda command: [shell.segments(command, True)]  # noqa: E731
    monkeypatch.setattr(shell, "readings", old)
    monkeypatch.setattr(hook_control, "readings", old)
    assert now == [decision(tmp_path, "Bash", command=c) for c in commands]


# SCN-HOOK-HASH-IN-WORD
@pytest.mark.parametrize(
    "command",
    (
        "echo $(date)#b > .claude/settings.json",
        "echo $((1+2))#b > .claude/settings.json",
        "echo $(date)#b && echo x > .claude/settings.json",
    ),
)
def test_a_hash_glued_to_a_substitution_does_not_hide_a_control_file_write(tmp_path, command):
    project(tmp_path)
    assert decision(tmp_path, "Bash", command=command) == "deny"


# SCN-HOOK-HASH-IN-WORD
@pytest.mark.parametrize("command", ('Write-Output "ok"# ; npm test', "echo it\\'s #\nnpm test\necho it\\'s"))
def test_a_test_hidden_in_one_reading_is_no_verification(command):
    from aifw.shell import runs_tests

    assert not runs_tests(command)


# SCN-HOOK-HASH-IN-WORD
@pytest.mark.parametrize("command", ("python -m pytest -q", "pytest # nota"))
def test_plain_test_runs_still_count(command):
    from aifw.shell import runs_tests, verification_visible

    assert runs_tests(command) and verification_visible(command)


# SCN-HOOK-HASH-IN-WORD
def test_a_piped_test_stays_hidden_with_a_comment():
    from aifw.shell import runs_tests, verification_visible

    assert runs_tests("pytest x | tail -3 # nota") and not verification_visible("pytest x | tail -3 # nota")


# SCN-HOOK-HASH-IN-WORD
def test_the_session_log_does_not_record_a_verification_for_it(tmp_path):
    from aifw.hook_session import record

    project(tmp_path)
    payload = dict(session_id="s", tool_name="Bash", tool_input=dict(command='Write-Output "ok"# ; npm test'))
    assert not record(tmp_path, payload)["verification"]
