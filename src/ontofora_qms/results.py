"""The results of automated tests, and the IDs of documents that their names open with."""

import re
from dataclasses import dataclass
from itertools import takewhile
from xml.etree import ElementTree as ET
lazy from pathlib import Path

from ontofora_qms.documents import type_of

FAILED = {"failure", "error", "flakyFailure", "flakyError", "rerunFailure", "rerunError"}


@dataclass(frozen=True)
class Result:
    """An automated test that ran. One that failed before a retry passed has failed."""

    name: str
    passed: bool
    cites: frozenset[str]  # What reads as an ID, whether it exists or not.


def read_results(path: Path) -> list[Result]:
    """The tests in a JUnit XML file, which every test runner can write, without those skipped."""
    try:
        root = ET.parse(path).getroot()  # noqa: S314 - the project's own tests wrote it.
    except (ET.ParseError, LookupError) as error:
        message = f"{path} is no whole JUnit XML: {error}"
        raise ValueError(message) from error
    if root.tag not in {"testsuites", "testsuite"}:
        message = f"{path} is no JUnit XML: it opens with <{root.tag}>"
        raise ValueError(message)
    results = []
    for case in root.iter("testcase"):
        inside = {child.tag for child in case}
        if "skipped" not in inside or inside & FAILED:
            name = case.get("name", "")
            cites = frozenset(cited_in(case.get("classname", "")) + cited_in(name))
            results.append(Result(name, not inside & FAILED, cites))
    return results


def cited_in(name: str) -> list[str]:
    """The IDs that a name, or a group in it, opens with.

    In text, IDs come before a colon: `req-a, spec-b: words`. In an identifier, `__` ends each:
    `test_req_a__spec_b__words`, or for a group `req_a__`.
    """
    bare = re.sub(r"\[.*\]$", "", name, flags=re.DOTALL)  # The parameters of a test in pytest.
    found: list[str] = []
    for part in re.split(r" > |::", bare):
        if re.fullmatch(r"\w+", part):
            ended = part.removeprefix("test_").split("__")[:-1]  # The last is what it is about.
            heads = [head.replace("_", "-") for head in ended]
        else:
            heads = [head.strip() for head in part.partition(":")[0].split(",")]
        found += takewhile(can_be_cited, heads)  # Up to the first that is no ID.
    return found


def can_be_cited(word: str) -> bool:
    """Whether this is the ID of a type that tests verify."""
    kind = type_of(word)
    return kind is not None and kind.covered_by == "test"
