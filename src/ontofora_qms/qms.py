"""The whole QMS of a project: how its documents and tests relate, and what is not covered."""

import re
from dataclasses import dataclass
from difflib import get_close_matches
from functools import cached_property
from pathlib import Path
from typing import override
lazy from collections.abc import Callable, Iterable, Iterator

from ontofora_qms.documents import (
    TYPES,
    Document,
    Requirement,
    faults_in,
    read_front,
    type_names,
    type_of,
)
from ontofora_qms.page import UnreadableError, read_page
from ontofora_qms.results import Result, read_results

FOLDER = Path("docs/qms")


@dataclass(frozen=True, order=True)
class Fault:
    """What is written wrongly, and where."""

    place: str  # A file, or a test.
    line: int  # 0 when the place has no lines.
    message: str

    @override
    def __str__(self) -> str:
        """As editors and people read it: `docs/qms/need-x.md:3: ...`."""
        return f"{self.place}{f':{self.line}' if self.line else ''}: {self.message}"


@dataclass(frozen=True)
class Qms:
    """What was agreed about a product, or proposed."""

    documents: dict[str, Document]  # By ID, also those with a fault, as far as they can be read.
    unread: list[str]  # The files that cannot be.
    faults: list[Fault]
    results: list[Result] | None  # None: no test results were given.

    def find(
        self,
        prefix: str | None = None,
        status: str | None = None,
        tag: str | None = None,
        words: str = "",
    ) -> list[Document]:
        """Those of a type and status, with a tag and every word. Retired ones only by status."""
        return [
            document
            for document in self.documents.values()
            if prefix in {None, document.front.prefix}
            and (not document.retired if status is None else document.front.status == status)
            and (tag is None or tag in document.front.tags)
            and all(word in document.searched for word in words.lower().split())
        ]

    def reasons(self, document: Document) -> list[Document]:
        """What this one is there for, also what is retired: it is no reason any more."""
        return [self.documents[name] for name in document.front.because if name in self.documents]

    def follows(self, document: Document) -> list[Document]:
        """What is there for this one, also what is retired."""
        return [other for other in self.documents.values() if document.id in other.front.because]

    def before(self, document: Document) -> list[Document]:
        """Each document that this one rests on, nearest first."""
        return trace(document, self.reasons)

    def after(self, document: Document) -> list[Document]:
        """Each document that rests on this one, nearest first, without those retired."""
        return [other for other in trace(document, self.follows) if not other.retired]

    def tests_of(self, *documents: Document) -> list[Result]:
        """The tests that ran and cite any of these."""
        ids = {document.id for document in documents}
        return [result for result in self.results or [] if not ids.isdisjoint(result.cites)]

    def lacks(self, document: Document) -> Iterator[str]:
        """All that an active document lacks to be covered, and the drafts that would do.

        Without results, no test is missed.
        """
        front = document.front
        for reason in self.reasons(document):
            if not reason.active:
                yield f"rests on {reason.id}, which is {reason.front.status}"
        follows = self.follows(document)
        if front.covered_by == "requirement" and front.waiver not in document.page.sections:
            required = [other for other in follows if isinstance(other.front, Requirement)]
            if not any(other.active for other in required):
                yield f"no active requirement names it in `because`{still_draft(required)}"
        if front.covered_by == "test" and self.results is not None:
            cases = [other for other in follows if other.front.prefix == "case"]
            tests = self.tests_of(document, *(case for case in cases if case.active))
            if not tests:
                passing = [
                    case
                    for case in cases
                    if (ran := self.tests_of(case)) and all(test.passed for test in ran)
                ]
                yield f"no test that ran cites it{still_draft(passing)}"
            if failed := [test.name for test in tests if not test.passed]:
                yield f"failed: {', '.join(failed)}"

    @cached_property
    def gaps(self) -> dict[str, str]:
        """What each active document that is not covered lacks, by ID."""
        found = {one.id: "; ".join(self.lacks(one)) for one in self.find(status="active")}
        return {name: lacks for name, lacks in found.items() if lacks}


def still_draft(documents: Iterable[Document]) -> str:
    """Which of these only wait for a person, as the end of a message, or nothing."""
    drafts = [document.id for document in documents if document.front.status == "draft"]
    return f" (still draft: {', '.join(drafts)})" if drafts else ""


def trace(start: Document, step: Callable[[Document], list[Document]]) -> list[Document]:
    """What the steps from here lead to, each once, nearest first."""
    found: dict[str, Document] = {start.id: start}
    level = [start]
    while level:  # Wrong reasons can form a circle, so go on only from what is new.
        level = [other for document in level for other in step(document) if other.id not in found]
        found |= {other.id: other for other in level}
    del found[start.id]
    return list(found.values())


def read_qms(root: Path, junit: Iterable[Path] | None = None) -> Qms:
    """Reads the documents of the project at `root`; `junit` holds the results of a test run."""
    folder = root / FOLDER
    if not folder.is_dir():
        message = f"no folder {FOLDER} here: go to the root of the project, or create it"
        raise FileNotFoundError(message)
    results = None if junit is None else [test for path in junit for test in read_results(path)]
    documents: dict[str, Document] = {}
    unread: list[str] = []
    faults: list[Fault] = []
    files = sorted(folder.rglob("*.md"))
    for file in files:
        path = file.relative_to(root)
        document, wrong = read_document(file, path)
        if document:
            documents[document.id] = document
        else:
            unread.append(path.as_posix())
        faults += [Fault(path.as_posix(), line, message) for line, message in wrong]
    ids = {file.stem for file in files}
    for document in documents.values():
        line = document.page.lines.get("because", 1)
        faults += [
            Fault(document.path, line, f"because: {message}")
            for message in wrong_reasons(document, ids)
        ]
    faults += [
        Fault(f"test `{result.name}`", 0, f"cites {cited}, which does not exist{meant}")
        for result in results or []
        for cited in result.cites - ids
        # In an identifier only a near miss: `test_case_insensitive__words` is a name like others.
        if (meant := did_you_mean(cited, ids)) or re.search(rf"{cited}\s*[,:]", result.name)
    ]
    return Qms(documents, unread, sorted(faults), results)


def read_document(file: Path, path: Path) -> tuple[Document | None, list[tuple[int, str]]]:
    """A document, if its fields can be read, and the line and message of all that is wrong."""
    kind = type_of(file.stem)
    if kind is None or path.parent != FOLDER:
        example = f"{FOLDER.as_posix()}/req-late-fee.md"
        words = f"one of {', '.join(TYPES)}, then lower-case words"
        return None, [(1, f"a document is named like {example}: {words}, joined by `-`")]
    try:
        page = read_page(file)
    except UnreadableError as error:
        return None, [(error.line, str(error))]
    front, wrong = read_front(page, kind)
    document = Document(file.stem, path.as_posix(), front, page) if front else None
    return document, [*wrong, *faults_in(page, kind)]


def wrong_reasons(document: Document, ids: set[str]) -> Iterator[str]:
    """A reason exists, and is of a type that can be one."""
    kinds = document.front.reasons
    possible = [name for name in ids if name.partition("-")[0] in kinds]
    for reason in document.front.because:
        if reason not in ids:
            yield f"{reason} does not exist{did_you_mean(reason, possible)}"
        elif reason.partition("-")[0] not in kinds:
            name = type(document.front).__name__.lower()
            yield f"a {name} is there for a {type_names(kinds)}, not for {reason}"


def did_you_mean(name: str, ids: Iterable[str]) -> str:
    """The ID that is nearly this name, as the end of a message, or nothing."""
    close = get_close_matches(name, ids, n=1, cutoff=0.8)
    return f"; did you mean {close[0]}?" if close else ""
