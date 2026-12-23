# engine-usage

The usage ledger of a profile and its reports: each turn, each worker, and the end of each session add the token use that the session's transcripts gained to the session's ledger, and two reports read it. It only monitors.

## Features

| Feature | What it does |
|---|---|
| `ledger` | Fills the ledger at those moments, and brings the scripts `usage-report` and `measure-session` that read it |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `features.ledger` | `true` |

<!-- /generated -->

`docs/` holds one document per concept.
