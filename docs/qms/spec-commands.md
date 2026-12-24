---
status: active
because: [req-agreed-found, req-context-at-hand, req-faults-located, req-format-told, req-gaps-named, req-release-held]
---

# The commands

Each command works on `docs/qms/` in the current folder, changes nothing and prints plain text.

| Command | Prints |
| --- | --- |
| `qms list [TYPE] [--status STATUS] [--tag TAG] [--search WORDS]` | the number of documents of each type, and each in one line: ID, title, status unless active, and tags |
| `qms show ID...` | each document in full, then the ID and title of all that it rests on and all that rests on it |
| `qms check [JUNIT_XML]... [--strict]` | each fault with its file and line, or the test that has it, then each active document that is not covered, then the totals |
| `qms guide [TYPE]` | how to work with documents, or a template of one type |
| `qms --version` | the version |

- `list` gives at most ten of each type, or all when a TYPE is given. The options narrow it together, and a document has to have every one of the WORDS.
- Retired documents are left out by `list`, unless the STATUS is `retired`, and from what rests on a document in `show`.
- `list` and `show` name the files that they leave out because they cannot be read.
- Without test results, `check` does not say which tests are missing.
