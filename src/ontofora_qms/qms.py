"""The whole QMS of a project: its documents, what is wrong with them, and what is not covered."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import override
lazy from collections.abc import Iterable

from pydantic import ValidationError

from ontofora_qms.documents import TYPES, Document, Need, Requirement, Risk, Test
from ontofora_qms.files import File, UnreadableError, read_file
from ontofora_qms.results import Result, read_results

FOLDER = Path("docs/qms")
NAME = re.compile(rf"({'|'.join(TYPES)})(-[a-z0-9]+)+")


@dataclass(frozen=True)
class Fault:
    """What is wrong, and where."""

    place: str  # Such as `docs/qms/need-x.md:3`.
    message: str

    @override
    def __str__(self) -> str:
        """As editors and people read it."""
        return f"{self.place}: {self.message}"


@dataclass(frozen=True)
class Qms:
    """What was agreed about a product, or proposed."""

    documents: dict[str, Document]  # Those that are valid, by ID.
    faults: list[Fault]
    results: list[Result] | None  # None: no test results were given.

    def under(self, document: Document) -> list[Document]:
        """The documents that are there because of this one."""
        return [other for other in self.documents.values() if document.id in other.because]

    def tests_of(self, document: Document) -> list[Result]:
        """The automated tests that cite this document."""
        return [result for result in self.results or [] if result.cites(document.id)]

    def gap(self, document: Document) -> str | None:
        """What an agreed document lacks: a requirement, or a test that shows that it holds.

        Without test results, each automated test is taken to exist and pass.
        """
        if document.status:
            return None
        under = [other for other in self.under(document) if other.status is None]
        outcomes = [other.outcome for other in under if isinstance(other, Test)]
        automated = [result.passed for result in self.tests_of(document)]
        if "failed" in outcomes or False in automated:
            return "a test of it failed"
        if None in outcomes:
            return "a person still has to do a test of it"
        if isinstance(document, Need | Risk):
            required = any(isinstance(other, Requirement) for other in under)
            return None if required else "no requirement is there for it"
        tested = outcomes or automated or self.results is None
        return "no test cites it" if document.verified and not tested else None


def read_qms(root: Path, junit: Iterable[Path] | None = None) -> Qms:
    """Reads the documents of the project at `root`; `junit` holds the results of a test run."""
    folder = root / FOLDER
    if not folder.is_dir():
        message = f"there is no folder {FOLDER} here"
        raise FileNotFoundError(message)
    results = None if junit is None else [test for path in junit for test in read_results(path)]
    files: dict[str, File] = {}
    faults: list[Fault] = []
    for path in sorted(folder.rglob("*.md")):
        shown = path.relative_to(root)
        if path.parent != folder or not NAME.fullmatch(path.stem):
            example = f"{FOLDER}/dec-late-fee.md, its first word one of {', '.join(TYPES)}"
            faults.append(Fault(f"{shown}:1", f"a document is named like {example}"))
            continue
        try:
            files[path.stem] = read_file(path, shown)
        except UnreadableError as error:
            faults.append(Fault(f"{shown}:{error.line}", str(error)))
    statuses = {name: file.fields.get("status") for name, file in files.items()}
    documents: dict[str, Document] = {}
    for name, file in files.items():
        kind = TYPES[name.partition("-")[0]]
        try:
            fields = {"": file.page} | file.fields
            documents[name] = kind.model_validate(fields, context=statuses)
        except ValidationError as error:
            faults += faults_in(error, file)
    faults += [
        Fault(f"test `{result.name}`", f"cites {cited}, which does not exist")
        for result in results or []
        for cited in result.opens_with
        if cited not in files
    ]
    return Qms(documents, faults, results)


def faults_in(error: ValidationError, file: File) -> list[Fault]:
    """What pydantic found, in the words and at the line where a person would fix it."""
    faults = []
    for found in error.errors(include_url=False):
        field = str(found["loc"][0])
        message = found["msg"].removeprefix("Value error, ")
        if found["type"] == "extra_forbidden":
            message = f"a {error.title.lower()} has no such field"
        elif field == "status":
            message = "is draft or retired, or left out once a person agreed"
        line = file.lines.get(field, file.lines[""])
        shown = f"{field}: {message}" if field else message
        faults.append(Fault(f"{file.page.path}:{line}", shown))
    return faults
