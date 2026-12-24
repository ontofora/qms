---
status: active
because: [need-product-understood, need-audit-trail]
---

# Only a person signs off

We let agents write drafts, and only a person makes a document `active`, because what nobody has read was not agreed.

## Consequences

The tool cannot tell who changed a status: a protected merge has to show that.
NOTE: if agents set `active` status themselves unprompted, or don't set status back to `draft` when editing the contents, we may have to revisit this.
