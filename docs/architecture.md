# Architecture

The parts, what each is responsible for, and how they work together: enough to find where a change belongs, and what else it touches. How a part works inside is told in its code and comments.

## The parts

| Part | Responsible for | Its interface |
| --- | --- | --- |
| `documents.py` | What a document is: the types, and every rule that makes one valid | the models |
| `files.py` | One Markdown file: its fields, title, statement and sections, and their lines | `read_file` |
| `results.py` | Test results, and what a test's name cites | `read_results` |
| `qms.py` | The whole QMS: reads and relates the documents, finds faults and gaps | `read_qms`, `Qms` |
| `text.py`, `cli.py` | What is printed for people and agents, and the command | `overview`, `full`, `search`; `qms --help` |

They are in `src/ontofora_qms/`.

## Across the parts

A rule about one document belongs to its model, where pydantic finds every breach at once, and from which `qms --help` tells it. What needs the other documents or the tests, and is not wrong but missing, is a gap: `Qms.gap`.

## What uses what

The tools read this from the code, so it is not written down here:

- `uv run tach map`: the Python files, and what each imports. Once `tach.toml` has modules, `just check` holds them to what they may use, and `uv run tach show --mermaid -o -` draws them.
