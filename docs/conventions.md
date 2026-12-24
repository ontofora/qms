# Conventions

How we design, name and write, where no check can enforce it. A review holds each change against it.

The rules come from looking back on finished work. One that a check can enforce becomes a check instead.

## Design

These follow John Ousterhout's *A Philosophy of Software Design*.

- A module, be it a function, a class, a file or a package, should hide considerable capability behind a small interface. When its interface is nearly as complex as its implementation, revisit the design.
- Each design decision is known to one module. When a change has to be made in several places, move what they share into one.
- Design exceptions away. Where you cannot, handle it inside the module, so that no caller has to know of it.
- Be consistent: what a reader learned in one place then holds in the next.
- After a change, the system should look as if it had been designed with that change in mind from the start, not patched.

## Names and comments

- A name should give a reader who sees it in isolation the right picture. When a good name is hard to find, revisit the design.
- One thing has one name: the glossary's, if it is there.
- A comment says what the code cannot: why, a unit, a limit, what a caller may count on. When it has to explain what the code does, make the code plainer.

## Writing

- A fact stands in one place, next to what it is about or likely to be looked at; elsewhere, link to it.
- Say what is, not what was: git remembers.
- Leave out what is obvious or the default, until someone got it wrong because it was not said.

## This project

Rules that hold only here. The sections above come from the template, which updates them.
NOTE: the above should probably move into a generic skill rather than being part of every project's conventions.md
