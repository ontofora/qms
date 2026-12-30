import re
from collections.abc import Callable
from pathlib import Path

import pytest
from typer.core import TyperGroup
from typer.main import get_command
from typer.testing import CliRunner

from ontofora_qms.cli import app
from ontofora_qms.documents import BLANK, TYPES
from ontofora_qms.guide import template

HEAD = "---\nstatus: active\n"
# With the words that the statement of any type has.
STATED = (
    "As x, I want x, so that x. When x, x, which harms x. The x shall x. "
    "We x, because x. Given x, when x, then x."
)
NEED = f"{HEAD}---\n\n# Need\n\n{STATED}\n"
RATED = "severity: low\nlikelihood: low\n"


def because(reason: str, title: str, fields: str = "") -> str:
    return f"{HEAD}because: {reason}\n{fields}---\n\n# {title}\n\n{STATED}\n"


def with_status(status: str, text: str) -> str:
    return text.replace("status: active", f"status: {status}")


CHAIN = {
    "need-a": NEED,
    "risk-a": because("need-a", "Risk", RATED),
    "req-a": because("[need-a, risk-a]", "Requirement"),
    "spec-a": because("req-a", "Specification", "tags: [api]\n"),
}
CASE = {"case-a": because("req-a", "Case")}
DRAFT_REQUIREMENT = with_status("draft", because("need-a", "Requirement"))
DRAFT_CASE = {"case-a": with_status("draft", CASE["case-a"])}

type Run = Callable[..., tuple[int, str]]


@pytest.fixture
def run(project: Callable[[dict[str, str]], Path], monkeypatch: pytest.MonkeyPatch) -> Run:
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
            arguments = (*arguments, "tests.xml")
        result = CliRunner().invoke(app, list(arguments))
        return result.exit_code, result.output

    return run


OLD = {"req-old": with_status("retired", because("need-a", "Old"))}
DRAFT = {"dec-a": with_status("draft", because("req-a", "Decision"))}


def test_req_agreed_found__by_type_with_what_is_not_active(run: Run) -> None:
    assert run(CHAIN | OLD | DRAFT, "list") == (
        0,
        (
            "need (1)\n  need-a: Need\n"
            "risk (1)\n  risk-a: Risk\n"
            "req (1)\n  req-a: Requirement\n"
            "spec (1)\n  spec-a: Specification #api\n"
            "dec (1)\n  dec-a: Decision (draft)\n"
        ),
    )


@pytest.mark.parametrize(("count", "arguments", "shown", "heading"), [
    (10, [], 10, "need (10)"),
    (11, [], 10, "need (11, first 10: add the type `need` for all)"),
    (11, ["need"], 11, "need (11)"),
])  # fmt: skip
def test_req_agreed_found__spec_commands__at_most_ten_of_each_type(
    run: Run, count: int, arguments: list[str], shown: int, heading: str
) -> None:
    code, said = run(
        {f"need-{letter}": NEED for letter in "abcdefghijk"[:count]}, "list", *arguments
    )
    first, *lines = said.splitlines()
    assert (code, first, len(lines)) == (0, heading, shown)


@pytest.mark.parametrize(
    ("arguments", "found"),
    [
        (["spec"], ["spec-a"]),
        (["--tag", "api"], ["spec-a"]),
        (["--tag", "ap"], []),
        (["--status", "draft"], ["dec-a"]),
        (["--status", "retired"], ["req-old"]),
        (["--search", "RISK low"], ["risk-a"]),
        (["--search", "decision x"], ["dec-a"]),
        (["--search", "risk gone"], []),
        (["req", "--search", "risk-a", "--status", "active"], ["req-a"]),
        (["need", "--tag", "api"], []),
    ],
)
def test_req_agreed_found__spec_commands__narrowed(
    run: Run, arguments: list[str], found: list[str]
) -> None:
    code, said = run(CHAIN | OLD | DRAFT, "list", *arguments)
    lines = [line.strip().partition(":")[0] for line in said.splitlines() if line.startswith("  ")]
    assert (code, lines) == (0, found)
    assert (said == "no such document\n") == (not found)


def test_req_agreed_found__nothing_yet(run: Run) -> None:
    assert run({}, "list") == (0, "no documents yet: `qms guide` tells how\n")


def test_req_agreed_found__what_cannot_be_read_is_said(run: Run) -> None:
    assert run({"need-a": NEED, "need-b": "Words."}, "list") == (
        0,
        "need (1)\n  need-a: Need\nleft out, as `qms check` explains: docs/qms/need-b.md\n",
    )


def test_req_context_at_hand__all_before_and_after_it(run: Run) -> None:
    documents = CHAIN | {"req-a": because("risk-a", "Requirement")}
    more = {
        "case-a": with_status("draft", because("spec-a", "Case")),
        "spec-old": with_status("retired", because("req-a", "Old")),
    }
    assert run(documents | more, "show", "req-a") == (
        0,
        (
            "docs/qms/req-a.md\n---\nstatus: active\nbecause: risk-a\n---\n\n"
            f"# Requirement\n\n{STATED}\n\n"
            "Because of:\n  risk-a: Risk\n  need-a: Need\n\n"
            "Leads to:\n  spec-a: Specification #api\n  case-a: Case (draft)\n"
        ),
    )


def test_req_context_at_hand__what_follows_from_what_is_retired(run: Run) -> None:
    more = {
        "spec-a": with_status("retired", CHAIN["spec-a"]),
        "case-a": because("spec-a", "Case"),
    }
    assert run(CHAIN | more, "show", "req-a")[1].endswith("Leads to:\n  case-a: Case\n")


def test_req_context_at_hand__a_path_names_a_document_too(run: Run) -> None:
    assert run(CHAIN, "show", "docs/qms/need-a.md")[0] == 0


def test_req_context_at_hand__whole_however_long(run: Run) -> None:
    text = f"{NEED}\n## Background\n\n{'Words.\n\n' * 300}The end."
    code, said = run({"need-a": text, "need-b": "Words."}, "show", "need-a")
    assert (code, text in said) == (0, True)
    assert said.endswith("\nleft out, as `qms check` explains: docs/qms/need-b.md\n")


def test_req_context_at_hand__a_reason_that_no_longer_holds_is_shown(run: Run) -> None:
    documents = {"need-a": with_status("retired", NEED), "req-a": because("need-a", "R")}
    assert run(documents, "show", "req-a")[1].endswith("Because of:\n  need-a: Need (retired)\n")


def test_req_context_at_hand__several_documents(run: Run) -> None:
    code, said = run(CHAIN, "show", "need-a", "spec-a")
    assert code == 0
    assert "\n  spec-a: Specification #api\ndocs/qms/spec-a.md\n" in said


@pytest.mark.parametrize(
    ("name", "said"),
    [
        ("req-aa", "no document req-aa; did you mean req-a?\n"),
        ("zzz", "no document zzz: `qms list` gives them by type\n"),
        ("need-b", "docs/qms/need-b.md:2: status: is one of draft, active, retired\n"),
    ],
)
def test_req_context_at_hand__spec_exit_codes__what_cannot_be_shown(
    run: Run, name: str, said: str
) -> None:
    assert run(CHAIN | {"need-b": with_status("agreed", NEED)}, "show", name) == (1, said)


BOTH = "req-a, spec-a: x"
NO_TEST = "no test that ran cites it"
NO_REQUIREMENT = "no active requirement names it in `because`"
ACCEPTANCE = "\n## Acceptance\n\nRare.\n"


@pytest.mark.parametrize(
    ("documents", "tests", "gaps"),
    [
        (CHAIN, {}, {}),
        (CHAIN, {"passed": BOTH}, {}),
        (CHAIN, {"failed": BOTH}, {"req-a": f"failed: {BOTH}", "spec-a": f"failed: {BOTH}"}),
        (CHAIN, {"skipped": BOTH, "passed": "x"}, {"req-a": NO_TEST, "spec-a": NO_TEST}),
        (CHAIN, {"passed": "spec-a: x"}, {"req-a": NO_TEST}),
        (CHAIN | CASE, {"passed": "spec-a, case-a: x"}, {}),
        (
            CHAIN | {"case-a": because("spec-a", "Case")},
            {"passed": "req-a, case-a: x"},
            {},
        ),
        (
            CHAIN | CASE,
            {"passed": BOTH, "failed": "case-a: x"},
            {"case-a": "failed: case-a: x", "req-a": "failed: case-a: x"},
        ),
        (
            {"need-a": with_status("draft", NEED), "req-a": because("need-a", "R")},
            {"failed": "req-a: x"},
            {"req-a": "rests on need-a, which is draft; failed: req-a: x"},
        ),
        (CHAIN | CASE, {"passed": BOTH}, {"case-a": NO_TEST}),
        (
            CHAIN | DRAFT_CASE,
            {"passed": "spec-a, case-a: x"},
            {"req-a": f"{NO_TEST} (still draft: case-a)"},
        ),
        (CHAIN | DRAFT_CASE, {"passed": "spec-a: x"}, {"req-a": NO_TEST}),
        (
            CHAIN | DRAFT_CASE,
            {"passed": "spec-a, case-a: x", "failed": "case-a: y"},
            {"req-a": NO_TEST},
        ),
        ({"need-a": NEED}, {}, {"need-a": NO_REQUIREMENT}),
        (
            {
                "need-a": NEED,
                "req-a": DRAFT_REQUIREMENT,
                "req-b": DRAFT_REQUIREMENT,
                "req-old": with_status("retired", because("need-a", "Old")),
                "dec-a": with_status("draft", because("need-a", "Decision")),
            },
            {},
            {"need-a": f"{NO_REQUIREMENT} (still draft: req-a, req-b)"},
        ),
        (CHAIN | {"req-b": DRAFT_REQUIREMENT}, {}, {}),
        (
            {"need-a": NEED, "risk-a": CHAIN["risk-a"]},
            {"passed": "x"},
            {"need-a": NO_REQUIREMENT, "risk-a": NO_REQUIREMENT},
        ),
        (CHAIN | {"risk-b": CHAIN["risk-a"] + ACCEPTANCE}, {}, {}),
        (
            CHAIN | {"need-a": with_status("draft", NEED), "risk-a": CHAIN["risk-a"] + ACCEPTANCE},
            {},
            dict.fromkeys(("req-a", "risk-a"), "rests on need-a, which is draft"),
        ),
        (
            {
                "need-a": with_status("draft", NEED),
                "need-b": with_status("retired", NEED),
                "dec-a": because("[need-a, need-b]", "Decision"),
            },
            {},
            {"dec-a": "rests on need-a, which is draft; rests on need-b, which is retired"},
        ),
    ],
)  # fmt: skip
def test_req_gaps_named__what_is_not_covered(
    run: Run, documents: dict[str, str], tests: dict[str, str], gaps: dict[str, str]
) -> None:
    code, said = run(documents, "check", **tests)
    assert code == 0
    assert [line for line in said.splitlines() if line.startswith("  ")] == [
        f"  {name}: {gap}" for name, gap in gaps.items()
    ]


def test_case_failure_outweighs__a_test_that_passed(run: Run) -> None:
    said = run(CHAIN, "check", passed=BOTH, failed="req-a: y")[1]
    assert "\n  req-a: failed: req-a: y\n" in said


@pytest.mark.parametrize(
    ("documents", "tests", "code"),
    [
        (CHAIN, {"passed": BOTH}, 0),
        (CHAIN, {"passed": "x"}, 1),
        (CHAIN, {"failed": BOTH}, 1),
        (CHAIN | CASE, {"passed": BOTH}, 1),
        (CHAIN | {"need-b": NEED}, {"passed": BOTH}, 1),
        (CHAIN | {"risk-b": CHAIN["risk-a"]}, {"passed": BOTH}, 1),
        ({"need-a": NEED, "req-a": DRAFT_REQUIREMENT}, {"passed": "x"}, 1),
        (CHAIN | DRAFT_CASE, {"passed": "spec-a, case-a: x"}, 1),
        (CHAIN | {"need-a": with_status("draft", NEED)}, {"passed": BOTH}, 1),
        (CHAIN | {"need-b": "Words."}, {"passed": BOTH}, 1),
    ],
)
def test_req_release_held__spec_exit_codes__while_anything_active_is_not_covered(
    run: Run, documents: dict[str, str], tests: dict[str, str], code: int
) -> None:
    assert run(documents, "check", "--strict", **tests)[0] == code


def test_req_gaps_named__in_several_results(run: Run, tmp_path: Path) -> None:
    (tmp_path / "more.xml").write_text('<testsuite><testcase name="req-a: y"/></testsuite>')
    assert "not covered: 0" in run(CHAIN, "check", "more.xml", passed="spec-a: x")[1]


@pytest.mark.parametrize(("arguments", "code"), [([], 0), (["--strict"], 1)])
def test_req_gaps_named__req_release_held__before_the_first_test(
    run: Run, tmp_path: Path, arguments: list[str], code: int
) -> None:
    (tmp_path / "none.xml").write_text("<testsuites/>")
    exited, said = run(CHAIN, "check", "none.xml", *arguments)
    assert exited == code
    assert f"\n  req-a: {NO_TEST}\n" in said


def test_req_release_held__spec_exit_codes__not_judged_without_results(run: Run) -> None:
    code, said = run(CHAIN, "check", "--strict")
    assert code == 2
    assert "--strict needs the results of the tests" in said


def test_check_sums_up(run: Run) -> None:
    documents = CHAIN | {"req-b": with_status("draft", because("need-a", "Draft"))}
    counts = "documents: 5, drafts: 1, faults: 0, not covered: "
    assert run(documents, "check") == (0, f"{counts}0 (tests not checked: no results given)\n")


def test_req_faults_located__a_test_that_cites_what_does_not_exist(run: Run) -> None:
    code, said = run(CHAIN, "check", passed="req-a, req-b, spec-a: x")
    assert code == 1
    assert said.splitlines()[0] == (
        "test `req-a, req-b, spec-a: x`: cites req-b, which does not exist; did you mean req-a?"
    )


def test_spec_exit_codes__a_project_without_documents(
    run: Run, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run({}, "guide")
    monkeypatch.chdir(tmp_path / "docs")
    result = CliRunner().invoke(app, ["list"])
    assert result.exit_code == 2
    assert result.output.startswith("qms: no folder docs/qms here")


@pytest.mark.parametrize("name", ["req-gone-forever: x", "req-a, req-gone-forever: x"])
def test_req_faults_located__a_test_that_cites_what_is_nothing_like_it(run: Run, name: str) -> None:
    code, said = run(CHAIN, "check", passed=name)
    assert code == 1
    assert f"test `{name}`: cites req-gone-forever, which does not exist\n" in said


def test_a_test_name_that_only_looks_like_an_id_is_no_fault(run: Run) -> None:
    assert run(CHAIN | CASE, "check", passed="test_case_insensitive__words")[0] == 0


@pytest.mark.parametrize("text", ["<testsuite>", '<?xml version="1.0" encoding="x"?><a/>'])
def test_spec_exit_codes__what_cannot_be_read_stops_it(run: Run, tmp_path: Path, text: str) -> None:
    (tmp_path / "cut.xml").write_text(text)
    code, said = run(CHAIN, "check", "cut.xml")
    assert code == 2
    assert said.startswith("qms: cut.xml is no whole JUnit XML")


def test_req_format_told__each_type_is_in_the_guide(run: Run) -> None:
    code, said = run({}, "guide")
    assert code == 0
    assert "\n  req   What must hold, whatever the solution? Because of a need or risk. " in said
    assert "Covered by a requirement or its `## Acceptance`." in said
    assert all(f"\n  {prefix:5} {kind.__doc__}" in said for prefix, kind in TYPES.items())


def test_req_format_told__a_risk_with_its_choices(run: Run) -> None:
    assert run({}, "guide", "risk") == (
        0,
        (
            "---\nstatus: draft\nbecause:  # optional: the ID of a need, or a [list]\n"
            "severity:  # low or medium or high\nlikelihood:  # low or medium or high\n---\n\n"
            "# {What goes wrong, in a few words}\n\n"
            "When {what happens}, {what goes wrong}, which harms {whom, and how}.\n\n"
            "## Background\n\n"
            "{Optional: what a reader has to know first, such as where this comes from.}\n\n"
            "## Acceptance\n\n"
            "{Optional: what of it remains, and why that is acceptable.}\n"
        ),
    )


@pytest.mark.parametrize("prefix", TYPES)
def test_req_format_told__a_template_filled_in_has_no_fault(run: Run, prefix: str) -> None:
    kind = TYPES[prefix]
    filled = BLANK.sub("Words.", template(kind))
    if kind.reasons:
        filled = filled.replace("because:", f"because: {kind.reasons[0]}-a")
    filled = filled.replace("severity:", "severity: low").replace("likelihood:", "likelihood: low")
    code, said = run(CHAIN | {f"{prefix}-new": filled}, "check")
    assert (code, "documents: 5, drafts: 1, faults: 0" in said) == (0, True)


@pytest.mark.parametrize("prefix", TYPES)
def test_req_format_told__a_template_tells_what_is_not_filled_in(run: Run, prefix: str) -> None:
    code, said = run(CHAIN | {f"{prefix}-new": template(TYPES[prefix])}, "check")
    assert code == 1
    assert "fill in `{Optional: what a reader has to know first" in said
    assert ("because: is missing" in said) == TYPES[prefix].model_fields["because"].is_required()


def test_spec_commands__names_each_command_with_its_arguments() -> None:
    text = Path("docs/qms/spec-commands.md").read_text(encoding="utf-8")
    usages = re.findall(r"^\| `qms (\w+) ?(.*?)` \|", text, re.MULTILINE)
    specified = {
        name: set(re.findall(r"--\w+|[A-Z_]+", re.sub(r"(--\w+) [A-Z]+", r"\1", arguments)))
        for name, arguments in usages
    }
    group = get_command(app)
    assert isinstance(group, TyperGroup)
    assert specified == {
        name: {next((o for o in one.opts if o[0] == "-"), one.metavar) for one in command.params}
        for name, command in group.commands.items()
    }


def test_spec_exit_codes__a_type_that_does_not_exist_is_refused(run: Run) -> None:
    code, said = run({}, "guide", "test")
    assert code == 2
    assert "'test' is not one of 'need', 'risk'" in said


def test_the_version_is_printed(run: Run) -> None:
    code, said = run({}, "--version")
    assert code == 0
    assert said.count(".") == 2
