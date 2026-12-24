from collections.abc import Callable
lazy from pathlib import Path

import pytest

from ontofora_qms.cli import main

NEED = "# Need\n\nWanted.\n"
AGREED = "---\nbecause: {}\n---\n\n# {}\n\nStated.\n\n## Verification\n\nTry it.\n"
CHAIN = {
    "need-a": NEED,
    "risk-a": AGREED.format("need-a", "Risk"),
    "req-a": AGREED.format("[need-a, risk-a]", "Requirement"),
    "spec-a": AGREED.format("req-a", "Specification").replace("because", "tags: [api]\nbecause"),
}


UNTESTED = "no test that ran has a name that opens with `{id}:` or `test_{name}__`"
NO_TEST = f"docs/qms/spec-a.md: not covered: {UNTESTED.format(id='spec-a', name='spec_a')}"

type Run = Callable[..., tuple[int, str]]


@pytest.fixture
def run(
    project: Callable[[dict[str, str]], Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> Run:
    """Runs a command on a project with these documents, and tests of these names that passed."""

    def run(
        documents: dict[str, str], *arguments: str, passed: str = "", failed: str = ""
    ) -> tuple[int, str]:
        root = project(documents)
        monkeypatch.chdir(root)
        if passed or failed:
            good = f'<testcase name="{passed}"/>' if passed else ""
            bad = f'<testcase name="{failed}"><failure/></testcase>' if failed else ""
            (root / "tests.xml").write_text(f"<testsuite>{good}{bad}</testsuite>")
            arguments = (*arguments, "--results", "tests.xml")
        code = main(list(arguments))
        printed = capsys.readouterr()
        return code, printed.out + printed.err

    return run


def test_req_seen_at_once__each_document_under_what_it_is_there_for(run: Run) -> None:
    draft = {"dec-a": "---\nstatus: draft\n---\n# Decision\n\nStated.\n"}
    assert run(CHAIN | draft, "show", passed="req-a: x") == (
        0,
        (
            "need-a: Need\n"
            "  req-a: Requirement\n"
            f"    spec-a: Specification #api [{UNTESTED.format(id='spec-a', name='spec_a')}]\n"
            "  risk-a: Risk\n"
            "    req-a: Requirement (see above)\n"
            "dec-a: Decision (draft)\n"
        ),
    )


def test_req_seen_at_once__needs_that_are_there_for_each_other(run: Run) -> None:
    documents = {
        name: f"---\nbecause: {other}\n---\n{NEED}"
        for name, other in (("need-a", "need-b"), ("need-b", "need-a"))
    }
    assert run(documents, "show") == (
        0,
        "need-a: Need\n  need-b: Need\n    need-a: Need (see above)\n",
    )


def test_req_context_at_hand__a_document_with_what_surrounds_it(run: Run) -> None:
    assert run(CHAIN, "show", "req-a", passed="req-a: x", failed="spec-a: y") == (
        0,
        (
            "docs/qms/req-a.md\nreq-a: Requirement\n\n"
            "# Requirement\n\nStated.\n\n## Verification\n\nTry it.\n\n"
            "because need-a: Need\nWanted.\n\n"
            "because risk-a: Risk\nStated.\n\n"
            "there for it:\nspec-a: Specification #api [a test of it failed]\n"
            "automated test passed: req-a: x\n"
        ),
    )


@pytest.mark.parametrize(
    ("words", "code", "said"),
    [
        (["STATED", "#api"], 0, "spec-a: Specification #api\n"),
        (["wanted"], 0, "need-a: Need\n"),
        (["req-b"], 1, "no valid document has req-b\n"),
    ],
)
def test_words_find_documents(run: Run, words: list[str], code: int, said: str) -> None:
    assert run(CHAIN, "show", *words) == (code, said)


def person(*fields: str) -> dict[str, str]:
    head = "".join(f"{field}\n" for field in fields)
    sections = "## Steps\n\nTry.\n\n## Result\n\nSeen.\n"
    return {"test-a": f"---\nbecause: req-a\n{head}---\n# Test\n\nTried.\n\n{sections}"}


BOTH = "req-a, spec-a: x"
FAILED = "docs/qms/req-a.md: not covered: a test of it failed"
TO_DO = "docs/qms/req-a.md: not covered: a person still has to do a test of it"


@pytest.mark.parametrize(
    ("documents", "passed", "failed", "gaps"),
    [
        (CHAIN, BOTH, "", []),
        (CHAIN, "", BOTH, [FAILED, FAILED.replace("req", "spec")]),
        (CHAIN, BOTH, "req-a: y", [FAILED]),
        (CHAIN, "spec-a: x", "", [NO_TEST.replace("spec", "req")]),
        (CHAIN, "x", "", [NO_TEST.replace("spec", "req"), NO_TEST]),
        (CHAIN | person(), BOTH, "", [TO_DO]),
        (CHAIN | person(), "", "", [TO_DO]),
        (CHAIN | person("outcome: failed"), BOTH, "", [FAILED]),
        (CHAIN | person("outcome: failed", "status: draft"), BOTH, "", []),
        (
            {name: CHAIN[name] for name in ("need-a", "risk-a", "req-a")}
            | person("outcome: passed"),
            "x",
            "",
            [],
        ),
        (
            {"need-a": NEED, "req-a": "---\nstatus: draft\n---\n# Draft\n\nStated.\n"},
            "x",
            "",
            ["docs/qms/need-a.md: not covered: no requirement is there for it"],
        ),
    ],
)
def test_req_gaps_named__what_is_not_covered(
    run: Run, documents: dict[str, str], passed: str, failed: str, gaps: list[str]
) -> None:
    code, said = run(documents, "check", passed=passed, failed=failed)
    assert code == 0
    assert [line for line in said.splitlines() if "not covered: " in line and ".md" in line] == gaps


def test_req_gaps_named__a_skipped_test_shows_nothing(run: Run, tmp_path: Path) -> None:
    skipped = tmp_path / "skipped.xml"
    skipped.write_text(
        '<testsuite><testcase name="req-a, spec-a: x"><skipped/></testcase></testsuite>'
    )
    _, said = run(CHAIN, "check", "--results", str(skipped))
    assert said.endswith("0 faults, 2 not covered\n")


def test_req_context_at_hand__what_a_person_did_and_saw(run: Run) -> None:
    test = person("outcome: failed", "tags: [paper, slow]", "status: draft")
    assert (
        "\n\nthere for it:\nspec-a: Specification #api\ntest-a: Test (draft, failed) #paper #slow\n"
        in (run(CHAIN | test, "show", "req-a")[1])
    )


def test_req_context_at_hand__a_test_that_failed(run: Run) -> None:
    assert run(CHAIN, "show", "spec-a", failed="spec-a: y")[1].endswith(
        "\n\nthere for it:\nautomated test failed: spec-a: y\n"
    )


def test_help_explains_the_format(run: Run, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        run(CHAIN, "--help")
    said = capsys.readouterr().out
    assert said.startswith("usage: qms [-h]")
    assert "\n  need- Why does someone want this?\n" in said


def test_check_sums_up(run: Run) -> None:
    assert run(CHAIN, "check") == (
        0,
        (
            "4 valid documents, 0 of them drafts: 0 faults, 0 not covered\n"
            "Without --results, whether tests cover them is not checked.\n"
        ),
    )


def test_req_faults_located__a_test_that_cites_nothing_that_exists(run: Run) -> None:
    code, said = run(CHAIN, "check", passed="req-a, req-b, spec-a: x")
    assert code == 1
    assert said.splitlines()[0] == (
        "test `req-a, req-b, spec-a: x`: cites req-b, which does not exist"
    )


def test_show_says_that_there_are_faults(run: Run) -> None:
    assert run({"need-a": NEED, "need-b": "Words."}, "show") == (
        0,
        (
            "need-a: Need [no requirement is there for it]\n"
            "1 faults, which `qms check` names: what has one is not shown\n"
        ),
    )


def test_results_that_cannot_be_read_stop_it(run: Run) -> None:
    code, said = run(CHAIN, "check", "--results", "gone.xml")
    assert code == 2
    assert "gone.xml" in said
