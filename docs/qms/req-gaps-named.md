---
status: draft
satisfies: need-shown-to-hold
tags: [check]
---

# What is not covered yet is named

`qms check` shall name each document that nothing covers, and `qms show` the documents that keep a need or a risk from being covered.

## Verification

A need with two requirements, of which one has a passing test and the other none, counts as not covered because of the second. Once that one has a passing test too, nothing is named. A failed test, a draft and a retired document cover nothing.
