// What graph.ts uses of eyemind, which ships no types.
declare module "eyemind" {
  export interface Program {
    clauses: unknown[];
  }
  export function run(program: Program, options: { maxInferences: number }): object;
}

declare module "eyemind/rdf" {
  /** A number, or a compound: `iri(address)`, `literal(text, …)`, `bnode(scope, label)`. */
  export type Term = number | bigint | { name: string; args: unknown[] };
  export function parseRdf(
    text: string,
    options: { format: string; base?: string; expandContext?: object },
  ): { quads: [Term, Term, Term, unknown][] };
  export function writeRdf(quads: unknown[], options: { format: string }): string;
}

declare module "eyemind/formats" {
  import type { Program } from "eyemind";
  export interface Loaded {
    program: Program;
  }
  export function loadInputs(
    inputs: [text: string, name: string][],
    io: null,
    options: { shacl: boolean },
  ): Loaded;
  export function writeConclusions(
    loaded: Loaded,
    result: object,
    options: { format: string },
  ): string;
}
