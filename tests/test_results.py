lazy from pathlib import Path

import pytest
from hypothesis import given, strategies

from ontofora_qms.results import cited_in, read_results


@pytest.mark.parametrize(
    ("name", "ids"),
    [
        ("req-a: words", ["req-a"]),
        ("req-a, spec-c: words", ["req-a", "spec-c"]),
        ("req-a: words, spec-c: words", ["req-a"]),
        ("req-a", ["req-a"]),
        ("login > req-a: words", ["req-a"]),
        ("req-a > spec-c: words", ["req-a", "spec-c"]),
        ("test_req_a__words", ["req-a"]),
        ("test_req_a_b__spec_c__words", ["req-a-b", "spec-c"]),
        ("test_req_a__words[x::spec-c: y]", ["req-a"]),
        ("login::tests::req_a__words", ["req-a"]),
        ("req_a__words::case_1", ["req-a"]),
        ("tests::req_a__::words", ["req-a"]),
        ("tests::req_a__spec_c__::words", ["req-a", "spec-c"]),
        ("test__req_a__words", []),
        ("words about req-a", []),
        ("words, req-a: words", []),
        ("test_req_headers", []),
        ("test_words__req_a__words", []),
        ("need-a: words", []),
        ("case-a: words", ["case-a"]),
        ("test_case_1__words", []),
        ("test_", []),
        ("", []),
    ],
)
def test_spec_citation__a_test_verifies_what_its_name_opens_with(name: str, ids: list[str]) -> None:
    assert cited_in(name) == ids


JUNIT = """<?xml version="1.0"?><testsuites><testsuite name="s">
<testcase classname="req-a" name="a &lt;b&gt;"/>
<testcase name="fails"><failure message="x"/></testcase>
<testcase name="errors"><error/></testcase>
<testcase name="retried"><flakyFailure/></testcase>
<testcase name="later"><skipped/></testcase>
</testsuite></testsuites>"""


@pytest.fixture
def junit(tmp_path: Path) -> Path:
    return tmp_path / "tests.xml"


def test_results_are_read_from_junit_xml(junit: Path) -> None:
    junit.write_text(JUNIT)
    results = read_results(junit)
    assert [(result.name, result.passed) for result in results] == [
        ("a <b>", True),
        ("fails", False),
        ("errors", False),
        ("retried", False),
    ]
    assert results[0].cites == {"req-a"}


@pytest.mark.parametrize("text", ["", "words", JUNIT[:-20], JUNIT[:200]])
def test_req_gaps_named__results_that_are_cut_off_are_refused(junit: Path, text: str) -> None:
    junit.write_text(text)
    with pytest.raises(ValueError, match=r"tests\.xml is no whole JUnit XML"):
        read_results(junit)


def test_req_gaps_named__another_xml_is_refused(junit: Path) -> None:
    junit.write_text("<coverage/>")
    with pytest.raises(ValueError, match=r"tests\.xml is no JUnit XML: it opens with <coverage>"):
        read_results(junit)


@given(strategies.text())
def test_any_name_can_be_read(name: str) -> None:
    assert cited_in(f"req-a: {name}") == ["req-a"]
    assert all(found.startswith(("req-", "spec-", "case-")) for found in cited_in(name))
