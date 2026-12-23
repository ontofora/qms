// RDF, with eyemind behind it: the one module that knows the reasoner and how RDF is written.
import { run } from "eyemind";
import { loadInputs, writeConclusions } from "eyemind/formats";
import { parseRdf, type Term, writeRdf } from "eyemind/rdf";
import format from "./format.ttl" with { type: "text" };

const QMS = "https://ontofora.github.io/qms#";
const STATED = "https://ontofora.github.io/qms/stated#";
const SH = "http://www.w3.org/ns/shacl#";
const RDFS = "http://www.w3.org/2000/01/rdf-schema#";
const BASE = "file:///docs/qms/";

/** What is known of a document: its front matter's fields, and what the tool itself states of it. */
export type Facts = { id: string; type: string; fields: Fact[]; stated: Fact[] };
export type Fact = [name: string, value: string | Link];
/** Another document, by an ID of lower-case words joined by `-`. */
type Link = { id: string };

/** One result of the format's rules on the facts about `id`. */
export type Result = {
  id: string;
  severity: string; // Violation, Warning or Info
  field: string | null;
  value: string | null;
  message: string;
};

type Node = { "@id": string } & Record<string, { "@id"?: string; "@value"?: string }[]>;

const local = (iri: string): string =>
  iri.slice(Math.max(iri.lastIndexOf("#"), iri.lastIndexOf("/")) + 1);
const first = (node: Node, iri: string): string | null => {
  const value = node[iri]?.[0];
  return value?.["@id"] ?? value?.["@value"] ?? null;
};

const iriOf = (term: Term): string => (typeof term === "object" ? String(term.args[0]) : "");

/** The text of a term that YAML reads as text; null for a number, a date, a nested value and the like. */
function text(term: Term): string | null {
  if (typeof term !== "object" || term.name !== "literal") return null;
  const [value, kind] = term.args;
  return typeof value === "string" && JSON.stringify(kind).includes("#string") ? value : null;
}

/** The fields of a YAML text: a value that is no text is null. Throws what is wrong with it. */
export function readYaml(yaml: string): [name: string, value: string | null][] {
  const { quads } = parseRdf(yaml, {
    format: "yaml-ld",
    base: BASE,
    expandContext: { "@vocab": QMS },
  });
  return quads.map(([, name, value]) => [local(iriOf(name)), text(value)]);
}

/** A type of document, as the format states it; `links` gives the type that each of its links leads to. */
export type Type = {
  links: { field: string; to: string }[];
  name: string;
  label: string;
  prefix: string;
  question: string;
  tested: boolean;
};
/** A link, read from the document that states it, and from the one it leads to. */
export type LinkField = { field: string; reads: string; inverse: string };

const at = (prefix: string): number => format.indexOf(`qms:prefix "${prefix}"`);

/** The types and the links that the format has, in its order. */
export function readFormat(): { types: Type[]; links: LinkField[] } {
  const nodes: Node[] = JSON.parse(
    writeRdf(parseRdf(format, { format: "turtle" }).quads, { format: "json-ld" }),
  );
  const byId = new Map(nodes.map((node) => [node["@id"], node]));
  const linksOf = (node: Node): Type["links"] =>
    (node[`${SH}property`] ?? []).flatMap((ref) => {
      const shape = byId.get(ref["@id"] ?? "");
      const to = shape && byId.get(first(shape, `${SH}class`) ?? "");
      if (!shape || !to) return [];
      return [
        { field: local(first(shape, `${SH}path`) ?? ""), to: first(to, `${RDFS}label`) ?? "" },
      ];
    });
  const types = nodes.flatMap((node) => {
    const prefix = first(node, `${QMS}prefix`);
    if (prefix === null) return [];
    return [
      {
        name: local(node["@id"]),
        label: first(node, `${RDFS}label`) ?? "",
        prefix,
        question: first(node, `${RDFS}comment`) ?? "",
        tested: first(node, `${QMS}tested`) === "true",
        links: linksOf(node),
      },
    ];
  });
  const links = nodes.flatMap((node) => {
    const inverse = first(node, `${QMS}inverse`);
    if (inverse === null) return [];
    const field = local(first(node, `${SH}path`) ?? "");
    return [{ field, reads: first(node, `${SH}name`) ?? field, inverse }];
  });
  return { types: types.toSorted((a, b) => at(a.prefix) - at(b.prefix)), links };
}

const iri = (address: string): string => `<${encodeURI(address)}>`;
const turtle = ({ id, type, fields, stated }: Facts): string => {
  const line = (vocabulary: string, [name, value]: Fact): string => {
    const object = typeof value === "string" ? JSON.stringify(value) : iri(BASE + value.id);
    return `${iri(BASE + id)} ${iri(vocabulary + name)} ${object} .`;
  };
  return [
    `${iri(BASE + id)} a ${iri(QMS + type)} .`,
    ...fields.map((fact) => line(QMS, fact)),
    ...stated.map((fact) => line(STATED, fact)),
  ].join("\n");
};

/** Runs the format's rules over the facts. */
export function check(facts: Facts[]): Result[] {
  const loaded = loadInputs(
    [
      [facts.map(turtle).join("\n"), "documents.ttl"],
      [format, "format.ttl"],
    ],
    null,
    { shacl: true },
  );
  // A bound that grows with the documents: only a rule that never ends reaches it.
  const ran = run(loaded.program, {
    maxInferences: 1_000_000 + 10_000 * loaded.program.clauses.length,
  });
  const nodes: Node[] = JSON.parse(writeConclusions(loaded, ran, { format: "json-ld" }));
  return nodes.flatMap((node) => {
    const focus = first(node, `${SH}focusNode`);
    if (focus === null) return [];
    const path = first(node, `${SH}resultPath`);
    const value = first(node, `${SH}value`);
    return [
      {
        id: decodeURI(local(focus)),
        severity: local(first(node, `${SH}resultSeverity`) ?? ""),
        field: path === null ? null : local(path),
        value: value?.startsWith(BASE) ? decodeURI(local(value)) : value,
        message: first(node, `${SH}resultMessage`) ?? "",
      },
    ];
  });
}
