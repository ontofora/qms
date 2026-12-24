from collections.abc import Callable
lazy from pathlib import Path

import pytest

from ontofora_qms.cli import main

NEED = "# Need\n\nWanted.\nReally.\n"
AGREED = "---\nbecause: {}\n---\n\n# {}\n\nStated.\n\n## Verification\n\nTry it.\n"
CHAIN = {
    "need-a": NEED,
    "risk-a": AGREED.format("need-a", "Risk"),
    "req-a": AGREED.format("[need-a, risk-a]", "Requirement"),
    "spec-a": AGREED.format("req-a", "Specification").replace("because", "tags: [api]\nbecause"),
}
DRAFT = "---\nstatus: draft\n---\n# Draft\n\nStated.\n"
TAGGED = DRAFT.replace("status", "tags: api\nstatus")
UNKNOWN = "Without test results, a test that is missing or failed is not shown.\n"


type Run = Callable[..., tuple[int, str]]


@pytest.fixture
def run(
    project: Callable[[dict[str, str]], Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> Run:
    """Runs a command on a project with these documents, after tests with these names."""

    def run(
        documents: dict[str, str],
        *arguments: str,
        passed: str = "",
        failed: str = "",
        skipped: str = "",
    ) -> tuple[int, str]:
        root = project(documents)
        monkeypatch.chdir(root)
        tests = [(passed, ""), (failed, "<failure/>"), (skipped, "<skipped/>")]
        cases = [f'<testcase name="{name}">{inside}</testcase>' for name, inside in tests if name]
        if cases:
            (root / "tests.xml").write_text(f"<testsuite>{''.join(cases)}</testsuite>")
            arguments = (*arguments, "--results", "tests.xml")
        code = main(list(arguments))
        printed = capsys.readouterr()
        return code, printed.out + printed.err

    return run


def retired(text: str) -> str:
    return text.replace("---\n", "---\nstatus: retired\n", 1)


def test_req_seen_at_once__each_document_under_what_it_is_there_for(run: Run) -> None:
    more = {
        "dec-a": DRAFT.replace("status", "because: req-z\nstatus"),
        "req-z": DRAFT,
        "risk-old": retired(AGREED.format("need-a", "Old")),
    }
    assert run(CHAIN | more, "show", passed="req-a: x") == (
        0,
        (
            "need-a: Need\n"
            "  req-a: Requirement\n"
            "    spec-a: Specification #api [no test cites it]\n"
            "  risk-a: Risk\n"
            "    req-a: Requirement (see above)\n"
            "  risk-old: Old (retired)\n"
            "req-z: Draft (draft)\n"
            "  dec-a: Draft (draft)\n"
        ),
    )


def test_req_seen_at_once__decisions_that_are_there_for_each_other(run: Run) -> None:
    documents = {
        "dec-a": AGREED.format("dec-b", "A"),
        "dec-b": AGREED.format("dec-a", "B"),
    }
    assert run(documents, "show") == (
        0,
        f"dec-a: A\n  dec-b: B\n    dec-a: A (see above)\n{UNKNOWN}",
    )


def test_req_seen_at_once__what_is_not_shown_is_said(run: Run) -> None:
    assert run({"need-a": NEED, "need-b": "Words."}, "show") == (
        0,
        (
            "need-a: Need [no requirement is there for it]\n"
            f"1 faults, which `qms check` names: what has one is not shown\n{UNKNOWN}"
        ),
    )


def test_req_context_at_hand__a_document_with_what_surrounds_it(run: Run) -> None:
    test = person("outcome: failed", "tags: [paper, slow]", "status: draft")
    assert run(CHAIN | test, "show", "req-a", passed="req-a: x", failed="spec-a: y") == (
        0,
        (
            "docs/qms/req-a.md\nreq-a: Requirement\n\n"
            "# Requirement\n\nStated.\n\n## Verification\n\nTry it.\n\n"
            "because need-a: Need\nWanted.\nReally.\n\n"
            "because risk-a: Risk\nStated.\n\n"
            "there for it:\nspec-a: Specification #api [a test of it failed]\n"
            "test-a: Test (draft, failed) #paper #slow\n"
            "automated test passed: req-a: x\n"
        ),
    )


def test_req_context_at_hand__a_document_with_only_a_test(run: Run) -> None:
    said = run(CHAIN, "show", "spec-a", failed="spec-a: y")[1]
    assert said.endswith("\n\nthere for it:\nautomated test failed: spec-a: y\n")


def test_req_context_at_hand__several_documents(run: Run) -> None:
    said = run(CHAIN, "show", "need-a", "spec-a")[1]
    assert "\nreq-a: Requirement\nrisk-a: Risk\n\n\ndocs/qms/spec-a.md\n" in said


def test_req_context_at_hand__a_reason_with_a_fault_is_named(run: Run) -> None:
    said = run(CHAIN | {"need-a": "Words."}, "show", "risk-a")[1]
    assert "\n\nbecause need-a, which has a fault: `qms check` names it\n" in said


@pytest.mark.parametrize(
    ("words", "code", "said"),
    [
        (["STATED", "#api"], 0, "spec-a: Draft (draft) #api\n"),
        (["wanted"], 0, "need-a: Need [no requirement is there for it]\n"),
        (["stated", "gone"], 1, "no valid document has stated and gone\n"),
        (["requirement"], 1, "no valid document has requirement\n"),
        (["req-b"], 1, "no valid document has req-b\n"),
    ],
)
def test_words_find_documents(run: Run, words: list[str], code: int, said: str) -> None:
    assert run({"need-a": NEED, "spec-a": TAGGED}, "show", *words) == (code, said)


def person(*fields: str) -> dict[str, str]:
    head = "".join(f"{field}\n" for field in fields)
    sections = "## Steps\n\nTry.\n\n## Result\n\nSeen.\n"
    return {"test-a": f"---\nbecause: req-a\n{head}---\n# Test\n\nTried.\n\n{sections}"}


STEPS = "\n## Steps\n\nTry.\n\n## Result\n\nSeen.\n"
BOTH = "req-a, spec-a: x"
FAILED = "a test of it failed"
TO_DO = "a person still has to do a test of it"
NO_TEST = "no test cites it"
NO_REQUIREMENT = "no requirement is there for it"


@pytest.mark.parametrize(
    ("documents", "tests", "gaps"),
    [
        (CHAIN, {"passed": BOTH}, {}),
        (CHAIN, {"failed": BOTH}, {"req-a": FAILED, "spec-a": FAILED}),
        (CHAIN, {"passed": BOTH, "failed": "req-a: y"}, {"req-a": FAILED}),
        (CHAIN, {"skipped": BOTH}, {"req-a": NO_TEST, "spec-a": NO_TEST}),
        (CHAIN, {"passed": "spec-a: x"}, {"req-a": NO_TEST}),
        (CHAIN, {}, {}),
        (CHAIN | person(), {"passed": BOTH}, {"req-a": TO_DO}),
        (CHAIN | person(), {}, {"req-a": TO_DO}),
        (CHAIN | person("outcome: passed"), {"passed": "spec-a: x"}, {}),
        (CHAIN | person("outcome: failed"), {"passed": BOTH}, {"req-a": FAILED}),
        (CHAIN | person("outcome: failed", "status: draft"), {"passed": BOTH}, {}),
        ({"need-a": NEED, "req-a": DRAFT}, {}, {"need-a": NO_REQUIREMENT}),
        (
            {"need-a": NEED, "req-a": retired(AGREED.format("need-a", "Old"))},
            {"passed": "x"},
            {"need-a": NO_REQUIREMENT},
        ),
        (
            {"need-a": NEED, "risk-a": CHAIN["risk-a"], "dec-a": AGREED.format("need-a", "A")},
            {"passed": "x"},
            {"need-a": NO_REQUIREMENT, "risk-a": NO_REQUIREMENT},
        ),
        (
            {"need-a": NEED, "test-a": AGREED.format("need-a\noutcome: passed", "T") + STEPS},
            {},
            {"need-a": NO_REQUIREMENT},
        ),
    ],
)  # fmt: skip
def test_req_gaps_named__what_is_not_covered(
    run: Run, documents: dict[str, str], tests: dict[str, str], gaps: dict[str, str]
) -> None:
    code, said = run(documents, "check", **tests)
    assert code == 0
    assert [line for line in said.splitlines() if "not covered: " in line] == [
        f"docs/qms/{name}.md: not covered: {why}" for name, why in gaps.items()
    ]


def test_check_sums_up(run: Run) -> None:
    assert run(CHAIN | {"req-b": DRAFT}, "check") == (
        0,
        (
            "5 valid documents, 1 of them drafts: 0 faults, 0 not covered\n"
            "Without --results, whether tests cover them is not checked.\n"
        ),
    )


def test_check_says_how_a_test_cites_a_document(run: Run) -> None:
    assert run(CHAIN, "check", passed="x")[1].endswith(
        "4 valid documents, 0 of them drafts: 0 faults, 2 not covered\n"
        "A test that ran cites `req-x` when its name opens with `req-x:` or `test_req_x__`.\n"
    )


def test_req_faults_located__a_test_that_cites_what_does_not_exist(run: Run) -> None:
    code, said = run(CHAIN, "check", passed="req-a, req-b, spec-a: x")
    assert code == 1
    assert said.splitlines()[0] == (
        "test `req-a, req-b, spec-a: x`: cites req-b, which does not exist"
    )


def test_results_that_cannot_be_read_stop_it(run: Run) -> None:
    code, said = run(CHAIN, "check", "--results", "gone.xml")
    assert code == 2
    assert "gone.xml" in said


def test_dec_rules_are_models__help_says_what_the_models_say(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit):
        run(CHAIN, "--help")
    said = capsys.readouterr().out
    assert said.startswith("usage: qms [-h]")
    assert (
        "\n  req-  What must hold, whatever the solution?\n"
        "        because of a need or risk, has `## Verification`\n"
    ) in said
