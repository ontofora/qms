---
status: active
because: need-product-understood
---

# The rules are Python classes

We state what a type of document is once, in its pydantic class, because the person who answers for the QMS has to be able to read, judge and change it, and `factory` can import it.

## Alternatives

SHACL and SPARQL, run by a reasoner. They read well too, but nothing needed linked data, and a misspelt name in a query gave a wrong answer instead of an error.
