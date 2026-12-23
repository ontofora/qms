---
status: draft
satisfies: need-product-understood
tags: [check]
---

# Each fault in a document is reported where it is

The tool shall report each place where a document departs from [how one is written](spec-document-file.md), with its file, its line and what is wrong.

## Verification

Each of these, alone in a project, gives one message, at the line where a person would fix it: a link that leads to no document, or to one of the wrong type; a field that is unknown, empty, given twice or no text; another status; a missing title or lead; and an agreed document without a reason, or a requirement without a verification. A project with none of them gives no message.
