// What the commands print: little, as an agent pays for each word it reads.
import type { Entry, Finding, Qms, Type } from "./index.ts";

const tagsOf = (entry: Entry): string[] => entry.fields.get("tags") ?? [];
const nameOf = ({ id, title, status, fields }: Entry): string => {
  const state = [status, fields.get("outcome")?.[0]].filter(
    (word) => word !== null && word !== undefined,
  );
  return `${id}: ${title}${state.length > 0 ? ` (${state.join(", ")})` : ""}`;
};

/** A line for each document that has every tag, and every word somewhere in its text. */
export function list(qms: Qms, words: string[], tags: string[]): string[] {
  const found = [...qms.entries.values()].filter((entry) => {
    const text = `${entry.id} ${tagsOf(entry).join(" ")} ${entry.body}`.toLowerCase();
    return (
      words.every((word) => text.includes(word.toLowerCase())) &&
      tags.every((tag) => tagsOf(entry).includes(tag))
    );
  });
  return found.map(
    (entry) =>
      nameOf(entry) +
      tagsOf(entry)
        .map((tag) => ` #${tag}`)
        .join(""),
  );
}

/**
 * A document in full, what it links to with what that states, and the names of what links to it.
 * `said` holds the IDs whose statement is given already, and gets those that this gives.
 */
export function show(qms: Qms, entry: Entry, said: Set<string>): string[] {
  const about = [entry.type.label, entry.status, ...tagsOf(entry).map((tag) => `#${tag}`)];
  const related = entry.relations.flatMap(({ reads, id, up }) => {
    const other = qms.entries.get(id);
    if (!other) return [`${reads} ${id}, which does not exist`];
    const states = up && !said.has(id) && other.lead !== "";
    said.add(id);
    return [`${reads} ${nameOf(other)}`, ...(states ? [indent(other.lead)] : [])];
  });
  const tests = entry.tests.map(({ name, outcome }) => `automated test ${outcome}: ${name}`);
  const open = entry.openAt.filter((id) => id !== entry.id);
  return [
    `${entry.file} (${about.filter((word) => word !== null).join(", ")})`,
    "",
    entry.body,
    "",
    ...related,
    ...tests,
    ...(qms.tested && open.length > 0 ? [`not covered yet, because of: ${open.join(", ")}`] : []),
    ...qms.findings.filter(({ file }) => file === entry.file).map(printed),
  ];
}

const indent = (text: string): string => text.replaceAll(/^(?=.)/gm, "  ");

const printed = ({ file, line, message, gap }: Finding): string =>
  `${file}:${line}: ${gap ? "not covered: " : ""}${message}`;

/** Each finding, then a summary. */
export function report({ entries, findings, tested }: Qms): string[] {
  const drafts = [...entries.values()].filter(({ status }) => status === "draft").length;
  const gaps = findings.filter(({ gap }) => gap).length;
  return [
    ...findings.map(printed),
    `${entries.size} documents, ${drafts} of them drafts: ${findings.length - gaps} problems, ${gaps} not covered`,
    ...(tested ? [] : ["Without --results, whether tests cover them is not checked."]),
  ];
}

/** What each type is for, and the links it may state. */
export const explain = (types: Type[]): string[] =>
  types.map(({ prefix, label, question, links }) => {
    const stated = links.map(({ field, to }) => `${field}: <${to}>`).join(", ");
    return `  ${prefix}-<words>.md  ${label}: ${question}${stated && ` ${stated}`}`;
  });
