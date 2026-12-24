# ontofora-qms

Links why a product exists to the tests that prove it

## Use

What was agreed about a product, and why, is written down in short Markdown files in `docs/qms/`: only what a good agent would guess wrong from the code. A person agrees to one by merging it.

```sh
uvx --from ontofora-qms qms --help            # how a document is written, and how a test cites one
uvx --from ontofora-qms qms show              # every document, one line each
uvx --from ontofora-qms qms show req-x        # one, with what surrounds it
uvx --from ontofora-qms qms check --results tests.xml   # what is wrong, and what no test verifies
```

An agent finds it all when its `AGENTS.md` says so: "What was agreed about this product, and why: `qms show`. Name a test after the requirement that it verifies."

Python code can have the same, for example to put it in an agent's context:

```python
from pathlib import Path

from ontofora_qms import overview, read_qms

print(overview(read_qms(Path(), [Path("tests.xml")])))
```

## Work on it

With [mise](https://mise.jdx.dev/getting-started.html) activated in your shell:

```sh
mise trust && mise install
just setup
just ci
```

To release, run `just release`: it says what comes next. Before the first release, read the comments in `.github/workflows/release.yml`: a registry may have to trust this repository.
