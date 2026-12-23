---
status: draft
meets: [req-faults-located, req-context-at-hand]
---

# How a document is written

A document is a Markdown file directly in `docs/qms/`. Its name, without `.md`, is its ID: the prefix of its type and lower-case words, joined by `-`.

```md
---
satisfies: need-a
tags: [cli]
---

# The title

The lead: what the document states.

## Background

Any sections.
```

- The front matter is YAML, each field a text or a list of texts. A link is the ID of another document.
- `status` is `draft` or `retired`. Without it, the document holds: it was agreed when a person merged it.
- `tags` are free, such as a component. A field that the format does not know is a fault, so that a misspelt link does not pass for a tag.
- A requirement that holds has a section `## Verification`: how we will know that it holds, written before the code.

The types, their fields and the rules are in `src/format.ttl`, which `qms --help` summarizes.
