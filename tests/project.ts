import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { FOLDER } from "../src/index.ts";

/** A new project that holds these documents, by ID or file name; returns its root. */
export function project(documents: Record<string, string>): string {
  const root = mkdtempSync(join(tmpdir(), "qms-"));
  mkdirSync(join(root, FOLDER), { recursive: true });
  for (const [name, text] of Object.entries(documents))
    writeFileSync(join(root, FOLDER, name.includes(".") ? name : `${name}.md`), text);
  return root;
}

/** A document with these lines as front matter. Its title is on the line after them and two `---`. */
export const doc = (
  fields: string[],
  title = "Title",
  rest = "\n## Verification\n\nHow.\n",
): string => ["---", ...fields, "---", `# ${title}`, "", `Lead of ${title}.`, rest].join("\n");

/** JUnit XML of tests by name, each with its outcome's element, or none when it passed. */
export const junit = (tests: Record<string, "" | "failure" | "skipped">): string =>
  `<testsuites>${Object.entries(tests)
    .map(([name, inside]) => `<testcase name="${name}">${inside && `<${inside} />`}</testcase>`)
    .join("\n")}</testsuites>`;
