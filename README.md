# qms

Links why a product exists to the tests that prove it.

Needs, risks, requirements, specifications, decisions and tests by a person are short Markdown files, kept in git. One command checks them and shows, for each need, what covers it and whether the tests agree: evidence to hand over, not a promise.

## Use

```sh
bun add @ontofora/qms
```

```sh
bunx qms --help              # the commands, and what each type of document is for
bunx qms list                # the ID and title of every document
bunx qms show req-x          # one document, with what surrounds it
bunx qms check               # what is wrong, and what is not covered yet
```

The documents stay plain files, so they work without this tool too: [how one is written](docs/qms/spec-document-file.md), and [how an automated test cites one](docs/qms/spec-test-name.md). [docs/qms](docs/qms) holds this project's own.

## Work on it

With [mise](https://mise.jdx.dev/getting-started.html) activated in your shell:

```sh
mise trust && mise install
just setup
just ci
```

To release, run `just release`: it says what comes next. Before the first release, read the comments in `.github/workflows/release.yml`: a registry may have to trust this repository.
