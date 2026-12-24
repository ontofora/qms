---
status: draft
because: need-product-understood
---

# Each fault is reported where it is

The tool shall report each place where a document departs from the format that `qms --help` gives, with its file, its line and what is wrong.

## Verification

Each kind of fault, alone in a project, gives one message, at the line where a person would fix it. Several in one document are all given at once. A project with none gives no message.
