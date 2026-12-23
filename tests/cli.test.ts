import { expect, test } from "bun:test";
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { main } from "../src/cli.ts";
import { doc, junit, project } from "./project.ts";

const documents = {
  "need-a": doc(["tags: [cli]"], "Need A", ""),
  "req-a": doc(["satisfies: need-a", "tags: [cli, level:system]"], "Requirement A"),
  "spec-a": doc(["meets: req-a", "status: draft"], "Spec A"),
};

function qms(root: string, ...args: string[]): { code: number; out: string } {
  const lines: string[] = [];
  const code = main(args, root, (line) => lines.push(line));
  return { code, out: lines.join("\n") };
}

test("req-context-at-hand: show gives a document, what it links to and what links to it", () => {
  const { code, out } = qms(project(documents), "show", "req-a");
  expect(code).toBe(0);
  expect(out).toBe(`docs/qms/req-a.md (requirement, #cli, #level:system)

# Requirement A

Lead of Requirement A.

## Verification

How.

satisfies need-a: Need A
  Lead of Need A.
met by spec-a: Spec A (draft)`);
});

test("req-gaps-named: show gives the tests, and what keeps a need from being covered", () => {
  const root = project(documents);
  writeFileSync(join(root, "results.xml"), junit({ "req-a: fails": "failure" }));
  expect(qms(root, "show", "need-a", "--results", join(root, "results.xml")).out).toEndWith(
    "not covered yet, because of: req-a",
  );
  expect(qms(root, "show", "req-a", "--results", join(root, "results.xml")).out).toEndWith(
    "automated test failed: req-a: fails\ndocs/qms/req-a.md:5: not covered: a test of it failed",
  );
});

test("req-context-at-hand: show gives no statement twice", () => {
  const { out } = qms(project(documents), "show", "need-a", "req-a", "spec-a");
  for (const lead of ["Need A", "Requirement A", "Spec A"])
    expect(out.split(`Lead of ${lead}.`)).toHaveLength(2);
});

test("show says which link or ID leads nowhere", () => {
  const root = project({ "req-a": doc(["satisfies: need-x"]) });
  expect(qms(root, "show", "req-a").out).toContain("satisfies need-x, which does not exist");
  expect(qms(root, "show", "need-x")).toEqual({
    code: 1,
    out: "no document has the ID need-x: `qms list` gives them all",
  });
});

test.each<[args: string[], ids: string[]]>([
  [[], ["need-a", "req-a", "spec-a"]],
  [["REQUIREMENT", "lead"], ["req-a"]],
  [
    ["--tag", "cli"],
    ["need-a", "req-a"],
  ],
  [["--tag", "cli", "--tag", "level:system"], ["req-a"]],
  [["nothing-like-it"], []],
])("list %p", (args, ids) => {
  const { out } = qms(project(documents), "list", ...args);
  expect(
    out
      .split("\n")
      .filter(Boolean)
      .map((line) => line.split(":")[0] ?? ""),
  ).toEqual(ids);
});

test("check fails on a fault, and not on what is not covered yet", () => {
  const sound = qms(project({ "need-a": doc([]) }), "check");
  expect(sound).toEqual({
    code: 0,
    out: "docs/qms/need-a.md:3: not covered: no requirement satisfies it\n1 documents, 0 of them drafts: 0 problems, 1 not covered\nWithout --results, whether tests cover them is not checked.",
  });
  const root = project({ "need-a": doc(["status: draft"]) });
  writeFileSync(join(root, "results.xml"), junit({ "req-gone: x": "" }));
  const { code, out } = qms(root, "check", "--results", join(root, "results.xml"));
  expect(code).toBe(1);
  expect(out).toStartWith(
    'tests:1: "req-gone: x" cites req-gone, which no requirement or specification has as its ID',
  );
});

test("help says what each type is for", () => {
  expect(qms(".", "--help").out).toContain(
    "req-<words>.md  requirement: What must hold, whatever the solution? satisfies: <need>, controls: <risk>",
  );
  expect(qms(".", "unknown").code).toBe(2);
});

test("a command that cannot run says why", () => {
  expect(qms("/nowhere", "list")).toEqual({
    code: 2,
    out: "qms: there is no docs/qms/ in /nowhere",
  });
  expect(qms(".", "check", "--result", "x").code).toBe(2);
});
