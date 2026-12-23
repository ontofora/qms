import { expect, test } from "bun:test";
import { assert, property, string } from "fast-check";
import { greet } from "../src/index.ts";

test.each([
  ["Ada", false, "Hello, Ada."],
  ["Ada", true, "HELLO, ADA."],
  ["  ", false, "Hello, world."],
])("greet(%p, shout: %p)", (name, shout, expected) => {
  expect(greet(name, { shout })).toBe(expected);
});

test("a greeting is quiet unless asked", () => {
  expect(greet("Ada")).toBe("Hello, Ada.");
});

test("shouting changes only the case", () =>
  assert(property(string(), (name) => greet(name, { shout: true }) === greet(name).toUpperCase())));
