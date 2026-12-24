"""How to work with documents, and a template of each type, told from the models."""

from typing import get_args

from ontofora_qms.documents import (
    LONGEST_DOCUMENT,
    LONGEST_PARAGRAPH,
    TYPES,
    FrontMatter,
    type_names,
)
from ontofora_qms.qms import FOLDER

GUIDE = """\
Each document states one thing that was agreed about the product, and why. It is a Markdown file
in {folder}/, named and identified by its type and a few words, such as `req-late-fee.md`.

{types}

From idea to proof:
  1. Look for what is there: `qms list --search "late fee"`, then `qms show req-late-fee`.
  2. Draft what is missing, a need first: `qms guide need > {folder}/need-fair-fees.md`.
     Replace each {{...}} by what it asks for, and delete the optional sections that you do not use.
  3. A person signs it off with `status: active`, and merges it. Agents only write drafts,
     and propose a change to an active document instead of bending it to the code.
  4. Name a test after the requirement, specification or case that it verifies:
     `req-late-fee: words`, or `test_req_late_fee__words`. In Rust, name a module around the
     tests: `mod req_late_fee__`. In code, put the ID in a comment where a change would break
     what was agreed and a reader of the code is likely to see it.
  5. `qms check <junit.xml>` names what is wrong, and which active documents are not covered.
     With --strict, for a release, it fails on those too.
  6. What no longer holds gets `status: retired`: lists leave it out.

An active document is covered, so ready for a release, when everything in its `because` is active
too, and it has what its type asks for above (e.g., a need has an active requirement, and a
requirement has tests, its own or those of its cases, that all pass).

Write clearly, concisely and well-formatted: short paragraphs, lists, tables, `code`, **bold**, etc.
A paragraph has at most {p} characters, a document {d}: longer ones typically state two things."""


def guide() -> str:
    """The types, and the way from an idea to its proof."""
    types = []
    for prefix, kind in TYPES.items():
        reasons = f" Because of a {type_names(kind.reasons)}." if kind.reasons else ""
        waiver = f" or its `## {kind.waiver}`" if kind.waiver is not None else ""
        covered = f" Covered by a {kind.covered_by}{waiver}." if kind.covered_by else ""
        types.append(f"  {prefix:5} {kind.__doc__}{reasons}{covered}")
    return GUIDE.format(
        folder=FOLDER.as_posix(),
        types="\n".join(types),
        p=LONGEST_PARAGRAPH,
        d=LONGEST_DOCUMENT,
    )


def template(kind: type[FrontMatter]) -> str:
    """A document of this type, with in braces what to write there."""
    fields = ["status: draft"]
    if kind.reasons:
        optional = "" if kind.model_fields["because"].is_required() else "optional: "
        fields.append(f"because:  # {optional}the ID of a {type_names(kind.reasons)}, or a [list]")
    for name, field in kind.model_fields.items():
        if name not in FrontMatter.model_fields:
            fields.append(f"{name}:  # {' or '.join(get_args(field.annotation))}")
    parts = [f"# {kind.title}", kind.statement]
    parts += [f"## {name}\n\n{guidance}" for name, guidance in kind.sections.items()]
    return "\n".join(["---", *fields, "---", "", "\n\n".join(parts)])
