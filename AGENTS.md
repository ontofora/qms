# AGENTS.md

@ontofora/qms: Links why a product exists to the tests that prove it

## Map

| Where | Holds |
| --- | --- |
| `src/`, `tests/` | the code, and its tests |
| [docs/architecture.md](docs/architecture.md) | the parts, and what each is responsible for: read it before a change that touches more than one, and update it when a responsibility moves |
| [docs/glossary.md](docs/glossary.md) | the project's words: use them, and add one that the work brings up |
| [docs/conventions.md](docs/conventions.md) | how to design, name and write: read it before you do any of these or review a change |
| `justfile`, `prek.toml` | the commands, and the checks |

## Rules

- People own every merge and every version tag: pushing `vX.Y.Z` releases.
- A new clone or worktree first needs `mise install && just setup`. Where `just` is not found, put `mise exec --` before a command, `git commit` too.
- `just` lists the commands. After a change, run `just fix` and `just test`; before you push, `just ci`, which is what CI runs. `just check` only reads.
- `just check` lists every `NOTE:`, which a person left. Resolve one when it concerns your change, then delete it; never write one.
- Where a check is wrong about a line, suppress it on that line alone, with the reason.
- A commit message is a [Conventional Commit](https://www.conventionalcommits.org): the changelog and the next version come from it.

## TypeScript

- What is published runs in node too.
- A command is an executable `src/cli.ts`, named in `package.json` by `"bin": { "<command>": "./src/cli.ts" }` and in `exports`, as the build starts from those.
- After `bun add`, change the version it wrote to `latest` and run `bun install`: `bun.lock` holds it. Keep the version of what a published package needs to run: its users do not get the lock file.
- Where a rule holds for any input, test it with fast-check.
