// A project's QMS, read and checked: what the commands print, and what another tool can build on.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { type Document, readDocument } from "./document.ts";
import { check, type Fact, type Facts, readFormat, type Result, type Type } from "./graph.ts";
import { citedBy, readTests, type Test } from "./tests.ts";

export type { Document } from "./document.ts";
export type { Type } from "./graph.ts";
export type { Test } from "./tests.ts";

/** Where a project keeps its documents: each a Markdown file directly in it. */
export const FOLDER = "docs/qms";

export type Finding = {
  file: string;
  line: number;
  message: string;
  gap: boolean; // true when the documents are sound, but something is still to be covered
};

/** One end of a link between two documents: how it reads from here, and the document at the other. */
export type Relation = { reads: string; id: string; up: boolean };

export type Entry = Document & {
  type: Type;
  status: string | null; // null when it is agreed
  relations: Relation[];
  tests: Test[]; // those that cite it
  openAt: string[]; // the documents, itself or below it, that keep it from being covered
};

export type Qms = {
  entries: Map<string, Entry>; // by ID, in the order of the types
  findings: Finding[];
  tested: boolean; // whether test results were given
};

const { types, links } = readFormat();
const linked = new Set(links.map(({ field }) => field));
const prefixes = types.filter(({ tested }) => tested).map(({ prefix }) => prefix);
const ID = /^[a-z\d]+(?:-[a-z\d]+)+$/;
export { types };

/** Reads the QMS of the project at `root`, with the JUnit XML texts of its test runs, if any. */
export function readQms(root: string, junit: string[] = []): Qms {
  const findings: Finding[] = [];
  const entries = readEntries(root, findings);
  const tested = junit.length > 0;
  addTests(entries, junit.flatMap(readTests), findings);
  relate(entries);

  const facts = [...entries.values()].flatMap((entry) => factsOf(entry, tested));
  for (const result of check(facts)) {
    const { id, severity, field, value } = result;
    const entry = entries.get(id);
    if (entry && severity === "Info") entry.openAt.push(value ?? id);
    // Fields that do not read are the finding: what then seems missing is not.
    else if (entry && entry.faults.length === 0)
      findings.push({
        file: entry.file,
        line: entry.lines.get(field ?? "") ?? entry.titleLine,
        message: messageOf(entry, result),
        gap: severity === "Warning",
      });
  }
  return { entries, findings: findings.toSorted(byPlace), tested };
}

const byPlace = (a: Finding, b: Finding): number =>
  Number(a.gap) - Number(b.gap) || a.file.localeCompare(b.file) || a.line - b.line;
const byType = (a: Entry, b: Entry): number =>
  types.indexOf(a.type) - types.indexOf(b.type) || a.id.localeCompare(b.id);

/** A message about a field that the document states names the field, and the value at fault. */
function messageOf({ fields }: Entry, { field, value, message }: Result): string {
  if (field === null || !fields.has(field)) return message;
  return `${field}: ${message}${value === null ? "" : `: ${value}`}`;
}

/** Every document, by type and then by ID. A file that is none is a finding. */
function readEntries(root: string, findings: Finding[]): Qms["entries"] {
  if (!existsSync(join(root, FOLDER))) throw new Error(`there is no ${FOLDER}/ in ${root}`);
  const read = readdirSync(join(root, FOLDER)).flatMap((name): Entry[] => {
    const file = `${FOLDER}/${name}`;
    const id = name.endsWith(".md") && ID.test(name.slice(0, -3)) ? name.slice(0, -3) : undefined;
    const type = types.find(({ prefix }) => id?.startsWith(`${prefix}-`));
    if (id === undefined || !type) {
      const names = types.map(({ prefix }) => `${prefix}-<words>.md`).join(", ");
      findings.push({
        file,
        line: 1,
        message: `is no document: its name is one of ${names}`,
        gap: false,
      });
      return [];
    }
    const document = readDocument(id, file, readFileSync(join(root, file), "utf8"));
    findings.push(...document.faults.map((fault) => ({ file, ...fault, gap: false })));
    const status = document.fields.get("status")?.[0] ?? null;
    return [{ ...document, type, status, relations: [], tests: [], openAt: [] }];
  });
  return new Map(read.toSorted(byType).map((entry) => [entry.id, entry]));
}

function addTests(entries: Qms["entries"], tests: Test[], findings: Finding[]): void {
  const testable = [...entries.values()].filter(({ type }) => type.tested).map(({ id }) => id);
  for (const test of tests) {
    const { cited, unknown } = citedBy(test, testable, prefixes);
    for (const id of cited) entries.get(id)?.tests.push(test);
    for (const id of unknown)
      findings.push({
        file: "tests",
        line: 1,
        message: `"${test.name}" cites ${id}, which no requirement or specification has as its ID`,
        gap: false,
      });
  }
}

/** Gives each document its links, and those that lead to it. */
function relate(entries: Qms["entries"]): void {
  for (const { field, reads, inverse } of links)
    for (const from of entries.values())
      for (const id of from.fields.get(field) ?? []) {
        from.relations.push({ reads, id, up: true });
        entries.get(id)?.relations.push({ reads: inverse, id: from.id, up: false });
      }
}

/** What a document states, and its tests. Not knowing the results, it takes each test to have passed. */
function factsOf(entry: Entry, tested: boolean): Facts[] {
  const { id, type, title, lead, sections, fields, tests } = entry;
  const ran = tests.filter(({ outcome }) => outcome !== "skipped");
  const failed = ran.filter(({ outcome }) => outcome === "failed");
  const facts: Facts[] = [
    {
      id,
      type: type.name,
      fields: [...fields].flatMap(([field, values]) =>
        values.map((value): Fact => [
          field,
          linked.has(field) && ID.test(value) ? { id: value } : value,
        ]),
      ),
      stated: [
        ...Object.entries({ title, lead }).filter(([, text]) => text !== ""),
        ...sections.map((name): Fact => ["section", name]),
      ],
    },
  ];
  if (type.tested && (ran.length > 0 || !tested))
    facts.push({
      id: `tests/${id}`,
      type: "Tests",
      fields: [],
      stated: [["verifies", { id }], ...failed.map(({ name }): Fact => ["failed", name])],
    });
  return facts;
}
