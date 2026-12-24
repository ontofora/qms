"""The QMS as text: little, as people and agents pay for each word they read."""

lazy from collections.abc import Iterable

from ontofora_qms.documents import TYPES, Document, Need, Test, names
lazy from ontofora_qms.qms import Qms


def overview(qms: Qms) -> str:
    """Every document in one line, under what it is there for."""
    seen: set[str] = set()

    def branch(document: Document, depth: int) -> Iterable[str]:
        again = document.id in seen
        seen.add(document.id)
        yield "  " * depth + one_line(qms, document) + (" (see above)" if again else "")
        if not again:
            for other in qms.under(document):
                yield from branch(other, depth + 1)

    # Needs first, then what lacks a reason, such as a draft; the rest is under these.
    roots = sorted(
        qms.documents.values(),
        key=lambda one: (not isinstance(one, Need), bool(one.because)),
    )
    lines = [text for one in roots if one.id not in seen for text in branch(one, 0)]
    if qms.faults:
        lines.append(
            f"{len(qms.faults)} faults, which `qms check` names: what has one is not shown"
        )
    if qms.results is None:
        lines.append("Without test results, a test that is missing or failed is not shown.")
    return "\n".join(lines)


def one_line(qms: Qms, document: Document) -> str:
    """The ID and title, and what a reader should not miss."""
    outcome = document.outcome if isinstance(document, Test) else None
    states = ", ".join(state for state in (document.status, outcome) if state)
    gap = qms.gap(document)
    tags = "".join(f" #{tag}" for tag in document.tags)
    return (
        f"{document.id}: {document.page.title}"
        f"{f' ({states})' if states else ''}{tags}{f' [{gap}]' if gap is not None else ''}"
    )


def full(qms: Qms, document: Document) -> str:
    """A document, with what it is there for, what is there for it, and its automated tests."""
    parts = [f"{document.page.path}\n{one_line(qms, document)}", document.page.text]
    for reason in document.because:
        other = qms.documents.get(reason)
        if other is None:
            parts.append(f"because {reason}, which has a fault: `qms check` names it")
        else:
            parts.append(f"because {one_line(qms, other)}\n{other.page.statement}")
    under = [one_line(qms, other) for other in qms.under(document)]
    tests = [
        f"automated test {'passed' if result.passed else 'failed'}: {result.name}"
        for result in qms.tests_of(document)
    ]
    if under or tests:
        parts.append("\n".join(["there for it:", *under, *tests]))
    return "\n\n".join(parts)


def search(qms: Qms, words: list[str]) -> list[Document]:
    """The documents with every word somewhere in their ID, tags or text."""
    found = []
    for document in qms.documents.values():
        tags = " ".join(f"#{tag}" for tag in document.tags)
        text = f"{document.id} {tags} {document.page.text}".lower()
        if all(word.lower() in text for word in words):
            found.append(document)
    return found


def types() -> str:
    """Each type of document: its question, what it can be there for, and what it has to have."""
    lines = []
    for prefix, kind in TYPES.items():
        because = f"because of a {names(kind.reasons)}" if kind.reasons else ""
        sections = [f"has `## {name}`" for name in kind.required_sections]
        lines.append(f"  {prefix + '-':6}{kind.__doc__}")
        lines += [f"        {', '.join(filter(None, [because, *sections]))}"] if because else []
    return "\n".join(lines)
