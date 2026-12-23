---
status: draft
satisfies: need-agreed-context
tags: [check]
---

# Each fault in a document is reported where it is

`qms check` shall report each place where a document departs from the format, with its file, its line and what is wrong.

## Verification

For each way to get a document wrong that the format knows, a project with exactly that fault gives one message, at the line where a person would fix it. A project without faults gives none.
