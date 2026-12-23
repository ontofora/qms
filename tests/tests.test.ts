import { expect, test } from "bun:test";
import { citedBy, readTests } from "../src/tests.ts";

const ids = ["req-a", "req-a-b", "spec-c"];

// Each as its runner writes it: bun, vitest, pytest, cargo-nextest and rstest.
test.each<[what: string, name: string, group: string, cited: string[], unknown: string[]]>([
  ["text before a colon", "req-a: words", "", ["req-a"], []],
  ["text before a space", "req-a words", "", ["req-a"], []],
  ["two IDs", "req-a, spec-c: words", "", ["req-a", "spec-c"], []],
  ["only what a name opens with", "req-a: calls module::spec-c with snake_case", "", ["req-a"], []],
  ["a group around it", "works", "req-a", ["req-a"], []],
  ["a group in vitest", "login > req-a: words", "login.test.ts", ["req-a"], []],
  [
    "a group and a test in vitest",
    "req-a > spec-c: words",
    "login.test.ts",
    ["req-a", "spec-c"],
    [],
  ],
  ["an identifier", "test_req_a_covers", "tests.test_login", ["req-a"], []],
  ["the longest ID that exists", "test_req_a_b_covers", "", ["req-a-b"], []],
  ["two IDs in an identifier", "test_req_a__spec_c__covers", "", ["req-a", "spec-c"], []],
  ["an identifier with parameters", "test_req_a_covers[x::y z]", "", ["req-a"], []],
  ["an identifier in a module", "login::tests::req_a_covers", "", ["req-a"], []],
  ["a case of an identifier", "req_a_covers::case_1", "", ["req-a"], []],
  ["words that mention an ID", "words about req-a", "", [], []],
  ["an ID that does not exist", "req-a-lockout: words", "", [], ["req-a-lockout"]],
  [
    "an ID that exists and one that does not",
    "req-a, req-gone: words",
    "",
    ["req-a"],
    ["req-gone"],
  ],
  ["words that look like an ID", "risk-averse people ask twice", "", [], []],
  ["an identifier that looks like an ID", "test_dec_to_hex", "", [], []],
])("spec-test-name: %s", (_, name, group, cited, unknown) => {
  const found = citedBy({ name, group, outcome: "passed" }, ids, ["req", "spec", "risk", "dec"]);
  expect([[...found.cited], [...found.unknown]]).toEqual([cited, unknown]);
});

const xml = `<?xml version="1.0"?><testsuites tests="6"><!-- <testcase name="no"/> -->
    <testsuite name="s"><testcase classname="c" name="a &lt;b&gt; &#38; &#x27;c&#39; &no;" time="0"/>
    <testcase name='single'></testcase>
    <testcase name="fails"><failure message="x > y"><![CDATA[<skipped/>]]></failure></testcase>
    <testcase name="errors"><error/></testcase>
    <testcase name="retried"><flakyFailure/></testcase>
    <testcase name="later"><skipped/></testcase></testsuite></testsuites>`;

test("spec-test-name: results are read from JUnit XML", () => {
  const tests = readTests(xml);
  expect(tests[0]?.group).toBe("c");
  expect(tests.map(({ name, outcome }) => `${name}: ${outcome}`)).toEqual([
    "a <b> & 'c' &no;: passed",
    "single: passed",
    "fails: failed",
    "errors: failed",
    "retried: failed",
    "later: skipped",
  ]);
});

test.each([
  ["nothing", ""],
  ["other text", "not xml"],
  ["no tests", "<testsuites></testsuites>"],
  ["no end", xml.slice(0, -20)],
  ["half of it", xml.slice(0, 200)],
])("req-gaps-named, spec-test-name: results with %s are refused", (_, text) => {
  expect(() => readTests(text)).toThrow("are cut off, or hold no test");
});
