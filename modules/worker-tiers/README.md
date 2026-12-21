# worker-tiers

One worker for each tier, from `xs` to `xl`, and one explorer. The higher the tier, the more reasoning its tasks need. Each worker carries the parts for a worker of the content-types that its tier lists, and no worker can start a worker of its own. The explorer is the worker of the smallest tier with no tools that write.

The tiers' names come from the engine's library, so that any module can set something per tier by the same names.

- `module.json` declares the module and its options.
- `wiring/shared/` holds the guidance and the choice of the parts that each tier carries, for every brand.
- `wiring/<brand>/`, one folder per supported brand, holds the model and the reasoning effort that each tier means for that brand, and writes the definition file of each worker in that agent's form. Its `README.md` gives those defaults, the files, and the brand's features that it uses.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

The defaults are in `module.json`.

| Option | What it does |
|---|---|
| `place` | The place of the guidance in the always-on text, a whole number. A lower place comes first |
| `tier_content_types` | By tier, the content-types whose parts for a worker the tier's worker carries, in the order handed. A tier left out carries none. The explorer carries the parts of the smallest tier |
| `brand_tiers` | By brand, then by tier, a `model` and an `effort` laid over that brand's own defaults for the tier. An empty `effort` states none. Only that brand's wiring reads its group |

A tier whose entry cannot be used gets no worker, with a wiring issue. An option `tier_content_types` that cannot be used writes no worker.

## Forms handed and read

### The guidance on which tier fits a task

Every session also has the guidance on which tier fits a task, as a piece of the always-on text: one line per tier with its purpose, from `TIER_PURPOSES` of `wiring/shared/tier_guidance.py`, and the explorer's purpose.
