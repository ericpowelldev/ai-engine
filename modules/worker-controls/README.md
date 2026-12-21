# worker-controls

The controls of a worker: which tier it runs on, with the parts its tier carries, and what it may do: a guard that blocks a worker from starting a worker of its own, a soft token limit, and a turn limit.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `brand_tiers` | `{}` |
| `guard` | `true` |
| `headroom_percent` | `10` |
| `place` | `40` |
| `soft_token_limit` | `100000` |
| `soft_token_step` | `50000` |
| `tier_content_types` | `{}` |
| `tier_limits` | `{}` |
| `turn_limit` | `150` |

<!-- /generated -->

- `brand_tiers`: by brand, then by tier, a `model` and an `effort` laid over that brand's own defaults for the tier.
- `guard`: whether the guard is on, true or false.
- `headroom_percent`: how far below its soft token limit and its turn limit a worker is noted or stopped, in percent, a whole number of at least 0 and below 100.
- `place`: the place of the guidance in the always-on text, a whole number, where a lower place comes first.
- `soft_token_limit`: the context in tokens at which the first note comes, a whole number above zero.
- `soft_token_step`: the tokens between two further notes, a whole number above zero.
- `tier_content_types`: by tier, the content-types whose parts for a worker that tier's worker carries, in the order handed.
- `tier_limits`: by tier, any of `soft_token_limit`, `soft_token_step`, and `turn_limit`, laid over the general ones for that tier's workers.
- `turn_limit`: the model calls at which a worker's calls are blocked, a whole number, where zero means none.

`docs/` holds one document per concept.
