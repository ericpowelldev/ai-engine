# workers

The workers of a session: which tier a worker runs on, with the parts its tier carries, what it may do, and a watcher that wakes the session when a worker or a background task has hung. Each folder `features/<feature>/wiring/<brand>/` has a `README.md` for that brand.

`docs/` holds one document per concept.

## Features

| Feature | What it does |
|---|---|
| `tiers` | Writes one worker for each tier and one explorer, and puts the guidance on which tier fits a task in the always-on text |
| `limits` | Blocks a worker from starting a worker, notes a soft token limit, and blocks at a turn limit |
| `hang_check` | Wakes the session when a worker or a background task has hung |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `brand_tiers` | `{}` |
| `give_up_seconds` | `21600` |
| `guard` | `true` |
| `hang_seconds` | `600` |
| `headroom_percent` | `10` |
| `place` | `40` |
| `repeat_seconds` | `1800` |
| `soft_token_limit` | `100000` |
| `soft_token_step` | `50000` |
| `tier_content_types.xs` | `["activities", "glossary"]` |
| `tier_content_types.sm` | `["activities", "glossary"]` |
| `tier_content_types.md` | `["activities", "glossary"]` |
| `tier_content_types.lg` | `["activities", "glossary"]` |
| `tier_content_types.xl` | `["activities", "glossary"]` |
| `tier_limits` | `{}` |
| `turn_limit` | `150` |
| `features.tiers` | `true` |
| `features.limits` | `true` |
| `features.hang_check` | `true` |

<!-- /generated -->

Of the feature `tiers`:

- `brand_tiers`: by brand, then by tier, a `model` and an `effort` laid over that brand's own defaults for the tier.
- `place`: the place of the guidance in the always-on text, a whole number, where a lower place comes first.
- `tier_content_types`: by tier, the content-types whose parts for a worker that tier's worker carries, in the order handed.

Of the feature `limits`:

- `guard`: whether the guard is on, true or false.
- `headroom_percent`: how far below its soft token limit and its turn limit a worker is noted or stopped, in percent, a whole number of at least 0 and below 100.
- `soft_token_limit`: the context in tokens at which the first note comes, a whole number above zero.
- `soft_token_step`: the tokens between two further notes, a whole number above zero.
- `tier_limits`: by tier, any of `soft_token_limit`, `soft_token_step`, and `turn_limit`, laid over the general ones for that tier's workers.
- `turn_limit`: the model calls at which a worker's calls are blocked, a whole number, where zero means none.

Of the feature `hang_check`:

- `hang_seconds`: the seconds that a worker stays quiet, or a background task stays listed as running, before it counts as hung.
- `repeat_seconds`: the seconds after a hang is named before it may be named again.
- `give_up_seconds`: the seconds that a watcher lives.

## Scripts

Each brand's wiring runs these at a call of a tool; `docs/limits.md` says what they do.

| Script | What it does |
|---|---|
| `guard` | Blocks a call that starts a worker when a worker makes it |
| `limits` | Applies the turn limit before a call and the soft token limit after it |
