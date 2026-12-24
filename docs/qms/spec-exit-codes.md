---
status: active
because: [req-faults-located, req-release-held]
---

# The exit codes

A script or workflow that runs `qms` can rely on its exit code:

| Code | When |
| --- | --- |
| 0 | nothing is wrong |
| 1 | `check` found a fault, or with `--strict` something not covered; `show` was given an ID that does not exist or cannot be read |
| 2 | the command could not run: a wrong argument, no `docs/qms/`, or test results that cannot be read |
