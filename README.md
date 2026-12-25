# ontofora-qms

[![ci](https://github.com/ontofora/qms/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ontofora/qms/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/ontofora-qms)](https://pypi.org/project/ontofora-qms/)

Links why a product exists to the tests that prove it

## Use

What was agreed about a product, and why, is written down in short Markdown files in `docs/qms/`. A person signs each off, and tests name the ones that they verify.

```sh
qms guide               # how it works, from an idea to its proof
qms guide req           # a template of a requirement, to fill in
qms list                # the documents by type; narrow it with a type, --tag, --status, --search
qms show req-x          # one in full, and what comes before and after it
qms check tests.xml     # what is written wrongly, and what no passing test covers
```

This repository uses it on itself: `uv run qms list`.

### Add it to a project

In any language, pin it in the project's `mise.toml`. It runs in an environment of its own, so the project needs no Python 3.15:

```toml
[tools]
uv = "latest"
"pypi:ontofora-qms" = { version = "latest", python = "3.15" }
```

- Let the tests write JUnit XML, and run `qms check <junit.xml>` in CI. Before a release, `qms check --strict <junit.xml>` also fails on what is not covered.
- Tell agents in `AGENTS.md`: "What was agreed, and why: `qms list`. Before you write a document or name a test: `qms guide`."
- Protect `main`, so that a merge shows which person signed a document off.

To try it without installing: `uvx --from ontofora-qms qms guide`.

### Use it from Python

For example to put what was agreed in an agent's context:

```python
from pathlib import Path

from ontofora_qms import overview, read_qms

qms = read_qms(Path())
print(overview(qms, qms.find(status="active")))
```

## Work on it

With [mise](https://mise.jdx.dev/getting-started.html) activated in your shell:

```sh
mise trust && mise install
just setup
just ci
```

To release, run `just release`: it says what comes next. Before the first release, read the comments in `.github/workflows/release.yml`: a registry may have to trust this repository.
