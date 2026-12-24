"""The QMS as text: little, as people and agents pay for each word they read."""

lazy from collections.abc import Iterable

from ontofora_qms.documents import TYPES, Document, Need, Test
lazy from ontofora_qms.qms import Qms


def overview(qms: Qms) -> str:
    """Every document in one line, under what it is there for."""
    seen: set[str] = set()

    def branch(document: Document, depth: int) -> Iterable[str]:
        again = document.id in seen
        seen.add(document.id)
        yield "  " * depth + line(qms, document) + (" (see above)" if again else "")
        if not again:
            for other in qms.under(document):
                yield from branch(other, depth + 1)

    documents = list(qms.documents.values())
    needs = [one for one in documents if isinstance(one, Need) and not one.because]
    rest = [one for one in documents if one not in needs]  # Such as a draft without a reason yet.
    lines = [text for need in needs for text in branch(need, 0)]
    lines += [text for one in rest if one.id not in seen for text in branch(one, 0)]
    if qms.faults:
        lines.append(
            f"{len(qms.faults)} faults, which `qms check` names: what has one is not shown"
        )
    return "\n".join(lines)


def line(qms: Qms, document: Document) -> str:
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
    parts = [f"{document.page.path}\n{line(qms, document)}", document.page.text]
    for reason in document.because:
        if reason in qms.documents:
            other = qms.documents[reason]
            parts.append(f"because {line(qms, other)}\n{other.page.statement}")
    under = [line(qms, other) for other in qms.under(document)]
    tests = [
        f"automated test {'passed' if result.passed else 'failed'}: {result.name}"
        for result in qms.results or []
        if result.cites(document.id)
    ]
    if under or tests:
        parts.append("\n".join(["there for it:", *under, *tests]))
    return "\n\n".join(parts)


def search(qms: Qms, words: list[str]) -> list[Document]:
    """The documents with every word somewhere in their ID, tags or text."""
    return [
        document
        for document in qms.documents.values()
        if all(
            word.lower() in f"{line(qms, document)}\n{document.page.text}".lower() for word in words
        )
    ]


def types() -> str:
    """Each type of document, and the question it answers."""
    return "\n".join(f"  {prefix + '-':6}{kind.__doc__}" for prefix, kind in TYPES.items())
