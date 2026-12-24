# AGENTS.md

ontofora-qms: Links why a product exists to the tests that prove it

## Map

| Where | Holds |
| --- | --- |
| `src/`, `tests/` | the code, and its tests |
| `docs/glossary.md` | the project's ubiquitous language |
| `docs/architecture.md` | the module map and their responsibilities |
| `docs/conventions.md` | how to design, name and write |
| `docs/qms/` | the quality management system documents; use as `uv run qms --help` |
| `justfile`, `prek.toml` | the commands, and the checks |

## Rules

- People own every merge and every version tag: pushing `vX.Y.Z` [semver](https://semver.org/) releases.
- Use [Conventional Commit](https://www.conventionalcommits.org) messages: the changelog and the next version come from it.
- A new clone or worktree first needs `mise install && just setup`. Where `just` is not found, put `mise exec --` before a command.
- `just` lists the commands. Use `just check` regularly, `just ci` before you push.
- `just check` lists every `NOTE:`, which a person left. Resolve one when it concerns your change, then delete it; never write one.
- Where a check is wrong about a line, suppress it on that line alone, with the reason.
- Where a rule holds for any input, test it with hypothesis.
