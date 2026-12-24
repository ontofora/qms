"""What a document is: its types, and what makes one valid.

Pydantic holds each file against the model of its type. A type's docstring is the question that such
a document answers.
"""

from dataclasses import dataclass
from typing import Annotated, ClassVar, Literal, Self
lazy from pathlib import Path

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    ValidationInfo,
    field_validator,
    model_validator,
)


@dataclass(frozen=True)
class Page:
    """What a document's file says outside its front matter."""

    path: Path
    title: str
    statement: str  # The text between the title and the first section.
    sections: tuple[str, ...]  # Those with something in them.
    text: str  # All of it, the title too.


def id_of(*prefixes: str) -> AfterValidator:
    """A link: the ID of a document with one of these prefixes, agreed if this one is agreed."""

    def check(target: str, info: ValidationInfo) -> str:
        assert isinstance(info.context, dict)  # noqa: S101 - read_qms gives the status of each ID.
        statuses = info.context
        if target not in statuses or target.partition("-")[0] not in prefixes:
            *names, last = (TYPES[prefix].__name__.lower() for prefix in prefixes)
            message = f"no {', '.join(names)}{' or ' if names else ''}{last} has the ID {target}"
            raise ValueError(message)
        # `data` holds the fields above this one that are valid.
        if info.data.get("status", "faulty") is None and statuses[target] is not None:
            message = f"{target} is not agreed: {statuses[target]}"
            raise ValueError(message)
        return target

    return AfterValidator(check)


class Document(BaseModel):
    """One statement about the product, and its reason."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    prefix: ClassVar[str]
    sections: ClassVar[tuple[str, ...]] = ()  # Those that an agreed one has.

    page: Page
    status: Literal["draft", "retired"] | None = None  # None: agreed, as a person merged it.
    tags: list[str] = []
    because: list[str] = []  # What it is there for. Each type says what that may be.

    @property
    def id(self) -> str:
        """The name of its file, which starts with the prefix of its type."""
        return self.page.path.stem

    @field_validator("tags", "because", mode="before")
    @classmethod
    def one_is_a_list_too(cls, value: object) -> object:
        """`because: need-x` is short for `because: [need-x]`."""
        return [value] if isinstance(value, str) else value

    @field_validator("page")
    @classmethod
    def says_something(cls, page: Page) -> Page:
        """A document has a title and a statement, a draft too."""
        if not page.title or not page.statement:
            message = "a document has a title, `# ...`, and under it what it states"
            raise ValueError(message)
        return page

    @model_validator(mode="after")
    def agreed_is_complete(self) -> Self:
        """A draft may lack its reason or a section; what others build on may not."""
        missing = [f"`## {name}`" for name in self.sections if name not in self.page.sections]
        if not self.because and not isinstance(self, Need):
            missing.insert(0, "`because`, what it is there for")
        if missing and self.status is None:
            message = f"has no {' and no '.join(missing)}"
            raise ValueError(message)
        return self


class Need(Document):
    """Why does someone want this?"""

    prefix = "need"
    because: list[Annotated[str, id_of("need")]] = []


class Risk(Document):
    """What could go wrong, and who is harmed?"""

    prefix = "risk"
    because: list[Annotated[str, id_of("need")]] = []


class Requirement(Document):
    """What must hold, whatever the solution?"""

    prefix = "req"
    sections = ("Verification",)  # How we will know that it holds, written before the code.
    because: list[Annotated[str, id_of("need", "risk")]] = []


class Specification(Document):
    """What exactly do others rely on, such as a file format?"""

    prefix = "spec"
    because: list[Annotated[str, id_of("req")]] = []


class Decision(Document):
    """Why this way and not another?"""

    prefix = "dec"
    because: list[Annotated[str, id_of("need", "risk", "req", "spec", "dec")]] = []


class Test(Document):
    """What did a person try that no automated test can tell, and what did they see?"""

    prefix = "test"
    sections = ("Steps",)
    because: list[Annotated[str, id_of("need", "req", "spec")]] = []
    outcome: Literal["passed", "failed"] | None = None  # None: still to be done.

    @model_validator(mode="after")
    def outcome_was_seen(self) -> Self:
        """An outcome comes with what was seen, when and with which version."""
        if self.outcome and "Result" not in self.page.sections:
            message = "has an outcome, but no `## Result` with what was seen"
            raise ValueError(message)
        return self


TYPES: dict[str, type[Document]] = {
    kind.prefix: kind for kind in (Need, Risk, Requirement, Specification, Decision, Test)
}
