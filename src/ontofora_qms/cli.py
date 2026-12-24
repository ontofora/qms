"""The `qms` command."""

import argparse
import sys
from pathlib import Path

from ontofora_qms.qms import FOLDER, Qms, read_qms
from ontofora_qms.text import full, line, overview, search, types

FORMAT = f"""\
A document is a Markdown file in {FOLDER}/, named by its type and a few words:

{types()}

  ---
  because: need-x      what it is there for, one ID or [several]; a need may do without
  status: draft        or retired; without it the document is agreed: a person merged it
  tags: [cli]          free, if any
  ---
  # Title
  What it states.      then any `##` sections

An agreed requirement has `## Verification`: how we will know that it holds. A test by a person has
`## Steps`, and once done `outcome: passed` or `failed`, and `## Result`.

An automated test verifies a requirement or specification when its name opens with the ID:
`req-x: words`, or `test_req_x__words`. In code, put the ID in a comment where a change would
break what was agreed.
"""


def main(arguments: list[str] | None = None) -> int:
    """Runs a command in the current folder; returns its exit code."""
    parser = argparse.ArgumentParser(
        prog="qms", epilog=FORMAT, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    results = argparse.ArgumentParser(add_help=False)
    results.add_argument(
        "--results",
        action="append",
        default=[],
        type=Path,
        metavar="JUNIT_XML",
        help="the results of a test run just made; can be repeated",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    shown = commands.add_parser(
        "show", parents=[results], help="all documents, one, or those with some words"
    )
    shown.add_argument("words", nargs="*", metavar="ID or word")
    commands.add_parser(
        "check", parents=[results], help="what is wrong (exit code 1), and what is not covered"
    )
    given = parser.parse_args(arguments)
    try:
        qms = read_qms(Path(), [file.read_text(encoding="utf-8") for file in given.results])
    except (OSError, ValueError) as error:
        code, said = 2, f"qms: {error}"
    else:
        code, said = show(qms, given.words) if given.command == "show" else check(qms)
    print(said, file=sys.stderr if code > 1 else sys.stdout)
    return code


def show(qms: Qms, words: list[str]) -> tuple[int, str]:
    """All documents, those with these IDs in full, or the names of those with all these words."""
    if not words:
        said = overview(qms)
    elif all(word in qms.documents for word in words):
        said = "\n\n\n".join(full(qms, qms.documents[word]) for word in words)
    else:
        said = "\n".join(line(qms, document) for document in search(qms, words))
    found = bool(said) or not words
    lines = [said] if said else [f"no valid document has {' and '.join(words)}"] if words else []
    if qms.faults:
        lines.append(f"{len(qms.faults)} faults: `qms check` names them")
    return 0 if found else 1, "\n".join(lines)


def check(qms: Qms) -> tuple[int, str]:
    """Every fault and gap, and how many there are."""
    found = {one.page.path: qms.gap(one) for one in qms.documents.values()}
    gaps = [f"{path}: not covered: {gap}" for path, gap in found.items() if gap is not None]
    drafts = sum(document.status == "draft" for document in qms.documents.values())
    lines = [
        *map(str, qms.faults),
        *gaps,
        (
            f"{len(qms.documents)} valid documents, {drafts} of them drafts: "
            f"{len(qms.faults)} faults, {len(gaps)} not covered"
        ),
    ]
    if qms.results is None:
        lines.append("Without --results, whether tests cover them is not checked.")
    return 1 if qms.faults else 0, "\n".join(lines)
