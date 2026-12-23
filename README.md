# @ontofora/qms

Links why a product exists to the tests that prove it.

Needs, risks, requirements and decisions are short Markdown files, kept in git. One command checks them and shows, for each need, what covers it and whether that was verified: proof to hand over, not a promise.

## Use

```sh
bun add @ontofora/qms
```

```ts
import { greet } from "@ontofora/qms";

greet("Ada"); // "Hello, Ada."
```

## Work on it

With [mise](https://mise.jdx.dev/getting-started.html) activated in your shell:

```sh
mise trust && mise install
just setup
just ci
```

To release, run `just release`: it says what comes next. Before the first release, read the comments in `.github/workflows/release.yml`: a registry may have to trust this repository.
