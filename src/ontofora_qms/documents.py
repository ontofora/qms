"""What a document is: its types, and what makes one valid.

Pydantic holds each file against the model of its type. A type's docstring is the question that such
a document answers.
"""

from dataclasses import dataclass
from functools import cached_property
from typing import ClassVar, Literal
lazy from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator


@dataclass(frozen=True)
class Page:
    """What a document's file says outside its front matter."""

    path: Path
    title: str
    statement: str  # The text between the title and the first section.
    sections: tuple[str, ...]  # Those with something in them.
    text: str  # All of it, the title too.


class Document(BaseModel):
    """One statement about the product, and its reason.

    A validator sees the valid fields above its own in `info.data`, and the status of every
    document, by ID, in `info.context`.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    prefix: ClassVar[str]
    reasons: ClassVar[tuple[str, ...]] = ()  # The types that it can be there for, by prefix.
    required_sections: ClassVar[tuple[str, ...]] = ()  # Once it is agreed.
    verified: ClassVar[bool] = False  # Whether automated tests have to show that it holds.

    status: Literal["draft", "retired"] | None = None  # None: agreed, as a person merged it.
    page: Page = Field(alias="")  # Not in the front matter, so under no name that a field has.
    tags: list[str] = []
    because: list[str] = Field(default=[], validate_default=True)  # What it is there for.

    @cached_property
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
    def page_is_complete(cls, page: Page, info: ValidationInfo) -> Page:
        """A draft has a title and a statement, and an agreed document its sections too."""
        if not page.title or not page.statement:
            message = "a document has a title, `# ...`, and under it what it states"
            raise ValueError(message)
        missing = [f"`## {name}`" for name in cls.required_sections if name not in page.sections]
        if missing and is_agreed(info):
            message = f"has no {' and no '.join(missing)}"
            raise ValueError(message)
        return page

    @field_validator("because")
    @classmethod
    def reasons_hold(cls, because: list[str], info: ValidationInfo[dict[str, object]]) -> list[str]:
        """An agreed document has a reason, and rests only on agreed ones."""
        if because and not cls.reasons:
            message = "a need has none: it is the reason"
            raise ValueError(message)
        wrong = []
        if cls.reasons and not because and is_agreed(info):
            wrong.append("is missing: what is it there for?")
        for target in because:
            if target not in info.context or target.partition("-")[0] not in cls.reasons:
                wrong.append(f"no {names(cls.reasons)} has the ID {target}")
            elif is_agreed(info) and info.context[target] in ("draft", "retired"):
                wrong.append(f"{target} is not agreed: {info.context[target]}")
        if wrong:
            raise ValueError("; ".join(wrong))
        return because


class Need(Document):
    """Why does someone want this?"""

    prefix = "need"


class Risk(Document):
    """What could go wrong, and who is harmed?"""

    prefix = "risk"
    reasons = ("need",)


class Requirement(Document):
    """What must hold, whatever the solution?"""

    prefix = "req"
    reasons = ("need", "risk")
    required_sections = ("Verification",)
    verified = True


class Specification(Document):
    """What exactly do others rely on, such as a file format?"""

    prefix = "spec"
    reasons = ("req",)
    verified = True


class Decision(Document):
    """Why this way and not another?"""

    prefix = "dec"
    reasons = ("need", "risk", "req", "spec", "dec")


class Test(Document):
    """What did a person try that no automated test can tell, and what did they see?"""

    prefix = "test"
    reasons = ("need", "req", "spec")
    required_sections = ("Steps",)
    outcome: Literal["passed", "failed"] | None = None  # None: still to be done.

    @field_validator("outcome")
    @classmethod
    def outcome_was_seen(cls, outcome: str | None, info: ValidationInfo) -> str | None:
        """An outcome comes with what was seen, when and with which version."""
        page = info.data.get("page")
        if outcome is not None and isinstance(page, Page) and "Result" not in page.sections:
            message = "comes with a `## Result` that says what was seen"
            raise ValueError(message)
        return outcome


TYPES: dict[str, type[Document]] = {
    kind.prefix: kind for kind in (Need, Risk, Requirement, Specification, Decision, Test)
}


def names(prefixes: tuple[str, ...]) -> str:
    """The types with these prefixes: `need or risk`."""
    return " or ".join(TYPES[prefix].__name__.lower() for prefix in prefixes)


def is_agreed(info: ValidationInfo) -> bool:
    """Whether the document that is being validated is agreed."""
    return info.data.get("status", "faulty") is None
