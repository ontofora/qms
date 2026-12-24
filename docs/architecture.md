# Architecture

The modules, what each is responsible for, and how they work together: enough to find where a change belongs, and what else it touches. How a module works inside is told in its code and comments.

## Flow across modules

`page` reads a file, `documents` holds it against its type, and `qms` relates it to the other documents and to the `results` of the tests. `text` and `guide` put that into words, and `cli` prints them.

A rule belongs where all that it needs is known:

- **about one document**, in its class in `documents`: its fields, sections and what it can be there for. `guide` tells these rules from the same classes, so a change to a type is a change to its class;
- **about how documents relate**, in `qms`: a broken rule is a fault. What is not wrong but still missing is a gap, `Qms.gap`.

What each may use of the others is listed in `tach.toml`, and `just check` holds them to it.

<!-- generated: `just fix` writes all from here on -->

## Files

| File | Responsible for |
| --- | --- |
| `src/ontofora_qms/__init__.py` | What was agreed about a product and why, checked and linked to the tests that verify it. |
| `src/ontofora_qms/cli.py` | The `qms` command: each subcommand reads the QMS, and prints what another module makes of it. |
| `src/ontofora_qms/documents.py` | What a document is: its types, and what makes one valid by itself. |
| `src/ontofora_qms/guide.py` | How to work with documents, and a template of each type, told from the models. |
| `src/ontofora_qms/page.py` | One Markdown file, whatever its type: its front matter, headings and paragraphs. |
| `src/ontofora_qms/qms.py` | The whole QMS of a project: how its documents and tests relate, and what is not covered. |
| `src/ontofora_qms/results.py` | The results of automated tests, and the IDs of documents that their names open with. |
| `src/ontofora_qms/text.py` | The QMS as text: little, as people and agents pay for each word they read. |

What uses what:

```mermaid
graph TD
    src/ontofora_qms/__init__.py --> src/ontofora_qms/qms.py
    src/ontofora_qms/__init__.py --> src/ontofora_qms/text.py
    src/ontofora_qms/cli.py --> src/ontofora_qms/documents.py
    src/ontofora_qms/cli.py --> src/ontofora_qms/guide.py
    src/ontofora_qms/cli.py --> src/ontofora_qms/qms.py
    src/ontofora_qms/cli.py --> src/ontofora_qms/text.py
    src/ontofora_qms/documents.py --> src/ontofora_qms/page.py
    src/ontofora_qms/guide.py --> src/ontofora_qms/documents.py
    src/ontofora_qms/guide.py --> src/ontofora_qms/qms.py
    src/ontofora_qms/qms.py --> src/ontofora_qms/documents.py
    src/ontofora_qms/qms.py --> src/ontofora_qms/page.py
    src/ontofora_qms/qms.py --> src/ontofora_qms/results.py
    src/ontofora_qms/results.py --> src/ontofora_qms/documents.py
    src/ontofora_qms/text.py --> src/ontofora_qms/documents.py
    src/ontofora_qms/text.py --> src/ontofora_qms/qms.py
```
