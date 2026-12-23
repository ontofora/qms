import { expect, test } from "bun:test";
import { assert, dictionary, property, string } from "fast-check";
import { readDocument } from "../src/document.ts";
import { readQms } from "../src/index.ts";
import { doc, junit, project } from "./project.ts";

const need = doc([]);
const messages = (documents: Record<string, string>, results?: string): string[] =>
  readQms(project(documents), results === undefined ? [] : [results]).findings.map(
    ({ file, line, message }) => `${file.replace("docs/qms/", "")}:${line}: ${message}`,
  );

test("req-faults-located, spec-document-file: sound documents have no fault", () => {
  const documents = {
    "need-a": need,
    "need-b": doc(["parent: need-a", "status: draft"]),
    "risk-a": doc(["threatens: [need-a, need-b]", "tags: [cli, level:system]"]),
    "req-a": doc(["satisfies:", "  - need-a", "controls: risk-a # why"]),
    "spec-a": doc(["meets: req-a", "related: need-b"]),
    "dec-a": doc(["decides: [req-a, risk-a]"]),
    "dec-b": doc(["status: retired"]),
    "dec-c": `\uFEFF${doc(["status: draft"])}`,
    "dec-d": doc(["status: draft"]).replaceAll("\n", "\r\n"),
  };
  expect(messages(documents)).toEqual([]);
});

test.each<[fault: string, name: string, text: string, message: string]>([
  [
    "a link to nothing",
    "req-a",
    doc(["satisfies: need-x"]),
    "2: satisfies: no need has this ID: need-x",
  ],
  [
    "a link to another type",
    "req-a",
    doc(["controls: need-a"]),
    "2: controls: no risk has this ID: need-a",
  ],
  [
    "a link that is no ID",
    "req-a",
    doc(["satisfies: need a"]),
    "2: satisfies: no need has this ID: need a",
  ],
  [
    "a misspelt field",
    "req-a",
    doc(["satisfies: need-a", "satisfied: need-a"]),
    "3: satisfied: is no field of this type of document: need-a",
  ],
  [
    "a field of another type",
    "dec-a",
    doc(["satisfies: need-a"]),
    "2: satisfies: is no field of this type of document: need-a",
  ],
  [
    "another status",
    "dec-a",
    doc(["status: accepted"]),
    "2: status: is draft or retired, or left out when the document is agreed: accepted",
  ],
  [
    "two statuses",
    "dec-a",
    doc(["status: [draft, retired]"]),
    "2: status: is given more than once",
  ],
  ["an empty field", "dec-a", doc(["tags: [cli]", "decides:"]), "3: decides: has no value"],
  [
    "a nested field",
    "dec-a",
    doc(["decides:", "  first: need-a"]),
    "2: decides: is no text or list of texts: a number goes between quotes",
  ],
  [
    "a field given twice",
    "dec-a",
    doc(["tags: a", "tags: b"]),
    '3: front matter: the key "tags" is used twice',
  ],
  [
    "no title",
    "dec-a",
    "---\nstatus: draft\n---\nText.\n",
    "4: has no title: a line that starts with `# `",
  ],
  [
    "no lead",
    "dec-a",
    "---\nstatus: draft\n---\n# Title\n\n## Options\n\nText.\n",
    "4: has no text under its title that says what it states",
  ],
  [
    "a link as a path",
    "req-a",
    doc(["satisfies: ./need-a"]),
    "2: satisfies: no need has this ID: ./need-a",
  ],
  [
    "a number",
    "need-b",
    doc(["status: draft", "tags: [1.10]"]),
    "3: tags: is no text or list of texts: a number goes between quotes",
  ],
  [
    "what the tool itself states",
    "need-b",
    doc(["status: draft", "coveredBy: me"]),
    "3: coveredBy: is no field of this type of document: me",
  ],
  [
    "a title as a field",
    "need-b",
    "---\nstatus: draft\ntitle: B\n---\n# B\n\nLead.\n",
    "3: title: is no field of this type of document: B",
  ],
  [
    "a specification without a reason",
    "spec-a",
    doc([]),
    "3: meets no requirement that still stands",
  ],
  [
    "a test without a reason",
    "test-a",
    doc([], "Title", "\n## Steps\n"),
    "3: verifies nothing that still stands",
  ],
  [
    "a test without steps",
    "test-a",
    doc(["verifies: need-a"]),
    "4: has no `## Steps` that another person can repeat",
  ],
  [
    "an outcome without a result",
    "test-a",
    doc(["status: draft", "verifies: need-a", "outcome: passed"]),
    "6: has an outcome, but no `## Result` that says what was seen, when and with which version",
  ],
  [
    "a test of a test",
    "test-a",
    doc(["status: draft", "verifies: test-a"]),
    "3: verifies: no need, requirement or specification has this ID: test-a",
  ],
  [
    "another outcome",
    "test-a",
    doc(["status: draft", "outcome: good"], "Title", "\n## Result\n"),
    "3: outcome: is passed or failed, or left out until a person tried it: good",
  ],
  ["a decision without a reason", "dec-a", doc([]), "3: decides nothing that still stands"],
  ["no reason", "req-a", doc([]), "3: satisfies no need and controls no risk that still stands"],
  [
    "no verification",
    "req-a",
    doc(["satisfies: need-a"], "Title", ""),
    "4: has no `## Verification` that says how we will know that it does what it says",
  ],
])("req-faults-located: %s is one fault, at its line", (_, name, text, message) => {
  expect(messages({ "need-a": doc(["status: draft"]), [name]: text })).toEqual([
    `${name}.md:${message}`,
  ]);
});

test("req-faults-located: a requirement whose only need is retired has no reason left", () => {
  const documents = { "need-a": doc(["status: retired"]), "req-a": doc(["satisfies: need-a"]) };
  expect(messages(documents)).toEqual([
    "req-a.md:4: satisfies no need and controls no risk that still stands",
  ]);
});

test("spec-document-file: only what opens the file is front matter", () => {
  const { title, body } = readDocument("dec-a", "dec-a.md", "# Title\n\n---\na: b\n---\nText\n");
  expect([title, body]).toEqual(["Title", "# Title\n\n---\na: b\n---\nText"]);
});

test("req-faults-located: a file that is no document is a fault", () => {
  const [first, ...others] = messages({ "notes.md": "x", "Need-A.md": need, "need-a.txt": need });
  expect(first).toStartWith("Need-A.md:1: is no document: its name is one of need-<words>.md, ");
  expect(others).toHaveLength(2);
});

test("spec-document-file: a draft requirement may lack its reason and verification", () => {
  expect(messages({ "req-a": doc(["status: draft"], "Title", "") })).toEqual([]);
});

test("spec-document-file: a heading in a code block is text", () => {
  const { title, lead, sections } = readDocument(
    "dec-a",
    "dec-a.md",
    "```\n# No\n```\n# Yes\n\nLead\n~~~\n## No\n~~~\n## Yes\n",
  );
  expect([title, lead, sections]).toEqual(["Yes", "Lead\n~~~\n## No\n~~~", ["Yes"]]);
});

test("spec-document-file: any text reads, and keeps what follows the front matter", () =>
  assert(
    property(dictionary(string(), string()), string(), (fields, body) => {
      const front = Object.entries(fields)
        .map(([key, value]) => `${key}: ${value}`)
        .join("\n");
      const read = readDocument(
        "dec-a",
        "dec-a.md",
        `---\n${front.replaceAll("---", "")}\n---\n${body}`,
      );
      return read.body === body.trim();
    }),
  ));

const chain = {
  "need-a": need,
  "req-a": doc(["satisfies: need-a"]),
  "req-b": doc(["satisfies: need-a"]),
};

test("req-gaps-named: a need waits for the requirement that no test cites", () => {
  const root = project(chain);
  const before = readQms(root, [junit({ "req-a: works": "" })]);
  expect(before.entries.get("need-a")?.openAt).toEqual(["req-b"]);
  expect(before.findings).toEqual([
    {
      file: "docs/qms/req-b.md",
      line: 4,
      message: "no automated test cites it or a specification that meets it",
      gap: true,
    },
  ]);
  const after = readQms(root, [junit({ "req-a: works": "" }), junit({ "req-b: works": "" })]);
  expect(after.entries.get("need-a")?.openAt).toEqual([]);
  expect(after.findings).toEqual([]);
});

test.each<[what: string, more: Record<string, string>, results: string, message: string]>([
  [
    "a failed test",
    {},
    junit({ "req-b: works": "", "req-b: fails": "failure" }),
    "req-b.md:4: a test of it failed",
  ],
  [
    "a skipped test",
    {},
    junit({ "req-b: later": "skipped" }),
    "req-b.md:4: no automated test cites it or a specification that meets it",
  ],
  [
    "a draft",
    { "need-b": need, "req-c": doc(["satisfies: need-b", "status: draft"]) },
    junit({ "req-b, req-c: x": "" }),
    "need-b.md:3: no requirement satisfies it",
  ],
  [
    "a retired document",
    { "risk-b": need, "req-c": doc(["controls: risk-b", "status: retired"]) },
    junit({ "req-b, req-c: x": "" }),
    "risk-b.md:3: no requirement controls it",
  ],
  [
    "a specification without a test",
    { "spec-b": doc(["meets: req-b"]) },
    junit({ "req-b: x": "" }),
    "spec-b.md:4: no automated test cites it",
  ],
])("req-gaps-named: %s covers nothing", (_, more, results, message) => {
  expect(messages({ ...chain, ...more }, junit({ "req-a: works": "" }) + results)).toEqual([
    message,
  ]);
});

const tried = (verifies: string, ...more: string[]): string =>
  doc([`verifies: ${verifies}`, ...more], "Title", "\n## Steps\n\nTry.\n\n## Result\n\nSeen.\n");

test.each<[what: string, test: string, messages: string[]]>([
  ["passed covers", tried("req-b", "outcome: passed"), []],
  ["failed does not cover", tried("req-b", "outcome: failed"), ["req-b.md:4: a test of it failed"]],
  [
    "was not done yet does not cover",
    tried("req-b"),
    ["req-b.md:4: a person still has to do a test of it"],
  ],
  [
    "is a draft covers nothing",
    tried("req-b", "outcome: passed", "status: draft"),
    ["req-b.md:4: no automated test cites it or a specification that meets it"],
  ],
])("req-gaps-named: a test document that %s", (_, text, expected) => {
  expect(messages({ ...chain, "test-b": text }, junit({ "req-a: x": "" }))).toEqual(expected);
});

test("req-gaps-named: a test that a person still has to do counts, also when automated tests passed", () => {
  const documents = { ...chain, "test-a": tried("req-a") };
  const todo = ["req-a.md:4: a person still has to do a test of it"];
  expect(messages(documents, junit({ "req-a, req-b: x": "" }))).toEqual(todo);
  expect(messages(documents)).toEqual(todo);
});

test("req-gaps-named: a need that a person saw fail is not covered, whatever its requirements", () => {
  const documents = { ...chain, "test-a": tried("need-a", "outcome: failed") };
  expect(messages(documents, junit({ "req-a, req-b: x": "" }))).toEqual([
    "need-a.md:3: a test of it failed",
  ]);
});

test("req-gaps-named: a specification that a test cites covers its requirement", () => {
  const documents = { ...chain, "spec-b": doc(["meets: req-b"]) };
  expect(messages(documents, junit({ "req-a: x": "", "spec-b: x": "" }))).toEqual([]);
});

test("req-gaps-named: parents that lead to each other still end", () => {
  const documents = { "need-a": doc(["parent: need-b"]), "need-b": doc(["parent: need-a"]) };
  expect(messages(documents)).toEqual([]);
});
