"""Each rule about a document, by a project that breaks only that one."""

from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from hypothesis import given, strategies

from ontofora_qms import read_qms
from ontofora_qms.documents import BLANK, LONGEST_DOCUMENT, LONGEST_PARAGRAPH, TYPES, FrontMatter

type Project = Callable[..., Path]


STATED = {prefix: BLANK.sub("x", kind.statement) for prefix, kind in TYPES.items()}


def doc(
    prefix: str, *fields: str, status: str = "active", title: str = "# Title", more: str = ""
) -> str:
    """A document that is right, but for what the test changes."""
    front = "".join(f"{field}\n" for field in (f"status: {status}", *fields))
    return f"---\n{front}---\n\n{title}\n\n{STATED[prefix]}\n\n{more}"


def need(more: str) -> str:
    return doc("need", more=more)


RATED = ("severity: low", "likelihood: high")
BACKGROUND = "## Background\n\nWords.\n"
VALID = {
    "need-a": doc("need"),
    "need-old": doc("need", status="retired"),
    "risk-a": doc("risk", "because: need-a", *RATED),
    "risk-alone": doc("risk", *RATED, "because:"),
    "req-a": doc("req", "because: [need-a, risk-a]", "tags: cli"),
    "req-draft": doc("req", "because: need-old", status="draft"),
    "spec-a": doc("spec", "because: req-a"),
    "dec-a": doc("dec", "because: [spec-a, risk-a]"),
    "dec-draft": doc("dec", "because: req-draft"),
    "case-a": doc("case", "because: [req-a, spec-a]"),
}

NO_TITLE = "after the front matter comes the title: `# A few words`"
LIKE = {prefix: f"under the title comes: {kind.statement}" for prefix, kind in TYPES.items()}
FRONT = "1: has to start with front matter between two lines `---`, as `qms guide TYPE` shows"
NAME = (
    "1: a document is named like docs/qms/req-late-fee.md: "
    "one of need, risk, req, spec, dec, case, then lower-case words, joined by `-`"
)
NO_REASON = "is missing: which need or risk is it there for?"
STATUS = "status: is one of draft, active, retired"
WORD = "is a word, or a list: [one, two]"
EMPTY = "is empty: fill it in, or delete it"
RATING = "is one of low, medium, high"
BRACES = "or delete the section if it is optional; braces that belong here are `code`"
SPLIT = f"characters, at most {LONGEST_PARAGRAPH}: split it, or make it a list"


def faults(root: Path) -> list[str]:
    return [str(fault).removeprefix("docs/qms/") for fault in read_qms(root).faults]


def test_req_faults_located__a_project_without_faults(project: Project) -> None:
    root = project(VALID)
    assert faults(root) == []
    assert list(read_qms(root).documents) == sorted(VALID)


@pytest.mark.parametrize(
    ("name", "text", "fault"),
    [
        ("need-c", "# Title\n\n" + STATED["need"], FRONT),
        ("need-c", doc("need", status="done"), f"2: {STATUS}"),
        ("need-c", doc("need", status=""), f"2: {STATUS}"),
        (
            "need-c",
            doc("need", "x: a"),
            "3: x: a need has no such field, only status, because, tags",
        ),
        ("need-c", doc("need", "tags: [{a: b}]"), f"3: tags: {WORD}"),
        ("need-c", doc("need", "tags: {a: b}"), f"3: tags: {WORD}"),
        ("need-c", doc("need", "tags: a, b"), f"3: tags: {WORD}"),
        ("need-c", doc("need", "tags: a").replace("status: active\n", ""), f"1: {STATUS}"),
        ("need-c", doc("need", "tags: a", "tags: b"), "4: front matter: tags is given twice"),
        (
            "need-c",
            doc("need", "tags: [a"),
            "4: front matter: expected ',' or ']', but got '<stream end>'",
        ),
        ("need-c", doc("need", "tags: {{x}}"), "3: front matter: found unhashable key"),
        ("need-c", doc("need", "tags: a\x1b"), "1: front matter: is no text"),
        ("need-c", "---\nwords\n---\n# Title\n", "2: front matter: has no fields"),
        ("need-c", "\n" + doc("need"), FRONT),
        ("need-c", doc("need").replace("---\n\n", "\n", 1), FRONT),
        ("need-c", doc("need", "because: [a, b]"), "3: because: a need has none: it is the reason"),
        ("risk-c", doc("risk", "severity: low"), f"1: likelihood: {RATING}"),
        ("risk-c", doc("risk", "likelihood: low", "severity: 5"), f"4: severity: {RATING}"),
        ("req-c", doc("req"), f"1: because: {NO_REASON}"),
        ("req-c", doc("req", "because: []"), f"3: because: {NO_REASON}"),
        ("req-c", doc("req", "because:"), f"3: because: {NO_REASON}"),
        ("req-c", doc("req", "because: need-gone"), "3: because: need-gone does not exist"),
        (
            "req-c",
            doc("req", "because: need-odl"),
            "3: because: need-odl does not exist; did you mean need-old?",
        ),
        (
            "req-c",
            doc("req", "because: spec-a"),
            "3: because: a requirement is there for a need or risk, not for spec-a",
        ),
        (
            "spec-c",
            doc("spec", "because: spec-c"),
            "3: because: a specification is there for a requirement, not for spec-c",
        ),
        ("idea-c", doc("need"), NAME),
        ("need-C", doc("need"), NAME),
        ("need-1", doc("need"), NAME),
    ],
)
def test_req_faults_located__one_fault_in_the_fields(
    project: Project, name: str, text: str, fault: str
) -> None:
    assert faults(project(VALID | {name: text})) == [f"{name}.md:{fault}"]


@pytest.mark.parametrize(
    ("text", "fault"),
    [
        (doc("need", title="# …"), f"5: {NO_TITLE}"),
        (doc("need", title="#"), f"5: {NO_TITLE}"),
        (doc("need", title="Words.\n\n# Title"), f"7: {NO_TITLE}"),
        (doc("need", title="# Title\n\n<!-- words -->"), None),
        (
            need("# Another\n\nWords."),
            "9: `# Another` is a second title: a document states one thing",
        ),
        (need("### Part\n\nWords."), "9: `### Part` skips a level: `###` stands under a `##`"),
        (
            need("## Alternatives\n\nWords."),
            "9: a need has no section `## Alternatives`, only Background; use `###` in those",
        ),
        (need(f"{BACKGROUND}\n{BACKGROUND}"), "13: `## Background` is there twice"),
        (need("## Background"), f"9: `## Background` {EMPTY}"),
        (need("## Background\n\n<!-- later -->"), f"9: `## Background` {EMPTY}"),
        (need(f"{BACKGROUND}\n### Part"), f"13: `### Part` {EMPTY}"),
        (need("## Background\n\n### One\n\n### Two\n\nWords."), f"11: `### One` {EMPTY}"),
        (need(f"{BACKGROUND}\n- a\n- {{b}}"), f"14: fill in `{{b}}`, {BRACES}"),
        (doc("need", title="# {Words}"), f"5: fill in `{{Words}}`, {BRACES}"),
        (need(f"{BACKGROUND}\n{'x' * LONGEST_PARAGRAPH}"), None),
        (need(f"{BACKGROUND}\n{'x' * 200}\n{'x' * 100}"), f"13: a paragraph of 301 {SPLIT}"),
        (need(f"{BACKGROUND}\n- {'x' * 301}"), f"13: a paragraph of 301 {SPLIT}"),
        (need(f"{BACKGROUND}\n```sh\n{'x' * 301}\n```"), None),
        (need(f"{BACKGROUND}\n| {'x' * 200} | {'x' * 200} |\n| --- | --- |"), None),
        (need(f"{BACKGROUND}\n### Part\n\n#### Smaller\n\n**Words** and `{{code}}`."), None),
        (need(f"```md\n# Code\n## Code\n{{x}}\n```\n\n{BACKGROUND}"), None),
        (need(f"- ```sh\n  qms check\n  ```\n\n{BACKGROUND}"), None),
        (need("  ## Background ##\n\nWords.\n"), None),
        (need(f"{BACKGROUND}\nWords\n**and** {{b}}"), f"14: fill in `{{b}}`, {BRACES}"),
        (need(f"{BACKGROUND}\n{{`a`, `b`}}"), None),
        (need(f"{BACKGROUND}\n[Words](https://example.com/{'x' * 301})"), None),
        (need(f"<!--\n## Words\n-->\n\n{BACKGROUND}"), None),
    ],
)
def test_req_faults_located__one_fault_in_the_text(
    project: Project, text: str, fault: str | None
) -> None:
    assert faults(project({"need-c": text})) == ([] if fault is None else [f"need-c.md:{fault}"])


@pytest.mark.parametrize(("size", "found"), [(LONGEST_DOCUMENT, []), (LONGEST_DOCUMENT + 1, [1])])
def test_req_faults_located__a_document_that_is_too_long(
    project: Project, size: int, found: list[int]
) -> None:
    text = need(f"{BACKGROUND}\n")
    lines = "word\n\n" * ((size - len(text)) // 6)
    text += lines + "x" * (size - len(text) - len(lines))
    assert len(text) == size
    qms = read_qms(project({"need-a": text}))
    assert [fault.line for fault in qms.faults] == found
    assert all(
        f"of {size} characters, at most {LONGEST_DOCUMENT}" in str(one) for one in qms.faults
    )


@pytest.mark.parametrize(
    ("prefix", "statement", "right"),
    [
        ("need", "As a nurse, I want a list, so that I miss nobody.", True),
        ("need", "As a nurse, I\nwant a  list, *so\nthat* I miss nobody.", True),
        ("need", "I want a list.", False),
        ("need", "", False),
        ("risk", "When a name is alike, the wrong one is picked, which harms the patient.", True),
        ("risk", "The patient is harmed.", False),
        ("req", "Asked for a list, the tool\nshall give it.", True),
        ("req", "Each list **shall** have a title.", True),
        ("req", "The tool should give a list.", False),
        ("req", "The pool is shallow.", False),
        ("spec", "| Code |\n| --- |\n| 0 |", True),
        ("spec", "…", False),
        ("dec", "We sort by name, because people look by name.", True),
        ("dec", "We sort by name.", False),
        ("case", "Given two names, when sorted, then a is first.", True),
        ("case", "Names are sorted.", False),
    ],
)
def test_req_format_told__a_statement_has_the_words_of_its_type(
    project: Project, prefix: str, statement: str, *, right: bool
) -> None:
    text = VALID[f"{prefix}-a"].replace(STATED[prefix], statement)
    found = faults(project(VALID | {f"{prefix}-a": text}))
    assert found == ([] if right else [f"{prefix}-a.md:{found[0].split(':')[1]}: {LIKE[prefix]}"])


def test_req_faults_located__each_blank_at_its_line(project: Project) -> None:
    root = project({"need-a": need("## Background\n\n{a} and {b}\n{c}")})
    assert [(one.line, one.message[:13]) for one in read_qms(root).faults] == [
        (11, "fill in `{a}`"),
        (11, "fill in `{b}`"),
        (12, "fill in `{c}`"),
    ]


def format_of(kind: type[FrontMatter]) -> list[str]:
    """The row of a type in the table of the specification."""
    reasons = [*kind.reasons, *([] if kind.model_fields["because"].is_required() else ["nothing"])]
    fields = [name for name in kind.model_fields if name not in FrontMatter.model_fields]
    words = [fixed for part in BLANK.split(kind.statement) if (fixed := part.strip(" ,."))]
    cells = [[kind.prefix], reasons, fields or ["none"], words or ["any words"], kind.sections]
    return [", ".join(cell) for cell in cells]


def test_spec_document_format__tells_the_rules_of_each_type() -> None:
    text = Path("docs/qms/spec-document-format.md").read_text(encoding="utf-8")
    rows = [
        [cell.strip(" `") for cell in line.strip("|").split("|")]
        for line in text.splitlines()
        if line.startswith("| `")
    ]
    assert rows == [format_of(kind) for kind in TYPES.values()]
    assert f"at most {LONGEST_PARAGRAPH} characters, and the file {LONGEST_DOCUMENT}" in text


def test_case_faults_at_once__each_at_its_line(project: Project) -> None:
    text = doc("dec", "tags: [{}]", "page: x", title="Words.")
    reasons = "need or risk or requirement or specification"
    assert faults(project({"dec-b": text})) == [
        f"dec-b.md:1: {NO_TITLE}",
        f"dec-b.md:1: because: is missing: which {reasons} is it there for?",
        f"dec-b.md:1: {LIKE['dec']}",
        f"dec-b.md:3: tags: {WORD}",
        "dec-b.md:4: page: a decision has no such field, only status, because, tags",
    ]


def test_req_faults_located__each_wrong_reason(project: Project) -> None:
    root = project({"need-a": VALID["need-a"], "req-b": doc("req", "because: [xx, need-a, yy]")})
    assert faults(root) == [
        "req-b.md:3: because: xx does not exist",
        "req-b.md:3: because: yy does not exist",
    ]


def test_req_faults_located__a_reason_with_a_fault_is_reported_once(project: Project) -> None:
    root = project({"need-a": doc("need", status="agreed"), "req-a": doc("req", "because: need-a")})
    qms = read_qms(root)
    assert faults(root) == [f"need-a.md:2: {STATUS}"]
    assert (list(qms.documents), qms.unread) == (["req-a"], ["docs/qms/need-a.md"])


def test_req_context_at_hand__a_document_with_a_fault_is_still_there(project: Project) -> None:
    qms = read_qms(project({"need-a": need("## Words\n\nWords.")}))
    assert (list(qms.documents), len(qms.faults), qms.unread) == (["need-a"], 1, [])


def test_reasons_that_wrongly_form_a_circle_can_be_followed(project: Project) -> None:
    root = project(
        {
            "req-a": doc("req", "because: req-b"),
            "req-b": doc("req", "because: req-a"),
        }
    )
    qms = read_qms(root)
    assert len(qms.faults) == 2
    assert [one.id for one in qms.before(qms.documents["req-a"])] == ["req-b"]


@given(strategies.text(), strategies.text())
def test_req_faults_located__any_text_can_be_read(front: str, body: str) -> None:
    with TemporaryDirectory() as folder:
        file = Path(folder, "docs/qms/need-a.md")
        file.parent.mkdir(parents=True)
        file.write_text(f"---\n{front}\n---\n{body}", encoding="utf-8", errors="ignore")
        qms = read_qms(Path(folder))
    assert qms.faults
    assert bool(qms.documents) != bool(qms.unread)


def test_req_faults_located__files_that_are_no_documents(project: Project) -> None:
    root = project({"need-a": VALID["need-a"]})
    folder = root / "docs/qms"
    (folder / "need-b.md").write_bytes("# Café\n\nWords.\n".encode("latin-1"))
    (folder / "more").mkdir()
    (folder / "more/need-c.md").write_text(VALID["need-a"])
    assert faults(root) == [f"more/need-c.md:{NAME}", "need-b.md:1: is not UTF-8"]


def test_a_project_without_documents_is_no_project_without_faults(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="no folder docs/qms"):
        read_qms(tmp_path)


def test_a_file_from_windows_reads_the_same(project: Project) -> None:
    text = doc("need", status="draft").replace("\n", "\r\n")
    root = project({"need-a": "\N{ZERO WIDTH NO-BREAK SPACE}" + text})
    document = read_qms(root).documents["need-a"]
    assert read_qms(root).faults == []
    title = document.page.title
    assert (document.front.status, title.name, title.line) == ("draft", "Title", 5)
    assert title.text == STATED["need"]


def test_a_value_stays_as_it_is_written(project: Project) -> None:
    root = project({"need-a": doc("need", "tags: [1.10, yes, 2026-01-01]")})
    assert read_qms(root).documents["need-a"].front.tags == ["1.10", "yes", "2026-01-01"]
