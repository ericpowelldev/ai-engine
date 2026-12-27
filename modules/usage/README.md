# engine-usage

The usage ledger of a profile and its reports: each turn, each worker, and the end of each session add the token use that the session's transcripts gained to the session's ledger, and two reports read it. It only monitors.

## Features

| Feature | What it does |
|---|---|
| `ledger` | Fills the ledger at those moments, and brings the scripts `usage-report` and `measure-session` that read it. While a failure to fill it is recorded, the part `usage` of the orientation report says so at the start of a session |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `features.ledger` | `true` |

<!-- /generated -->

The module's limits are in the group `script_output` of the profile's section `limits` (the engine's `docs/load-order-and-settings.md`, section *Limits*), for what the two reports list.

`docs/` holds one document per concept.
