from aifw import impasse
from aifw.common import read_yaml, write_yaml

NUMBER_LIKE = ["12e4567", "08", "0o17", "1e5"]


def test_text_that_reads_as_a_number_comes_back_as_text(tmp_path):
    file = tmp_path / "x.yaml"
    write_yaml(file, NUMBER_LIKE)
    assert read_yaml(file) == NUMBER_LIKE


def test_ordinary_values_keep_their_current_output(tmp_path):
    file = tmp_path / "x.yaml"
    value = dict(at="2026-12-19T16:42:32Z", day="2026-12-19", on=True, n=3, f=1.5, text="hello", yes="yes")
    write_yaml(file, value)
    assert file.read_text(encoding="utf-8") == (
        "at: '2026-12-19T16:42:32Z'\nday: '2026-12-19'\n'on': true\nn: 3\nf: 1.5\ntext: hello\n'yes': 'yes'\n"
    )
    assert read_yaml(file) == value


def test_impasse_case_with_a_numeric_looking_commit_stays_readable(tmp_path):
    case = impasse.create_impasse_case("impasse:hash", "L1")
    attempt = dict(
        id="a1",
        hypothesis="Cache stale",
        intervention="Clear cache",
        evidence=["12e4567"],
        outcome="failure",
        occurredAt="2026-12-19T16:42:32Z",
    )
    impasse.save_case(tmp_path, impasse.record_attempt(case, attempt))
    assert impasse.load_case(tmp_path, "hash")["attempts"][0]["evidence"] == ["12e4567"]
    assert [c["id"] for c in impasse.load_cases(tmp_path)] == ["impasse:hash"]
