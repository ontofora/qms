"""Each rule about a document, by a project that breaks only that one."""

from collections.abc import Callable
from pathlib import Path

import pytest

from ontofora_qms import read_qms

type Project = Callable[..., Path]

NEED = "# Title\n\nStatement.\n"


def doc(*fields: str, title: str = "# Title", sections: str = "") -> str:
    head = "".join(f"{field}\n" for field in fields)
    return f"---\n{head}---\n\n{title}\n\nStatement.\n\n{sections}"


STEPS = "## Steps\n\nTry it.\n\n"
VERIFICATION = "## Verification\n\nTry it.\n"
NOTHING = "1: a document has a title, `# ...`, and under it what it states"
FRONT = "1: front matter starts on the first line, and ends with a line `---`"
NO_NAME = (
    "1: a document is named like docs/qms/dec-late-fee.md, "
    "its first word one of need, risk, req, spec, dec, test"
)
VALID = {
    "need-a": NEED,
    "need-b": doc("because: need-a"),
    "risk-a": doc("because: need-a"),
    "req-a": doc("because: [need-a, risk-a]", "tags: cli", sections=VERIFICATION),
    "spec-a": doc("because: req-a"),
    "dec-a": doc("because: [spec-a, risk-a]"),
    "test-a": doc("because: req-a", "outcome: passed", sections=STEPS + "## Result\n\nSeen.\n"),
    "risk-old": doc("status: retired", "because: need-old"),
    "need-old": doc("status: retired"),
    "req-draft": doc("status: draft"),
}


def faults(root: Path) -> list[str]:
    return [str(fault).removeprefix("docs/qms/") for fault in read_qms(root).faults]


def test_req_faults_located__a_project_without_faults(project: Project) -> None:
    root = project(VALID)
    assert faults(root) == []
    assert list(read_qms(root).documents) == sorted(VALID)


@pytest.mark.parametrize(
    ("name", "text", "fault"),
    [
        ("need-c", "Words.\n", NOTHING),
        ("need-c", "# Title\n\n## Section\n\nWords.\n", NOTHING),
        ("need-c", "```\n# Code\n```\n", NOTHING),
        (
            "need-c",
            doc("tags: [a]", "status: done"),
            "3: status: is draft or retired, or left out once a person agreed",
        ),
        ("need-c", doc("satisfise: need-a"), "2: satisfise: a need has no such field"),
        ("need-c", doc("page: need-a"), "2: a need has no such field"),
        ("need-c", doc("tags: [{a: b}]"), "2: tags: Input should be a valid string"),
        ("need-c", doc("tags: [a]", "tags: [b]"), "3: front matter: tags is given twice"),
        ("need-c", doc("tags:"), "2: front matter: tags has no value"),
        ("need-c", doc("tags: [a"), "3: front matter: expected ',' or ']', but got '<stream end>'"),
        ("need-c", doc("words"), "2: front matter: has no fields"),
        ("need-c", doc("because: need-gone"), "2: because: no need has the ID need-gone"),
        ("need-c", doc("because: risk-a"), "2: because: no need has the ID risk-a"),
        ("risk-c", doc("because: req-a"), "2: because: no need has the ID req-a"),
        (
            "req-c",
            doc("because: spec-a", sections=VERIFICATION),
            "2: because: no need or risk has the ID spec-a",
        ),
        ("spec-c", doc("because: need-a"), "2: because: no requirement has the ID need-a"),
        (
            "dec-c",
            doc("because: test-a"),
            "2: because: no need, risk, requirement, specification or decision has the ID test-a",
        ),
        (
            "test-c",
            doc("because: dec-a", sections=STEPS),
            "2: because: no need, requirement or specification has the ID dec-a",
        ),
        (
            "req-c",
            doc("because: risk-old", sections=VERIFICATION),
            "2: because: risk-old is not agreed: retired",
        ),
        ("dec-c", doc("tags: [a]"), "5: has no `because`, what it is there for"),
        ("req-c", doc("because: need-a"), "5: has no `## Verification`"),
        ("test-c", doc("because: req-a"), "5: has no `## Steps`"),
        (
            "test-c",
            doc("status: draft", "outcome: passed"),
            "6: has an outcome, but no `## Result` with what was seen",
        ),
        ("idea-c", NEED, NO_NAME),
        ("need-C", NEED, NO_NAME),
    ],
)
def test_req_faults_located__one_fault(project: Project, name: str, text: str, fault: str) -> None:
    assert faults(project(VALID | {name: text})) == [f"{name}.md:{fault}"]


@pytest.mark.parametrize(
    ("text", "fault"),
    [
        (doc("because: req-draft"), "2: because: req-draft is not agreed: draft"),
        (
            doc("because: need-a", sections="## Verification\n\n## Background\n\nWords.\n"),
            "5: has no `## Verification`",
        ),
        ("\n" + doc("because: need-a"), FRONT),
        (doc("because: need-a").replace("---\n\n", "\n", 1), FRONT),
        (doc("because: need-a\x1b"), "1: front matter: is no text"),
    ],
)
def test_req_faults_located__what_reads_as_agreed_but_is_not(
    project: Project, text: str, fault: str
) -> None:
    name = "dec-c" if "req-draft" in text else "req-c"
    assert faults(project(VALID | {name: text})) == [f"{name}.md:{fault}"]


def test_a_draft_may_rest_on_a_draft(project: Project) -> None:
    text = doc("status: draft", "because: need-b")
    assert faults(project({"need-b": doc("status: draft"), "req-c": text})) == []


def test_req_faults_located__files_that_are_no_documents(project: Project) -> None:
    root = project({"need-a": NEED})
    folder = root / "docs/qms"
    (folder / "need-b.md").write_bytes("# Café\n\nWords.\n".encode("latin-1"))
    (folder / "more").mkdir()
    (folder / "more/need-c.md").write_text(NEED)
    assert faults(root) == [f"more/need-c.md:{NO_NAME}", "need-b.md:1: is not UTF-8"]


def test_a_project_without_documents_is_no_project_without_faults(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="no folder docs/qms"):
        read_qms(tmp_path)


def test_req_faults_located__each_link_that_is_wrong_is_named(project: Project) -> None:
    text = doc("because: [need-x, need-a, need-y]")
    assert faults(project({"need-a": NEED, "need-b": text})) == [
        "need-b.md:2: because: no need has the ID need-x",
        "need-b.md:2: because: no need has the ID need-y",
    ]


def test_a_file_from_windows_reads_the_same(project: Project) -> None:
    root = project({"need-a": "\ufeff" + doc("status: draft").replace("\n", "\r\n")})
    document = read_qms(root).documents["need-a"]
    assert (document.status, document.page.title) == ("draft", "Title")
    assert document.page.statement == "Statement."


def test_a_line_in_the_text_is_no_front_matter(project: Project) -> None:
    root = project({"need-a": "# Title\n\nStatement.\n\n---\nstatus: draft\n---\n"})
    assert read_qms(root).documents["need-a"].status is None


def test_a_value_stays_as_it_is_written(project: Project) -> None:
    root = project({"need-a": doc("tags: [1.10, yes, 2026-01-01]")})
    assert read_qms(root).documents["need-a"].tags == ["1.10", "yes", "2026-01-01"]
