# Glossary

The words that mean something particular in this project, without implementation details. Code, documents and commits use them.

**QMS**:
What was agreed about a product and why, as linked **documents**, with what shows that it holds. Short for quality management system.

**Document**:
One statement about the product, in a file of its own: a **need**, **risk**, **requirement**, **specification**, **decision** or **test**.
_Avoid_: record, entry, item

**Need**:
Why someone wants something, in their words.
_Avoid_: goal, user story

**Risk**:
What could go wrong, and who is harmed by it.

**Requirement**:
What must hold for a **need** to be met or a **risk** to be controlled, whatever the solution.

**Specification**:
What exactly others rely on, such as a file format or an interface. If it and the code disagree, the code is wrong.
_Avoid_: spec for the plan of a piece of work

**Decision**:
Why this way was chosen and not another.

**Test**:
What a person did to find out whether something holds that no automated test can tell, and what they saw.
_Avoid_: test case, protocol

**Agreed**:
Said of a **document** that a person merged, so that others may build on it. A draft is not agreed yet, and a retired one no longer is.
_Avoid_: accepted, approved, active, holds

**Covered**:
Said of an **agreed** **need** or **risk** when an agreed **requirement** is there for it, and of an agreed requirement or **specification** when a test verifies it, by a person or automated; and only while no test of it failed or is still to be done. It says that nothing is missing, not that the tests are good ones: a person judges that.
_Avoid_: verified, proven

**Gap**:
Why an **agreed** **document** is not **covered**.

**Fault**:
Where a **document** or the name of a test is written wrongly.
_Avoid_: error, problem, violation

**Cite**:
What an automated test does when its name opens with the ID of the **document** that it verifies.
