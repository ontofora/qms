# Architecture

The parts, what each is responsible for, and how they work together: enough to find where a change belongs, and what else it touches. How a part works inside is told in its code and comments.

## The parts

| Part         | Responsible for                                                        | Its interface                             |
| ------------ | ---------------------------------------------------------------------- | ----------------------------------------- |
| `src/format.ttl` | The format: the types, their fields and links, and every rule about them | the terms its first lines explain |
| `src/graph.ts` | RDF: runs the format with eyemind, and reads YAML. No other part knows of either | `check`, `readFormat`, `readYaml` |
| `src/document.ts` | One Markdown file: its fields, title, lead and sections, and their lines | `readDocument` |
| `src/tests.ts` | Test results, and what a test's name cites | `readTests`, `citedBy` |
| `src/index.ts` | The whole QMS: reads, relates and checks the documents. The package's interface | `readQms` |
| `src/print.ts`, `src/cli.ts` | The commands: what they print, and how they are called | `qms --help` |

## Across the parts

A document becomes facts, its tests more facts, and the format's rules turn these into findings. A rule about documents belongs in the format; code holds only what the format cannot see, which is files, lines and names of tests.

## What uses what

The tools read this from the code, so it is not written down here:

- `bun build src/index.ts --outdir dist/map --metafile-md=dist/map/modules.md`: then read "Full Module Graph" in `dist/map/modules.md`, for each file that `src/index.ts` reaches and what imports it.
