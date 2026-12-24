"""A document's file: Markdown, with its fields as YAML between two `---` lines at the top."""

import re
from dataclasses import dataclass
from typing import override
lazy from pathlib import Path

import yaml

from ontofora_qms.documents import Page

FRONT = re.compile(r"---[ \t]*\n(.*?)^---[ \t]*(?:\n|\Z)", re.DOTALL | re.MULTILINE)


@dataclass(frozen=True)
class Fault:
    """What is wrong, and where."""

    path: Path
    line: int
    message: str

    @override
    def __str__(self) -> str:
        """As editors and people read it."""
        return f"{self.path}:{self.line}: {self.message}"


@dataclass(frozen=True)
class File:
    """A file as it was read, its fields not yet held against a type."""

    page: Page
    fields: dict[str, object]
    lines: dict[str, int]  # Where each field is, and the title as `page`.
    faults: list[Fault]


def read_file(path: Path, shown: Path) -> File:
    """Reads a document's file; `shown` is its path in messages."""
    text = path.read_text(encoding="utf-8-sig")
    front = FRONT.match(text)
    body = text[front.end() :] if front else text
    above = text.count("\n") - body.count("\n")
    headings = list(headings_in(body))
    title = next(((line, name) for line, level, name in headings if level == 1), (1, ""))
    sections = [(line, name) for line, level, name in headings if level == 2]  # noqa: PLR2004 - `##`.
    end = next((line for line, _ in sections if line > title[0]), None)
    statement = "\n".join(body.splitlines()[title[0] : end and end - 1]).strip()
    page = Page(shown, title[1], statement, tuple(name for _, name in sections), body.strip())
    lines = {"page": above + title[0]}
    try:
        fields, field_lines = fields_in(front[1] if front else "")
    except yaml.MarkedYAMLError as error:
        line = error.problem_mark.line + 2 if error.problem_mark else 1
        return File(page, {}, lines, [Fault(shown, line, f"front matter: {error.problem}")])
    return File(page, fields, lines | field_lines, [])


def fields_in(front: str) -> tuple[dict[str, object], dict[str, int]]:
    """The fields, each value a text or a list as written, so 1.10 stays 1.10; and their lines."""
    loader = yaml.BaseLoader(front)
    try:
        node = loader.get_single_node()
        if node is None:
            return {}, {}
        if not isinstance(node, yaml.MappingNode):
            raise yaml.MarkedYAMLError(problem="has no fields", problem_mark=node.start_mark)
        fields: dict[str, object] = {}
        lines: dict[str, int] = {}
        for key, value in node.value:
            name = str(key.value)
            if name in fields or value.value == "":
                problem = f"{name} is given twice" if name in fields else f"{name} has no value"
                raise yaml.MarkedYAMLError(problem=problem, problem_mark=key.start_mark)
            fields[name] = loader.construct_object(value, deep=True)
            lines[name] = key.start_mark.line + 2
        return fields, lines
    finally:
        loader.dispose()


def headings_in(body: str) -> list[tuple[int, int, str]]:
    """The line, level and text of each heading outside code blocks."""
    found: list[tuple[int, int, str]] = []
    fence = ""
    for number, line in enumerate(body.splitlines(), start=1):
        if mark := re.match(r" {0,3}(`{3,}|~{3,})", line):
            if not fence:
                fence = mark[1]
            elif mark[1].startswith(fence):
                fence = ""
        elif not fence and (heading := re.match(r"(#{1,6})\s+(.+?)\s*$", line)):
            found.append((number, len(heading[1]), heading[2]))
    return found
