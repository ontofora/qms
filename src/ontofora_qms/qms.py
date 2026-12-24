"""The whole QMS of a project: its documents, what is wrong with them, and what is not covered."""

import re
from dataclasses import dataclass
from pathlib import Path
lazy from collections.abc import Iterable

from pydantic import ValidationError

from ontofora_qms.documents import TYPES, Document, Need, Requirement, Risk, Specification, Test
from ontofora_qms.files import Fault, File, UnreadableError, read_file
from ontofora_qms.results import Result, read_results

FOLDER = Path("docs/qms")
NAME = re.compile(rf"({'|'.join(TYPES)})(-[a-z0-9]+)+")


@dataclass(frozen=True)
class Qms:
    """What was agreed about a product, or proposed."""

    documents: dict[str, Document]  # Those that are valid, by ID.
    faults: list[Fault]
    results: list[Result] | None  # None: no test results were given.

    def under(self, document: Document) -> list[Document]:
        """The documents that are there because of this one."""
        return [other for other in self.documents.values() if document.id in other.because]

    def gap(self, document: Document) -> str | None:
        """Why an agreed document is not covered; None when it is, or when nothing has to cover it.

        Without test results, each automated test is taken to exist and pass.
        """
        if document.status or not isinstance(document, Need | Risk | Requirement | Specification):
            return None
        under = [other for other in self.under(document) if other.status is None]
        outcomes = [other.outcome for other in under if isinstance(other, Test)]
        automated = [result.passed for result in self.results or [] if result.cites(document.id)]
        if "failed" in outcomes or False in automated:
            return "a test of it failed"
        if None in outcomes:
            return "a person still has to do a test of it"
        if outcomes or automated:
            return None
        if isinstance(document, Need | Risk):
            covered = any(isinstance(other, Need | Requirement) for other in under)
            return None if covered else "no requirement is there for it"
        identifier = f"test_{document.id.replace('-', '_')}__"
        no_test = f"no test that ran has a name that opens with `{document.id}:` or `{identifier}`"
        return None if self.results is None else no_test


def read_qms(root: Path, junit: Iterable[str] | None = None) -> Qms:
    """Reads the documents of the project at `root`, with the JUnit XML of a test run just made."""
    folder = root / FOLDER
    if not folder.is_dir():
        message = f"there is no folder {FOLDER} here"
        raise FileNotFoundError(message)
    results = None if junit is None else [one for text in junit for one in read_results(text)]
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
            line, message = error.args
            faults.append(Fault(f"{shown}:{line}", message))
    statuses = {name: file.fields.get("status") for name, file in files.items()}
    documents: dict[str, Document] = {}
    for name, file in files.items():
        kind = TYPES[name.partition("-")[0]]
        try:
            # The page first: a field with that name takes its place, and is a fault.
            fields = {"page": file.page} | file.fields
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
        field = str(found["loc"][0]) if found["loc"] else "page"
        message = found["msg"].removeprefix("Value error, ")
        if found["type"] == "extra_forbidden" or "page" in file.fields:
            message = f"a {error.title.lower()} has no such field"
        elif field == "status":
            message = "is draft or retired, or left out once a person agreed"
        shown = message if field == "page" else f"{field}: {message}"
        faults.append(Fault(f"{file.page.path}:{file.lines[field]}", shown))
    return faults
