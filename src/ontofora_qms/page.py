"""One Markdown file, whatever its type: its front matter, headings and paragraphs."""

import re
from dataclasses import dataclass
lazy from pathlib import Path

import yaml
from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode
lazy from markdown_it.token import Token

FRONT = re.compile(r"(---[ \t]*\n(.*?)^---[ \t]*(?:\n|\Z))", re.DOTALL | re.MULTILINE)
MARKDOWN = MarkdownIt("commonmark").enable("table")
SECTION = 2  # The level of a `##`.
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)  # A reader does not see it, so it says nothing.


class UnreadableError(Exception):
    """A file that is no document."""

    def __init__(self, line: int, message: str) -> None:
        """What is wrong, and at which line."""
        super().__init__(message)
        self.line = line


@dataclass(frozen=True)
class Part:
    """A heading, and the text from there to the next one."""

    level: int  # 1 for `#`; 0 for the text before the first heading.
    name: str
    line: int
    text: str

    @property
    def heading(self) -> str:
        """As it is written, for messages."""
        return f"`{'#' * self.level} {self.name}`"


@dataclass(frozen=True)
class Paragraph:
    """A run of text: a paragraph, heading, list item or table cell."""

    line: int
    text: str  # As a reader sees it: without the address of a link.
    prose: str  # The same without what is marked as `code`.


@dataclass(frozen=True, kw_only=True)
class Page:
    """A file as it was read, not yet held against a type."""

    text: str  # All of it, as written.
    fields: dict[str, object]
    lines: dict[str, int]  # Where each field is, also one without a value.
    parts: list[Part]
    paragraphs: list[Paragraph]

    @property
    def title(self) -> Part:
        """The first `#` and the statement under it; without one, a part without a name."""
        return next((part for part in self.parts if part.level == 1), Part(1, "", 1, ""))

    @property
    def sections(self) -> set[str]:
        """The name of each `##`."""
        return {part.name for part in self.parts if part.level == SECTION}


def read_page(path: Path) -> Page:
    """Reads a file, or raises `UnreadableError`."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise UnreadableError(1, "is not UTF-8") from error
    found = FRONT.match(text)
    if not found:
        message = (
            "has to start with front matter between two lines `---`, as `qms guide TYPE` shows"
        )
        raise UnreadableError(1, message)
    head, front = found.groups()
    fields, lines = read_fields(front)
    # Blank lines in place of the front matter, so that each line keeps its number.
    body = "\n" * head.count("\n") + text[len(head) :]
    tokens = MARKDOWN.parse(body)
    return Page(
        text=text.strip(),
        fields=fields,
        lines=lines,
        parts=read_parts(body, tokens),
        paragraphs=read_paragraphs(tokens),
    )


def read_fields(front: str) -> tuple[dict[str, object], dict[str, int]]:
    """The fields that have a value, as written, so 1.10 stays 1.10; and the line of every field."""
    fields: dict[str, object] = {}
    lines: dict[str, int] = {}
    try:
        loader = yaml.BaseLoader(front)
        node = loader.get_single_node()
        if node is not None and not isinstance(node, yaml.MappingNode):
            raise UnreadableError(2, "front matter: has no fields")
        for key, value in node.value if node else []:
            name, line = str(key.value), key.start_mark.line + 2
            if name in lines:
                raise UnreadableError(line, f"front matter: {name} is given twice")
            lines[name] = line
            if value.value != "":
                fields[name] = loader.construct_object(value, deep=True)
    except yaml.MarkedYAMLError as error:
        line = error.problem_mark.line + 2 if error.problem_mark else 1
        raise UnreadableError(line, f"front matter: {error.problem}") from error
    except yaml.YAMLError as error:
        raise UnreadableError(1, "front matter: is no text") from error
    return fields, lines


def read_parts(body: str, tokens: list[Token]) -> list[Part]:
    """Each heading and its text, after what comes before the first one."""
    headings = [
        (int(node.tag[1]), node.children[0].content, *node.map)
        for node in SyntaxTreeNode(tokens).children
        if node.type == "heading" and node.map is not None
    ]
    lines = body.split("\n")
    starts = [(0, "", 0, 0), *headings]
    ends = [*(start for _, _, start, _ in headings), len(lines)]
    return [
        Part(level, name, start + 1, COMMENT.sub("", "\n".join(lines[after:end])).strip())
        for (level, name, start, after), end in zip(starts, ends, strict=True)
    ]


def read_paragraphs(tokens: list[Token]) -> list[Paragraph]:
    """Every run of text, in the order of the file."""
    paragraphs = []
    for token in tokens:
        if token.type == "inline" and token.map is not None:
            # A break has no content of its own.
            inside = [
                (one.type, one.content or "\n" * one.type.endswith("break"))
                for one in token.children or []
            ]
            text = "".join(content for _, content in inside)
            prose = "".join(content for kind, content in inside if kind != "code_inline")
            paragraphs.append(Paragraph(token.map[0] + 1, text, prose))
    return paragraphs
