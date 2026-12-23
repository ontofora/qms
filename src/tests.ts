// The results of the tests, from the JUnit XML that every test runner can write.

/** A test, with the names of the groups around it as its runner writes them. */
export type Test = { name: string; group: string; outcome: "passed" | "failed" | "skipped" };

const TAG =
  /<!--.*?-->|<!\[CDATA\[.*?\]\]>|<(\/?)([\w:.-]+)((?:\s+[\w:.-]+\s*=\s*(?:"[^"]*"|'[^']*'))*)\s*(\/?)>/gs;
const ENTITIES: Record<string, string> = { lt: "<", gt: ">", amp: "&", quot: '"', apos: "'" };

const unescape = (text: string): string =>
  text.replace(/&(?:#x([\da-f]+)|#(\d+)|(\w+));/gi, (whole, hex, decimal, name) => {
    if (name !== undefined) return ENTITIES[name] ?? whole;
    return String.fromCodePoint(hex === undefined ? Number(decimal) : Number.parseInt(hex, 16));
  });

const attribute = (attributes: string, name: string): string =>
  unescape(new RegExp(`\\s${name}\\s*=\\s*(["'])(.*?)\\1`, "s").exec(attributes)?.[2] ?? "");

/**
 * The tests in a JUnit XML text. One that failed before a retry passed counts as failed.
 * Throws when the text is not whole, or holds no test: tests that did not run show nothing.
 */
export function readTests(xml: string): Test[] {
  const tests: Test[] = [];
  let depth = 0;
  for (const [, closing, tag = "", attributes = "", empty] of xml.matchAll(TAG)) {
    if (tag && !empty) depth += closing ? -1 : 1;
    if (closing) continue;
    if (tag === "testcase")
      tests.push({
        name: attribute(attributes, "name"),
        group: attribute(attributes, "classname"),
        outcome: "passed",
      });
    const test = tests.at(-1);
    if (test && tag === "skipped") test.outcome = "skipped";
    if (test && FAILURE.test(tag)) test.outcome = "failed";
  }
  if (tests.length === 0 || depth !== 0)
    throw new Error("test results are no JUnit XML, are cut off, or hold no test");
  return tests;
}

const FAILURE = /^(failure|error|flakyFailure|flakyError|rerunFailure|rerunError)$/;
const CITE = /^([a-z\d]+(?:-[a-z\d]+)+)(\s*[,:]|\s|$)\s*/;

/**
 * The documents that a test or a group around it cites, by the IDs that its name opens with:
 * `req-a, spec-b: words`, or in an identifier `test_req_a_words`. An ID before `,` or `:` that does
 * not exist is unknown. An identifier cites the longest ID that exists.
 */
export function citedBy(
  { name, group }: Test,
  ids: string[],
  prefixes: string[],
): { cited: Set<string>; unknown: Set<string> } {
  const cited = new Set<string>();
  const unknown = new Set<string>();
  const known = ids.toSorted((a, b) => b.length - a.length);
  for (const part of [group, name].flatMap(partsOf)) {
    let rest = part;
    if (part.includes("_") && !/\s/.test(part)) {
      rest = part.replace(/^test_/, "").replaceAll("_", "-");
      for (let id = opening(rest, known); id; id = opening(rest, known)) {
        cited.add(id);
        rest = rest.slice(id.length).replace(/^-+/, "");
      }
    } else
      for (let cite = CITE.exec(rest); cite; cite = CITE.exec(rest)) {
        const [whole, id = "", end = ""] = cite;
        const mark = end.trim();
        if (ids.includes(id)) cited.add(id);
        else if (mark && prefixes.some((prefix) => id.startsWith(`${prefix}-`))) unknown.add(id);
        rest = mark === "," ? rest.slice(whole.length) : "";
      }
  }
  return { cited, unknown };
}

const opening = (text: string, known: string[]): string | undefined =>
  known.find((id) => text === id || text.startsWith(`${id}-`));

/** The groups and the test in a name: `group > test`, or `module::test[parameter]` without spaces. */
function partsOf(name: string): string[] {
  const bare = name.replace(/\[.*\]$/s, "");
  const parts = /\s/.test(bare) ? name.split(" > ") : bare.split("::");
  return parts.map((part) => part.trim());
}
