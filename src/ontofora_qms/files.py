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

    place: str  # Such as `docs/qms/need-x.md:3`.
    message: str

    @override
    def __str__(self) -> str:
        """As editors and people read it."""
        return f"{self.place}: {self.message}"


@dataclass(frozen=True)
class File:
    """A file as it was read, its fields not yet held against a type."""

    page: Page
    fields: dict[str, object]
    lines: dict[str, int]  # Where each field is, and the title as `page`.


class UnreadableError(Exception):
    """A file that is no document: the line, and what is wrong there."""


def read_file(path: Path, shown: Path) -> File:
    """Reads a document's file; `shown` is its path in messages."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise UnreadableError(1, "is not UTF-8") from error
    front = FRONT.match(text)
    if not front and text.lstrip().startswith("---"):
        raise UnreadableError(
            1, "front matter starts on the first line, and ends with a line `---`"
        )
    body = text[front.end() :] if front else text
    above = text.count("\n") - body.count("\n")
    fields, lines = fields_in(front[1] if front else "")
    parts = parts_of(body)
    line, title, statement = next(
        ((line, name, inside) for line, level, name, inside in parts if level == 1), (1, "", "")
    )
    sections = tuple(name for _, level, name, inside in parts if level > 1 and inside)
    page = Page(shown, title, statement, sections, body.strip())
    return File(page, fields, {"page": above + line} | lines)


def fields_in(front: str) -> tuple[dict[str, object], dict[str, int]]:
    """The fields, each value a text or a list as written, so 1.10 stays 1.10; and their lines."""
    fields: dict[str, object] = {}
    lines: dict[str, int] = {}
    try:
        loader = yaml.BaseLoader(front)
        node = loader.get_single_node()
    except yaml.YAMLError as error:
        mark = error.problem_mark if isinstance(error, yaml.MarkedYAMLError) else None
        problem = error.problem if isinstance(error, yaml.MarkedYAMLError) else "is no text"
        raise UnreadableError(mark.line + 2 if mark else 1, f"front matter: {problem}") from error
    if node is not None and not isinstance(node, yaml.MappingNode):
        raise UnreadableError(2, "front matter: has no fields")
    for key, value in node.value if node else []:
        name = str(key.value)
        line = key.start_mark.line + 2
        if name in fields:
            raise UnreadableError(line, f"front matter: {name} is given twice")
        if value.value == "":
            raise UnreadableError(line, f"front matter: {name} has no value")
        fields[name] = loader.construct_object(value, deep=True)
        lines[name] = line
    return fields, lines


def parts_of(body: str) -> list[tuple[int, int, str, str]]:
    """The title and sections, outside code blocks: line, level, name, and the text under each."""
    texts = body.splitlines()
    headings: list[tuple[int, int, str]] = []
    fence = ""
    for number, text in enumerate(texts, start=1):
        if mark := re.match(r" {0,3}(`{3,}|~{3,})", text):
            if not fence:
                fence = mark[1]
            elif mark[1].startswith(fence):
                fence = ""
        elif not fence and (heading := re.match(r"(#{1,2})\s+(.+?)\s*$", text)):
            headings.append((number, len(heading[1]), heading[2]))
    ends = [*(line - 1 for line, _, _ in headings[1:]), len(texts)]  # One more when none.
    return [
        (line, level, name, "\n".join(texts[line:end]).strip())
        for (line, level, name), end in zip(headings, ends, strict=False)
    ]
