"""The results of automated tests, and the IDs of documents that their names open with."""

import re
from dataclasses import dataclass
from itertools import takewhile
from xml.etree import ElementTree as ET
lazy from pathlib import Path

from ontofora_qms.documents import TYPES

FAILED = {"failure", "error", "flakyFailure", "flakyError", "rerunFailure", "rerunError"}
VERIFIED = "|".join(prefix for prefix, kind in TYPES.items() if kind.verified)
ID = re.compile(rf"({VERIFIED})-[a-z0-9-]+")


@dataclass(frozen=True)
class Result:
    """An automated test that ran. One that failed before a retry passed has failed."""

    name: str
    passed: bool
    opens_with: tuple[str, ...]  # What reads as an ID there, whether it exists or not.

    def cites(self, document_id: str) -> bool:
        """Whether it verifies this document."""
        return document_id in self.opens_with


def read_results(path: Path) -> list[Result]:
    """The tests in a JUnit XML file, which every test runner can write, without those skipped."""
    try:
        cases = list(ET.parse(path).iter("testcase"))  # noqa: S314 - the project's own tests wrote it.
    except ET.ParseError as error:
        message = f"{path} is no whole JUnit XML: {error}"
        raise ValueError(message) from error
    if not cases:
        message = f"{path} holds no test"
        raise ValueError(message)
    results = []
    for case in cases:
        inside = {child.tag for child in case}
        if "skipped" not in inside or inside & FAILED:
            name = case.get("name", "")
            cited = (*ids_in(case.get("classname", "")), *ids_in(name))
            results.append(Result(name, not inside & FAILED, tuple(dict.fromkeys(cited))))
    return results


def ids_in(name: str) -> list[str]:
    """The IDs that a name, or a group in it, opens with.

    In text, IDs come before a colon: `req-a, spec-b: words`. In an identifier, `__` ends each:
    `test_req_a__spec_b__words`.
    """
    bare = re.sub(r"\[.*\]$", "", name, flags=re.DOTALL)  # The parameters of a test in pytest.
    found: list[str] = []
    for part in re.split(r" > |::", bare):
        if re.fullmatch(r"\w+", part):
            words = part.removeprefix("test_").replace("__", " ").replace("_", "-")
            heads = words.split()[:-1]  # The last is what the test is about.
        else:
            heads = [head.strip() for head in part.partition(":")[0].split(",")]
        found += takewhile(ID.fullmatch, heads)  # Up to the first that is no ID.
    return found
