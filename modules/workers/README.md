# engine-workers

The workers of a session: which tier a worker runs on, with the parts its tier carries, what it may do, and a watcher that wakes the session when a worker or a background task has hung. Each folder `features/<feature>/wiring/<brand>/` has a `README.md` for that brand.

`docs/` holds one document per concept.

## Features

| Feature | What it does |
|---|---|
| `tiers` | Writes one worker for each tier and one explorer, and puts the guidance on which tier fits a task in the always-on text of a brand whose wiring defines the workers |
| `limits` | Blocks a worker from starting a worker, notes a soft token limit, and blocks at a turn limit |
| `hang_check` | Wakes the session when a worker or a background task has hung |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `hang_check.give_up_seconds` | `21600` |
| `hang_check.hang_seconds` | `600` |
| `hang_check.repeat_seconds` | `1800` |
| `limits.guard` | `true` |
| `tiers.brand_tiers` | `{}` |
| `tiers.place` | `40` |
| `tiers.tier_content_types.xs` | `["activities", "glossary"]` |
| `tiers.tier_content_types.sm` | `["activities", "glossary"]` |
| `tiers.tier_content_types.md` | `["activities", "glossary"]` |
| `tiers.tier_content_types.lg` | `["activities", "glossary"]` |
| `tiers.tier_content_types.xl` | `["activities", "glossary"]` |
| `features.tiers` | `true` |
| `features.limits` | `true` |
| `features.hang_check` | `true` |

<!-- /generated -->

Of the feature `tiers`:

- `tiers.brand_tiers`: by brand, then by tier, a `model` and an `effort` laid over that brand's own defaults for the tier.
- `tiers.place`: the place of the guidance in the always-on text, a whole number, where a lower place comes first.
- `tiers.tier_content_types`: by tier, the content-types whose parts for a worker that tier's worker carries, in the order handed.

Of the feature `limits`:

- `limits.guard`: whether the guard is on, true or false.

The group `workers` of the profile's section `limits` (the engine's `docs/load-order-and-settings.md`, section *Limits*) has:

- `workers.definition`: the body of one worker's or explorer's definition.
- `workers.headroom_percent` and `workers.tiers`: the headroom and the limits of each tier (`docs/limits.md`).

Of the feature `hang_check`:

- `hang_check.hang_seconds`: the seconds that a worker stays quiet, or a background task stays listed as running, before it counts as hung.
- `hang_check.repeat_seconds`: the seconds after a hang is named before it may be named again.
- `hang_check.give_up_seconds`: the seconds that a watcher lives, and the age from which it no longer looks at a worker.

## Scripts

Each brand's wiring runs these at a call of a tool; `docs/limits.md` says what they do.

| Script | What it does |
|---|---|
| `guard` | Blocks a call that starts a worker when a worker makes it |
| `limits` | Applies the turn limit before a call and the soft token limit after it |
