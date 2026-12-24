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
            "    spec-a: Specification #api [no test cites it]\n"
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
    return {
        "test-a": f"---\nbecause: req-a\n{head}---\n# Test\n\nTried.\n\n## Steps\n\n## Result\n"
    }


BOTH = "req-a, spec-a: x"
FAILED = "docs/qms/req-a.md: not covered: a test of it failed"
TO_DO = "docs/qms/req-a.md: not covered: a person still has to do a test of it"


@pytest.mark.parametrize(
    ("documents", "passed", "failed", "gaps"),
    [
        (CHAIN, BOTH, "", []),
        (CHAIN, "", BOTH, [FAILED, FAILED.replace("req", "spec")]),
        (CHAIN, BOTH, "req-a: y", [FAILED]),
        (CHAIN, "spec-a: x", "", []),
        (CHAIN, "x", "", ["docs/qms/spec-a.md: not covered: no test cites it"]),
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
        "docs/qms:1: the test `req-a, req-b, spec-a: x` cites req-b, which does not exist"
    )


def test_show_says_that_there_are_faults(run: Run) -> None:
    assert run({"need-a": NEED, "need-b": "Words."}, "show") == (
        0,
        "need-a: Need [no requirement is there for it]\n1 faults: `qms check` names them\n",
    )


def test_results_that_cannot_be_read_stop_it(run: Run) -> None:
    code, said = run(CHAIN, "check", "--results", "gone.xml")
    assert code == 2
    assert "gone.xml" in said
