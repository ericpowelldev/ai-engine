# engine-workers

The workers of a session: which tier a worker runs on, with the parts its tier carries, what it may do, how its brief is checked, and a watcher that wakes the session when a worker or a background task has hung. Each folder `features/<feature>/wiring/<brand>/` has a `README.md` for that brand.

`docs/` holds one document per concept.

## Features

| Feature | What it does |
|---|---|
| `tiers` | Writes one worker for each tier and one explorer, and puts the guidance on which tier fits a task and on how a brief is written in the always-on text of a brand whose wiring defines the workers |
| `limits` | Blocks a worker from starting a worker, notes a brief that lacks a part or is too long, notes a soft token limit, and blocks at a turn limit |
| `hang_check` | Wakes the session when a worker or a background task has hung |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `hang_check.give_up_seconds` | `21600` |
| `hang_check.hang_seconds` | `600` |
| `hang_check.repeat_seconds` | `1800` |
| `limits.check_briefs` | `true` |
| `limits.guard` | `true` |
| `tiers.brand_tiers` | `{}` |
| `tiers.place` | `40` |
| `tiers.tier_content_types.xs` | `["activities", "glossary", "instructions", "temporary-files"]` |
| `tiers.tier_content_types.sm` | `["activities", "glossary", "instructions", "temporary-files"]` |
| `tiers.tier_content_types.md` | `["activities", "glossary", "instructions", "temporary-files"]` |
| `tiers.tier_content_types.lg` | `["activities", "glossary", "instructions", "temporary-files"]` |
| `tiers.tier_content_types.xl` | `["activities", "glossary", "instructions", "temporary-files"]` |
| `features.tiers` | `true` |
| `features.limits` | `true` |
| `features.hang_check` | `true` |

<!-- /generated -->

Of the feature `tiers`:

- `tiers.brand_tiers`: by brand, then by tier, a `model` and an `effort` laid over that brand's own defaults for the tier.
- `tiers.place`: the place of the guidance in the always-on text, a whole number, where a lower place comes first.
- `tiers.tier_content_types`: by tier, the content-types whose parts for a worker that tier's worker carries, in the order handed.

Of the feature `limits`:

- `limits.check_briefs`: whether the check of a brief is on, true or false.
- `limits.guard`: whether the guard is on, true or false. While it is off, a worker's definition also leaves it the tool that starts a worker.

The group `workers` of the profile's section `limits` (the engine's `docs/load-order-and-settings.md`, section *Limits*) has:

- `workers.brief`: the brief of a tier's worker, as the guidance and the check of a brief use it. At 0, neither has a size.
- `workers.definition`: the body of one worker's or explorer's definition.
- `workers.report`: the report of a worker, as its definition asks for it. At 0, the definition states no size.
- `workers.headroom_percent` and `workers.tiers`: the headroom and the limits of each tier (`docs/limits.md`).

Of the feature `hang_check`:

- `hang_check.hang_seconds`: the seconds that a worker or a background task writes nothing before it counts as hung, or that a background task is listed as running when its output file is not known.
- `hang_check.repeat_seconds`: the seconds after a hang is named before it may be named again (`docs/hang-check.md`).
- `hang_check.give_up_seconds`: the seconds that a watcher lives, and the age from which it no longer looks at a worker.

## Scripts

Each brand's wiring runs these at a call of a tool; `docs/limits.md` says what they do.

| Script | What it does |
|---|---|
| `brief` | Notes a brief that lacks a part or is over its limit, after the main session started the worker of a tier |
| `guard` | Blocks a call that starts a worker when a worker makes it |
| `limits` | Applies the turn limit before a call and the soft token limit after it |
