// The results of the tests, from the JUnit XML that every test runner can write.

export type Test = { name: string; outcome: "passed" | "failed" | "skipped" };

const TAG =
  /<!--.*?-->|<!\[CDATA\[.*?\]\]>|<(\/?)([\w:.-]+)((?:\s+[\w:.-]+\s*=\s*(?:"[^"]*"|'[^']*'))*)\s*(\/?)>/gs;
const ENTITIES: Record<string, string> = { lt: "<", gt: ">", amp: "&", quot: '"', apos: "'" };

const unescape = (text: string): string =>
  text.replace(/&(?:#x([\da-f]+)|#(\d+)|(\w+));/gi, (whole, hex, decimal, name) => {
    if (name !== undefined) return ENTITIES[name] ?? whole;
    return String.fromCodePoint(hex === undefined ? Number(decimal) : Number.parseInt(hex, 16));
  });

/** The tests in a JUnit XML text. One that failed before a retry passed counts as failed. */
export function readTests(xml: string): Test[] {
  const tests: Test[] = [];
  let open: Test | undefined;
  for (const [, closing, tag, attributes = "", empty] of xml.matchAll(TAG)) {
    if (tag === "testcase") {
      if (closing) open = undefined;
      else {
        const [, , name = ""] = /\sname\s*=\s*(["'])(.*?)\1/s.exec(attributes) ?? [];
        const test: Test = { name: unescape(name), outcome: "passed" };
        tests.push(test);
        open = empty ? undefined : test;
      }
    } else if (open && tag === "skipped") open.outcome = "skipped";
    else if (
      open &&
      /^(failure|error|flakyFailure|flakyError|rerunFailure|rerunError)$/.test(tag ?? "")
    )
      open.outcome = "failed";
  }
  return tests;
}

/**
 * The documents that a test's name opens with, as `req-a, spec-b: words` or, in an identifier,
 * `test_req_a_words`: the longest IDs that exist. Null when it opens like an ID that does not exist.
 */
export function citedBy(name: string, ids: string[], prefixes: string[]): string[] | null {
  const cited: string[] = [];
  const identifier = !/\s/.test(name.trim()); // which may start with the path of its module
  let rest = ((identifier ? name.split("::").at(-1) : name) ?? "")
    .trim()
    .replace(/^test_/, "")
    .replaceAll("_", "-");
  while (prefixes.some((prefix) => rest.startsWith(`${prefix}-`))) {
    const [id] = ids
      .filter((known) => rest.startsWith(known) && !/^[a-z\d]/i.test(rest.slice(known.length)))
      .toSorted((a, b) => b.length - a.length);
    if (id === undefined) return cited.length > 0 ? cited : null;
    cited.push(id);
    rest = rest.slice(id.length).replace(/^[-,\s]+/, "");
  }
  return cited;
}
