# Architecture

The parts, what each is responsible for, and how they work together: enough to find where a change belongs, and what else it touches. How a part works inside is told in its code and comments.

## The parts

| Part | Responsible for | Its interface |
| --- | --- | --- |
| `src/<part>` | One thing, in one sentence. Replace this row with the first real part. | the file that defines what others may use |

## Across the parts

What no single part shows, such as how a request goes through them. Replace this line with the first real one.

## What uses what

The tools read this from the code, so it is not written down here:

- `bun build src/index.ts --outdir dist/map --metafile-md=dist/map/modules.md`: then read "Full Module Graph" in `dist/map/modules.md`, for each file that `src/index.ts` reaches and what imports it.
