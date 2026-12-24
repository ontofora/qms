---
status: draft
because: need-product-understood
---

# The rules are pydantic models

What makes a document valid is stated once, by the pydantic model of its type.

## Background

The person who answers for the QMS has to be able to read and judge its rules, and `factory` can import them. A first version had them in SHACL and SPARQL, run by a reasoner. That read well too, but nothing needed linked data, and a misspelt name in a query gave a wrong answer instead of an error.
