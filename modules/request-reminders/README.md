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
| `limits.request-reminders.text_chars` | `128` |
| `limits.request-reminders.total_reminders` | `4` |
| `place` | `30` |
| `features.reminders` | `true` |

<!-- /generated -->

- `limits.request-reminders.text_chars`: the soft cap on the characters of one reminder.
- `limits.request-reminders.total_reminders`: the soft cap on the reminders of the main session, those of every loaded module together.
- `place`: the place of the piece of always-on text that says what the note is, a whole number.

## Scripts

| Script | What it does |
|---|---|
| `remind <note file>` | Reads the agent's event on standard input, and prints the note in the agent's form when the event is a request |
