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

- The front matter is YAML, each field a text or a list of texts, so a number goes between quotes. A link is the ID of another document.
- `status` is `draft` or `retired`. Without it, the document is agreed: a person did so by merging it.
- `tags` are free, such as a component. A field that the format does not know is a fault, so that a misspelt link does not pass for a tag.
- An agreed requirement, specification, decision or test links to its reason: at least one need, risk, requirement or other document that is not retired.
- An agreed requirement has a section `## Verification`: how we will know that the product does what it says, written before the code.
- A test is for what no automated test can tell, so a person has to try it. It has a section `## Steps` that another person can repeat. Once tried, `outcome` is `passed` or `failed`, and `## Result` says what was seen, when and with which version. Until then, what it verifies is not covered.
- To repeat a test, update the same document: git keeps the earlier result. When what it tried has changed, remove `outcome` until someone tried it again.

The types, their fields and the rules are in `src/format.ttl`, which `qms --help` summarizes.
