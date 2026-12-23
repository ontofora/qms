#!/usr/bin/env node
// The `qms` command.
import { readFileSync } from "node:fs";
import { parseArgs } from "node:util";
import { readQms, types } from "./index.ts";
import { explain, list, report, show } from "./print.ts";

const USAGE = `Usage, in the root of a project that keeps its documents in docs/qms/:
  qms list [word ...] [--tag <tag>]  the ID and title of each document that has every word and tag
  qms show <id> ...                  a document, what it links to, and what links to it
  qms check                          what is wrong (exit code 1), and what is not covered yet

  --results <file>  the JUnit XML of a test run just made, for show and check; can be repeated.
                    An automated test counts for the ID that its name opens with

Documents, by the question each answers, and the links its front matter may state:
${explain(types).join("\n")}
  A test also, once a person tried it: outcome: passed or failed
  Any of them: related: <document>, tags: [<any>], status: draft or retired`;

/** Runs a command; returns its exit code, 2 when it could not run. */
export function main(args: string[], root: string, print: (line: string) => void): number {
  try {
    return command(args, root, print);
  } catch (error) {
    print(`qms: ${String(error).replace(/^\w*Error: /, "")}`);
    return 2;
  }
}

function command(args: string[], root: string, print: (line: string) => void): number {
  const { values, positionals } = parseArgs({
    args,
    allowPositionals: true,
    options: {
      results: { type: "string", multiple: true, default: [] },
      tag: { type: "string", multiple: true, default: [] },
      help: { type: "boolean", short: "h", default: false },
    },
  });
  const [name, ...rest] = positionals;
  if (values.help || name === undefined || !["list", "show", "check"].includes(name)) {
    print(USAGE);
    return values.help ? 0 : 2;
  }
  const qms = readQms(
    root,
    values.results.map((file) => readFileSync(file, "utf8")),
  );
  if (name === "list") for (const line of list(qms, rest, values.tag)) print(line);
  if (name === "check") for (const line of report(qms)) print(line);
  if (name === "check") return qms.findings.some(({ gap }) => !gap) ? 1 : 0;
  const said = new Set(rest);
  if (name === "show")
    for (const id of rest) {
      const entry = qms.entries.get(id);
      if (!entry) {
        print(`no document has the ID ${id}: \`qms list\` gives them all`);
        return 1;
      }
      for (const line of show(qms, entry, said)) print(line);
    }
  return 0;
}

if (import.meta.main) process.exitCode = main(process.argv.slice(2), process.cwd(), console.log);
