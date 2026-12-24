"""Each rule about a document, by a project that breaks only that one."""

from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from hypothesis import given, strategies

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
UNVERIFIED = "5: has no `## Verification`"
OUTCOME = "3: outcome: Input should be 'passed' or 'failed'"
UNSEEN = "3: outcome: comes with a `## Result` that says what was seen"
STATUS = "is draft or retired, or left out once a person agreed"
TESTABLE = "need or requirement or specification"
ANY = "need or risk or requirement or specification or decision"
CODE = "## Example\n\n```md\n# Title\n```\n\n"
EXAMPLE = "````md\n```yaml\n## Verification\n\nTry it.\n```\n````\n"


def requirement(*fields: str) -> str:
    return doc(*fields, sections=VERIFICATION)


def tried(*fields: str) -> str:
    return doc(*fields, sections=STEPS + "## Result\n\nSeen.\n")


VALID = {
    "need-a": NEED,
    "need-b": NEED,
    "risk-a": doc("because: need-a"),
    "req-a": doc("because: [need-a, risk-a]", "tags: cli", sections=VERIFICATION),
    "req-late-fee": requirement("because: need-a").replace(VERIFICATION, CODE + VERIFICATION),
    "spec-a": doc("because: [req-a, req-late-fee]"),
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
        ("need-c", "", NOTHING),
        ("need-c", "Words.\n", NOTHING),
        ("need-c", "# Title\n\n## Section\n\nWords.\n", NOTHING),
        ("need-c", "```\n# Code\n```\n", NOTHING),
        ("need-c", doc("status: draft", title="Words."), f"4{NOTHING[1:]}"),
        ("need-c", doc("tags: [a]", "status: done"), f"3: status: {STATUS}"),
        ("need-c", doc("satisfise: need-a"), "2: satisfise: a need has no such field"),
        ("need-c", doc("page: need-a"), "2: page: a need has no such field"),
        ("need-c", doc("tags: [{a: b}]"), "2: tags: Input should be a valid string"),
        ("need-c", doc("tags: [a]", "tags: [b]"), "3: front matter: tags is given twice"),
        ("need-c", doc("tags:"), "2: front matter: tags has no value"),
        ("need-c", doc("tags: [a"), "3: front matter: expected ',' or ']', but got '<stream end>'"),
        ("need-c", doc("tags: a\x1b"), "1: front matter: is no text"),
        ("need-c", doc("words"), "2: front matter: has no fields"),
        ("need-c", "\n" + doc("tags: a"), FRONT),
        ("need-c", doc("tags: a").replace("---\n\n", "\n", 1), FRONT),
        ("need-c", doc("because: need-a"), "2: because: a need has none: it is the reason"),
        ("risk-c", doc("because: need-gone"), "2: because: no need has the ID need-gone"),
        ("risk-c", doc("because: req-a"), "2: because: no need has the ID req-a"),
        ("req-c", requirement("because: spec-a"), "2: because: no need or risk has the ID spec-a"),
        ("spec-c", doc("because: need-a"), "2: because: no requirement has the ID need-a"),
        ("test-c", tried("because: risk-a"), f"2: because: no {TESTABLE} has the ID risk-a"),
        ("dec-c", doc("because: test-a"), f"2: because: no {ANY} has the ID test-a"),
        ("dec-c", doc("because: risk-old"), "2: because: risk-old is not agreed: retired"),
        ("dec-c", doc("because: req-draft"), "2: because: req-draft is not agreed: draft"),
        ("dec-c", doc("tags: [a]"), "5: because: is missing: what is it there for?"),
        ("req-c", doc("because: need-a"), UNVERIFIED),
        ("req-c", requirement("because: need-a").replace("Try it.", ""), UNVERIFIED),
        ("req-c", doc("because: need-a", sections=EXAMPLE), UNVERIFIED),
        ("req-c", doc("because: need-a", title="# Verification"), UNVERIFIED),
        ("req-c", doc("status: done"), f"2: status: {STATUS}"),
        ("test-c", doc("because: req-a"), "5: has no `## Steps`"),
        ("test-c", tried("because: req-a", "outcome: good"), OUTCOME),
        ("test-c", doc("status: draft", "outcome: passed"), UNSEEN),
        ("idea-c", NEED, NO_NAME),
        ("need-C", NEED, NO_NAME),
    ],
)  # fmt: skip
def test_req_faults_located__one_fault(project: Project, name: str, text: str, fault: str) -> None:
    assert faults(project(VALID | {name: text})) == [f"{name}.md:{fault}"]


def test_req_faults_located__all_that_is_wrong_is_reported_at_once(project: Project) -> None:
    text = doc("because: [need-x, need-a, need-y]", "tags: [{}]", "page: x")
    assert faults(project({"need-a": NEED, "req-b": text})) == [
        "req-b.md:7: has no `## Verification`",
        "req-b.md:3: tags: Input should be a valid string",
        "req-b.md:2: because: no need or risk has the ID need-x; no need or risk has the ID need-y",
        "req-b.md:4: page: a requirement has no such field",
    ]


@pytest.mark.parametrize("status", ["agreed", "[draft, retired]"])
def test_req_faults_located__a_status_that_is_wrong_is_reported_once(
    project: Project, status: str
) -> None:
    root = project({"need-a": doc(f"status: {status}"), "risk-a": doc("because: need-a")})
    assert faults(root) == [f"need-a.md:2: status: {STATUS}"]


def test_req_faults_located__in_each_document(project: Project) -> None:
    root = project({"need-a": "", "need-b": NEED, "risk-a": doc(), "risk-b": doc()})
    assert [fault.partition(".md:")[0] for fault in faults(root)] == ["need-a", "risk-a", "risk-b"]


@given(strategies.text(), strategies.text())
def test_req_faults_located__any_text_is_a_document_or_a_fault(front: str, body: str) -> None:
    with TemporaryDirectory() as folder:
        file = Path(folder, "docs/qms/need-a.md")
        file.parent.mkdir(parents=True)
        file.write_text(f"---\n{front}\n---\n{body}", encoding="utf-8", errors="ignore")
        qms = read_qms(Path(folder))
    assert bool(qms.documents) != bool(qms.faults)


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
