---
status: draft
meets: req-gaps-named
---

# How an automated test cites a document

The name of an automated test, or of a group around it, opens with the ID of the requirement or specification that it verifies.

| Written as | Example | Cites |
| --- | --- | --- |
| text | `req-a, spec-b: a draft covers nothing` | `req-a` and `spec-b` |
| a group | `describe("req-a")` | `req-a`, for each test in it |
| an identifier | `test_req_a_covers_nothing` | `req-a`, or `req-a-covers` if that exists: the longest ID that fits |

- In text, an ID before `,` or `:` that no requirement or specification has is a fault. In an identifier nothing can tell an ID from a word, so there an unknown one cites nothing.
- Results are JUnit XML, given with `--results`. A test that failed before a retry passed has failed, and one that was skipped did not run.
