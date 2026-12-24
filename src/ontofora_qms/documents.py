"""What a document is: its types, and what makes one valid by itself."""

import re
from dataclasses import dataclass
from typing import Annotated, ClassVar, Literal, get_args
lazy from collections.abc import Iterator

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, ValidationError

from ontofora_qms.page import SECTION, Part
lazy from ontofora_qms.page import Page


def as_list(value: object) -> object:
    """`because: need-x` is short for `because: [need-x]`."""
    return [value] if isinstance(value, str) else value


Status = Literal["draft", "active", "retired"]  # Only a person makes a document active.
Rating = Literal["low", "medium", "high"]
Name = Annotated[str, Field(pattern=r"^[^\s,]+$")]  # So that `a, b` is no name, but a list of two.
Names = Annotated[list[Name], BeforeValidator(as_list)]
Reasons = Annotated[Names, Field(min_length=1)]

BLANK = re.compile(
    r"\{[^{}]*\w[^{}]*\}"
)  # What `qms guide` leaves to fill in, and what belongs there.
LONGEST_PARAGRAPH = 300  # Characters: about three lines on a screen.
LONGEST_DOCUMENT = 3000  # About one page.


class FrontMatter(BaseModel):
    """The fields that every type has, and what a type says about itself.

    To change a type, change its class: `qms guide` and `qms check` follow. Its docstring is the
    question that such a document answers. Text in braces tells a writer what to put there.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    prefix: ClassVar[str]
    reasons: ClassVar[tuple[str, ...]] = ()  # The types that it can be there for, by prefix.
    title: ClassVar[str]
    statement: ClassVar[str]  # The words outside the braces are in every document of this type.
    sections: ClassVar[dict[str, str]] = {  # Those that it may have, and what each tells.
        "Background": "{Optional: what a reader has to know first, such as where this comes from.}"
    }
    covered_by: ClassVar[Literal["requirement", "test"] | None] = None  # Once it is active.
    waiver: ClassVar[str | None] = None  # The section that says why it may stay uncovered.

    status: Status
    because: Names = []  # The IDs of what it is there for.
    tags: Names = []


class Need(FrontMatter):
    """Why does someone want this?"""

    prefix = "need"
    title = "{What they want, in a few words}"
    statement = "As {who wants it}, I want {what, not how}, so that {what it is good for}."
    covered_by = "requirement"

    because: Annotated[Names, Field(max_length=0)] = []


class Risk(FrontMatter):
    """What could go wrong, and who is harmed?"""

    prefix = "risk"
    reasons = ("need",)
    title = "{What goes wrong, in a few words}"
    statement = "When {what happens}, {what goes wrong}, which harms {whom, and how}."
    sections = FrontMatter.sections | {
        "Acceptance": "{Optional: what of it remains, and why that is acceptable.}"
    }
    covered_by = "requirement"
    waiver = "Acceptance"

    severity: Rating  # noqa: V107 - people read it in the document.
    likelihood: Rating  # noqa: V107 - the same.


class Requirement(FrontMatter):
    """What must hold, whatever the solution?"""

    prefix = "req"
    reasons = ("need", "risk")
    title = "{What holds, in a few words}"
    statement = "{The product or part of it} shall {one thing that a test can show}."
    covered_by = "test"

    because: Reasons


class Specification(FrontMatter):
    """What exactly do others rely on, such as a file format or an interface?"""

    prefix = "spec"
    reasons = ("req",)
    title = "{What is specified, in a few words}"
    statement = (
        "{What it looks like or does, so exactly that a test can tell. Tables and code help.}"
    )
    covered_by = "test"

    because: Reasons


class Decision(FrontMatter):
    """Why this way and not another?"""

    prefix = "dec"
    reasons = ("need", "risk", "req", "spec")
    title = "{What was chosen, in a few words}"
    statement = "We {the one choice}, because {why}."
    sections = FrontMatter.sections | {
        "Alternatives": "{Optional: what else was weighed, and why not.}",
        "Consequences": "{Optional: what gets easier or harder, and what is put off.}",
    }

    because: Reasons


class Case(FrontMatter):
    """What should happen in one specific situation?"""

    prefix = "case"
    reasons = ("req", "spec")
    title = "{The situation, in a few words}"
    statement = "Given {the situation}, when {what happens}, then {what is to be seen}."
    covered_by = "test"

    because: Reasons


TYPES: dict[str, type[FrontMatter]] = {
    kind.prefix: kind for kind in (Need, Risk, Requirement, Specification, Decision, Case)
}
# A letter after the prefix, as `test_case_1__words` cites nothing.
ID = re.compile(rf"({'|'.join(TYPES)})-[a-z][a-z0-9]*(-[a-z0-9]+)*")


@dataclass(frozen=True)
class Document:
    """One statement about the product, and its reason."""

    id: str
    path: str
    front: FrontMatter
    page: Page

    @property
    def active(self) -> bool:
        """Whether a person signed it off, so that others may build on it."""
        return self.front.status == "active"

    @property
    def retired(self) -> bool:
        """Whether it no longer holds, and is only kept to be looked up."""
        return self.front.status == "retired"

    @property
    def searched(self) -> str:
        """The text in which words are looked for, in lower case."""
        return f"{self.id}\n{self.page.text}".lower()


def type_of(document_id: str) -> type[FrontMatter] | None:
    """The type that an ID starts with, or None when it is no ID."""
    return TYPES[found[1]] if (found := ID.fullmatch(document_id)) else None


def type_names(prefixes: tuple[str, ...]) -> str:
    """The types with these prefixes: `need or risk`."""
    return " or ".join(TYPES[prefix].__name__.lower() for prefix in prefixes)


def faults_in(page: Page, kind: type[FrontMatter]) -> Iterator[tuple[int, str]]:
    """The line and message of all that is wrong with the text of a page of this type."""
    yield from faults_in_statement(page, kind)
    yield from faults_in_headings(page)
    yield from faults_in_sections(page, kind)
    for paragraph in page.paragraphs:
        for blank in BLANK.finditer(paragraph.prose):
            message = f"fill in `{blank[0]}`, or delete the section if it is optional"
            line = paragraph.line + paragraph.prose.count("\n", 0, blank.start())
            yield line, f"{message}; braces that belong here are `code`"
        if (length := len(paragraph.text)) > LONGEST_PARAGRAPH:
            message = f"a paragraph of {length} characters, at most {LONGEST_PARAGRAPH}"
            yield paragraph.line, f"{message}: split it, or make it a list"
    if (length := len(page.text)) > LONGEST_DOCUMENT:
        message = f"a document of {length} characters, at most {LONGEST_DOCUMENT}"
        yield 1, f"{message}: does it state more than one thing?"


def faults_in_statement(page: Page, kind: type[FrontMatter]) -> Iterator[tuple[int, str]]:
    """It opens with one title, and under it states something in the words of its type."""
    before, title = page.parts[0], page.title
    if before.text or not re.search(r"\w", title.name):
        yield title.line, "after the front matter comes the title: `# A few words`"
    fixed = [words.strip(" ,.") for words in BLANK.split(kind.statement)]
    pattern = r"\b.*\b".join(re.escape(words) for words in fixed if words)
    plain = " ".join(re.sub(r"[*_]", "", title.text).split())  # However it is wrapped or marked.
    if not re.search(rf"\b{pattern}\b" if pattern else r"\w", plain, re.IGNORECASE):
        yield title.line, f"under the title comes: {kind.statement}"


def faults_in_headings(page: Page) -> Iterator[tuple[int, str]]:
    """There is one title, no level is skipped, and under each heading there is something."""
    end = Part(0, "", 0, "")
    for before, part, after in zip(
        page.parts, page.parts[1:], [*page.parts[2:], end], strict=False
    ):
        if part.level == 1 and part is not page.title:
            yield part.line, f"{part.heading} is a second title: a document states one thing"
        if part.level > max(before.level, 1) + 1:
            yield part.line, f"{part.heading} skips a level: `###` stands under a `##`"
        if part.level >= SECTION and not part.text and after.level <= part.level:
            yield part.line, f"{part.heading} is empty: fill it in, or delete it"


def faults_in_sections(page: Page, kind: type[FrontMatter]) -> Iterator[tuple[int, str]]:
    """Each section is one that the type has, and is there once."""
    seen: set[str] = set()
    for part in page.parts:
        if part.level == SECTION and part.name not in kind.sections:
            message = f"a {kind.__name__.lower()} has no section {part.heading}"
            yield part.line, f"{message}, only {', '.join(kind.sections)}; use `###` in those"
        if part.level == SECTION and part.name in seen:
            yield part.line, f"{part.heading} is there twice"
        seen.add(part.name)


def read_front(
    page: Page, kind: type[FrontMatter]
) -> tuple[FrontMatter | None, list[tuple[int, str]]]:
    """The fields of a page of this type, or the line and message of each that is wrong."""
    try:
        return kind.model_validate(page.fields), []
    except ValidationError as error:
        fields = [(str(one["loc"][0]), one["type"]) for one in error.errors(include_url=False)]
    return None, [
        (page.lines.get(field, 1), f"{field}: {in_our_words(kind, field, wrong)}")
        for field, wrong in fields
    ]


def in_our_words(kind: type[FrontMatter], field: str, error: str) -> str:
    """What to do about an error of pydantic's."""
    name = kind.__name__.lower()
    if error == "extra_forbidden":
        return f"a {name} has no such field, only {', '.join(kind.model_fields)}"
    if field == "because" and error == "too_long":
        return f"a {name} has none: it is the reason"
    if field == "because" and error in {"missing", "too_short"}:
        return f"is missing: which {type_names(kind.reasons)} is it there for?"
    if error in {"missing", "literal_error"}:
        return f"is one of {', '.join(get_args(kind.model_fields[field].annotation))}"
    return "is a word, or a list: [one, two]"
