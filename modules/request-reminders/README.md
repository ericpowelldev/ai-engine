# engine-request-reminders

The module of the content-type `request-reminders`: a few short standing reminders of the architect's, which the agent gets again after each request, before it reasons. It only adds text. `docs/` holds one document per concept.

## Features

| Feature | What it does |
|---|---|
| `reminders` | Reads the reminders of every loaded module, joins them into one note, and adds the note after each request |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `place` | `30` |
| `features.reminders` | `true` |

<!-- /generated -->

- `place`: the place of the piece of always-on text that says what the note is, a whole number.

The module's limits are the group `request-reminders` of the profile's section `limits` (the engine's `docs/load-order-and-settings.md`, section *Limits*).

## Scripts

| Script | What it does |
|---|---|
| `remind <note file>` | Reads the agent's event on standard input, and prints the note in the agent's form when the event is a request |
