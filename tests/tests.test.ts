import { expect, test } from "bun:test";
import { citedBy, readTests } from "../src/tests.ts";

const ids = ["req-a", "req-a-b", "spec-c"];

test.each<[name: string, cited: string[] | null]>([
  ["req-a: words", ["req-a"]],
  ["req-a, spec-c: words", ["req-a", "spec-c"]],
  ["test_req_a_covers", ["req-a"]],
  ["test_req_a_b_covers", ["req-a-b"]],
  ["test_req_a__spec_c__covers", ["req-a", "spec-c"]],
  ["module::tests::req_a_covers", ["req-a"]],
  ["req-a: calls module::spec-c", ["req-a"]],
  ["words about req-a", []],
  ["requests are fast", []],
  ["req-ab: words", null],
  ["test_spec_gone_covers", null],
])("spec-test-name: %s", (name, cited) => {
  expect(citedBy(name, ids, ["req", "spec"])).toEqual(cited);
});

test("spec-test-name: results are read from JUnit XML", () => {
  const xml = `<?xml version="1.0"?><testsuites tests="6"><!-- <testcase name="no"/> -->
    <testsuite name="s"><testcase classname="c" name="a &lt;b&gt; &#38; &#x27;c&#39; &no;" time="0"/>
    <testcase name='single'></testcase>
    <testcase name="fails"><failure message="x > y"><![CDATA[<skipped/>]]></failure></testcase>
    <testcase name="errors"><error/></testcase>
    <testcase name="retried"><flakyFailure/></testcase>
    <testcase name="later"><skipped/></testcase></testsuite></testsuites>`;
  expect(readTests(xml).map(({ name, outcome }) => `${name}: ${outcome}`)).toEqual([
    "a <b> & 'c' &no;: passed",
    "single: passed",
    "fails: failed",
    "errors: failed",
    "retried: failed",
    "later: skipped",
  ]);
});
