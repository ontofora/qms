"""The `qms` command: each subcommand reads the QMS, and prints what another module makes of it."""

from enum import StrEnum
from importlib.metadata import version
from pathlib import Path
from typing import Annotated

import typer

from ontofora_qms import text
from ontofora_qms.documents import TYPES, Status
from ontofora_qms.guide import guide, template
from ontofora_qms.qms import Qms, read_qms

Prefix = StrEnum("Prefix", list(TYPES))

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    rich_markup_mode=None,  # Plain text costs an agent fewer tokens.
    pretty_exceptions_enable=False,
)


def print_version(asked: bool) -> None:  # noqa: FBT001 - Typer passes it by position.
    """Print the version and stop, when asked."""
    if asked:
        typer.echo(version("ontofora-qms"))
        raise typer.Exit


@app.callback(help="What was agreed about a product and why, and whether tests show that it holds.")
def main(
    *,
    _version: Annotated[
        bool,
        typer.Option("--version", callback=print_version, is_eager=True, help="Print the version."),
    ] = False,
) -> None:
    """Take the options that come before a command."""


def read(results: list[Path] | None = None) -> Qms:
    """The QMS of the project in the current folder, or exit code 2."""
    try:
        return read_qms(Path(), results)
    except (OSError, ValueError) as error:
        typer.echo(f"qms: {error}", err=True)
        raise typer.Exit(2) from error


@app.command("list")
def list_documents(
    kind: Annotated[
        Prefix | None, typer.Argument(metavar="TYPE", help="All of this type, such as req.")
    ] = None,
    *,
    status: Annotated[Status | None, typer.Option(help="Only these.")] = None,
    tag: Annotated[str | None, typer.Option(help="Only those with this tag.")] = None,
    search: Annotated[str, typer.Option(metavar="WORDS", help="Only those with each word.")] = "",
) -> None:
    """The documents by type, one line each. Retired ones only with `--status retired`."""
    qms = read()
    found = qms.find(kind, status, tag, search)
    typer.echo(text.overview(qms, found, text.MOST if kind is None else None))


@app.command()
def show(ids: Annotated[list[str], typer.Argument(metavar="ID", help="Such as req-x.")]) -> None:
    """One document in full, and what comes before and after it."""
    qms = read()
    for name in (Path(one).stem for one in ids):  # A path too, as `check` prints those.
        if name not in qms.documents:
            typer.echo(text.missing(qms, name), err=True)
            raise typer.Exit(1)
        typer.echo(text.full(qms, qms.documents[name]))


@app.command()
def check(
    results: Annotated[
        list[Path] | None,
        typer.Argument(
            metavar="JUNIT_XML", exists=True, dir_okay=False, help="Results of the tests."
        ),
    ] = None,
    *,
    strict: Annotated[bool, typer.Option("--strict", help="Fail on what is not covered.")] = False,
) -> None:
    """What is written wrongly (exit code 1), and what is not covered."""
    if strict and results is None:
        message = "--strict needs the results of the tests"
        raise typer.BadParameter(message)
    qms = read(results)
    typer.echo(text.report(qms))
    raise typer.Exit(1 if qms.faults or (strict and qms.gaps) else 0)


@app.command("guide")
def print_guide(
    kind: Annotated[Prefix | None, typer.Argument(metavar="TYPE")] = None,
) -> None:
    """How to work with documents, or a template of one type."""
    typer.echo(guide() if kind is None else template(TYPES[kind]))
