---
status: draft
meets: req-gaps-named
---

# How a test cites a document

The name of a test opens with the ID of the requirement or specification that it verifies, or with several.

| Written as    | Example                                 |
| ------------- | --------------------------------------- |
| text          | `req-a, spec-b: a draft covers nothing` |
| an identifier | `test_req_a_covers_nothing`             |

- In an identifier, `_` stands for `-`. The longest ID that exists counts.
- Results are JUnit XML, given with `--results`. A test that failed before a retry passed has failed, and one that was skipped did not run.
- A name that opens like an ID that no requirement or specification has is a fault. Any other name cites nothing, which is fine.
