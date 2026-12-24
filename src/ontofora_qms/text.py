"""The QMS as text: little, as people and agents pay for each word they read."""

from collections import defaultdict
from pathlib import Path
lazy from collections.abc import Iterable

from ontofora_qms.documents import TYPES, Document
from ontofora_qms.qms import did_you_mean
lazy from ontofora_qms.qms import Qms

MOST = 10  # Of each type, so that the overview stays short however many there are.


def one_line(document: Document) -> str:
    """The ID and title, the status unless it is active, and the tags."""
    status = "" if document.active else f" ({document.front.status})"
    tags = "".join(f" #{tag}" for tag in document.front.tags)
    return f"{document.id}: {document.page.title.name}{status}{tags}"


def overview(qms: Qms, documents: Iterable[Document], most: int | None = MOST) -> str:
    """The number of documents of each type, and the first of them, one line each."""
    by_type: dict[str, list[Document]] = defaultdict(list)
    for document in documents:
        by_type[document.front.prefix].append(document)
    nothing = "no such document" if qms.documents else "no documents yet: `qms guide` tells how"
    lines = []
    for prefix in TYPES:
        if found := by_type[prefix]:
            shown = found[:most]
            more = (
                f", first {most}: add the type `{prefix}` for all"
                if len(shown) < len(found)
                else ""
            )
            lines.append(f"{prefix} ({len(found)}{more})")
            lines += [f"  {one_line(document)}" for document in shown]
    return "\n".join([*(lines or [nothing]), *left_out(qms)])


def full(qms: Qms, document: Document) -> str:
    """A document as written, and the ID and title of each before and after it."""
    parts = [f"{document.path}\n{document.page.text}"]
    for heading, others in (
        ("Because of:", qms.before(document)),
        ("Leads to:", qms.after(document)),
    ):
        if others:
            parts.append("\n".join([heading, *(f"  {one_line(other)}" for other in others)]))
    return "\n\n".join([*parts, *left_out(qms)])


def missing(qms: Qms, document_id: str) -> str:
    """Why there is no such document to show: its faults, or that the ID is another."""
    if faults := [str(fault) for fault in qms.faults if Path(fault.place).stem == document_id]:
        return "\n".join(faults)
    hint = did_you_mean(document_id, qms.documents) or ": `qms list` gives them by type"
    return f"no document {document_id}{hint}"


def left_out(qms: Qms) -> list[str]:
    """Which files are missing from what was printed, if any."""
    return [f"left out, as `qms check` explains: {', '.join(qms.unread)}"] if qms.unread else []


def report(qms: Qms) -> str:
    """Every fault and gap, and how many there are."""
    drafts = len(qms.find(status="draft"))
    lines = [str(fault) for fault in qms.faults]
    if qms.gaps:
        lines.append("Not covered (`qms guide` says what covers a document):")
        lines += [f"  {name}: {gap}" for name, gap in qms.gaps.items()]
    lines.append(
        f"documents: {len(qms.documents)}, drafts: {drafts}, "
        f"faults: {len(qms.faults)}, not covered: {len(qms.gaps)}"
        f"{' (tests not checked: no results given)' if qms.results is None else ''}"
    )
    return "\n".join(lines)
