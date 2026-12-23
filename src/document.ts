// One Markdown file, read: its front matter, title, lead and sections, each with its line.
import { readYaml } from "./graph.ts";

export type Document = {
  id: string; // the file's name without `.md`
  file: string; // its path, as given
  title: string;
  lead: string; // the text between the title and the first section
  body: string; // everything after the front matter
  sections: string[];
  fields: Map<string, string[]>; // the front matter, a list as its values
  lines: Map<string, number>; // where each field is
  titleLine: number; // where the title is, or else the text begins
  faults: { line: number; message: string }[]; // why its front matter does not read
};

const FRONT_MATTER = /^---[ \t]*\n((?:.*\n)*?)---[ \t]*(?:\n|$)/;

/** Reads a document. A front matter that does not read is a fault, and the rest is still read. */
export function readDocument(id: string, file: string, content: string): Document {
  const text = content.replace(/^\uFEFF/, "").replaceAll("\r\n", "\n");
  const front = FRONT_MATTER.exec(text);
  const body = text.slice(front?.[0].length ?? 0);
  const above = (front?.[0] ?? "").split("\n").length - 1;
  const { fields, lines, faults } = readFields(front?.[1] ?? "");

  const parts = headings(body);
  const title = parts.find(({ level }) => level === 1);
  const sections = parts.filter(({ level }) => level === 2);
  const from = title?.line ?? 0;
  const to = sections.find(({ line }) => line > from)?.line;
  return {
    id,
    file,
    title: title?.name ?? "",
    lead: body
      .split("\n")
      .slice(from, to === undefined ? undefined : to - 1)
      .join("\n")
      .trim(),
    body: body.trim(),
    sections: sections.map(({ name }) => name),
    fields,
    lines,
    titleLine: above + (title?.line ?? 1),
    faults,
  };
}

function readFields(yaml: string): Pick<Document, "fields" | "lines" | "faults"> {
  // The keys in the text itself, as YAML-LD leaves out a field that has no value.
  const lines = new Map(
    yaml.split("\n").flatMap((text, n): [string, number][] => {
      const key = /^([\w-]+)\s*:/.exec(text)?.[1];
      return key === undefined ? [] : [[key, n + 2]];
    }),
  );
  const fields = new Map<string, string[]>();
  const faults: Document["faults"] = [];
  try {
    for (const [name, value] of readYaml(yaml)) {
      if (value === null)
        faults.push({
          line: lines.get(name) ?? 1,
          message: `${name}: is no text or list of texts: a number goes between quotes`,
        });
      else fields.set(name, [...(fields.get(name) ?? []), value]);
    }
    for (const [name, line] of lines)
      if (!fields.has(name) && !faults.some((fault) => fault.line === line))
        faults.push({ line, message: `${name}: has no value` });
  } catch (error) {
    // `YAML-LD line 3: what is wrong`, its line counted from the first after `---`.
    const message = String(error);
    const [, line, what] = /line (\d+): (.*)/s.exec(message) ?? [];
    faults.push({ line: Number(line ?? 0) + 1, message: `front matter: ${what ?? message}` });
  }
  return { fields, lines, faults };
}

/** The headings outside code blocks. */
function headings(body: string): { level: number; name: string; line: number }[] {
  let fence: string | undefined;
  return body.split("\n").flatMap((text, n) => {
    const mark = /^ {0,3}(`{3,}|~{3,})/.exec(text)?.[1];
    if (mark !== undefined && (fence === undefined || mark.startsWith(fence)))
      fence = fence === undefined ? mark : undefined;
    const heading = fence === undefined ? /^(#{1,6})\s+(.+?)\s*$/.exec(text) : null;
    return heading ? [{ level: heading[1]?.length ?? 0, name: heading[2] ?? "", line: n + 1 }] : [];
  });
}
