---
status: active
because: [req-faults-located, req-format-told]
---

# The format of a document

A document is a Markdown file `docs/qms/ID.md`. The ID is the prefix of a type, a word that starts with a letter, and maybe more: lower-case letters and digits, joined by `-`. The rest of the format follows from its type:

| Prefix | `because` names | Other fields | Statement has | Sections |
| --- | --- | --- | --- | --- |
| `need` | nothing | none | As, I want, so that | Background |
| `risk` | need, nothing | severity, likelihood | When, which harms | Background, Acceptance |
| `req` | need, risk | none | shall | Background |
| `spec` | req | none | any words | Background |
| `dec` | need, risk, req, spec | none | We, because | Background, Alternatives, Consequences |
| `case` | req, spec | none | Given, when, then | Background |

- **Front matter** comes first, as YAML. `status` is `draft`, `active` or `retired`. `because` and the optional `tags` hold one name or a list. `severity` and `likelihood` are `low`, `medium` or `high`.
- **One title**, `# ...`, comes next, and under it the statement, which has the words above in that order.
- **Sections**, `## ...`, are optional, there once and not empty. Any structure goes under them, from `###` down.
- **Nothing is left to fill in**: `{...}` stands only in `code`.
- **It is short**: a paragraph, list item or table cell has at most 300 characters, and the file 3000.
