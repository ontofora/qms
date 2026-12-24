# Glossary

The words that mean something particular in this project, without implementation details. Code, documents and commits use them.

**QMS**:
What was agreed about a product and why, as linked **documents**, with evidence showing that it holds. Short for quality management system.

**Document**:
One statement about the product, in a file of its own: a **need**, **risk**, **requirement**, **specification**, **decision** or **case**.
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
NOTE: making this verifiable (e.g., using TLA+) is a future effort

**Decision**:
Why this way was chosen and not another.

**Case**:
What is expected, given some input or actions: one example that a **requirement** or **specification** has to get right, agreed in words before a test shows it.
_Avoid_: test, protocol

**Active**:
Said of a **document** that a person signed off, so that others may build on it. A draft is not active yet, and a retired one no longer is.
_Avoid_: accepted, agreed, approved, holds

**Covered**:
Said of an **active** **document** when all that it is there for is active, and it has what its type asks for: a **need** or **risk** an active **requirement**, or a risk the reason why it may remain; a requirement, **specification** or **case** a test that passes. It says that nothing is missing, not that the tests are good ones: a person judges that.
_Avoid_: verified, proven

**Gap**:
Why an **active** **document** is not **covered**. It holds up a release, not the work.

**Fault**:
Where a **document** or the name of a test is written wrongly.
_Avoid_: error, problem, violation

**Cite**:
What an automated test does when its name opens with the ID of the **document** that it verifies: a **requirement**, directly or through a **case**, or a **specification**.
