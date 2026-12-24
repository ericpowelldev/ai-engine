# engine-content

What an agent reads: the content-types of a session and what is done with their texts.

| Feature | What it does |
|---|---|
| `activities` | Rules and gotchas by activity: each on-demand activity is the skill `activity-<activity>`, each always-on one part of the always-on text |
| `glossary` | The architect's terms, for the orientation report and for workers |
| `skills` | The skills of `content/skills/` |
| `instructions` | The instructions that open every session, and those that a worker carries |
| `budgets` | The limits of what a session loads, and the skill `measure-loads`, which measures a change against them |
| `lookup` | The definition that each module brings of a name |
| `on_demand` | Pointers, a prompt line, the loaded log, and the guard before a write |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `on_demand.file_pointers` | `true` |
| `on_demand.guard` | `true` |
| `on_demand.loaded_log` | `true` |
| `on_demand.loaded_log_keep_days` | `7` |
| `on_demand.pointer_line` | `"Before you work on this file, load {name}."` |
| `on_demand.prompt_line` | `true` |
| `on_demand.prompt_line_text` | `"Before you work on a file, load the skill that its pointer names."` |
| `place.activities` | `20` |
| `place.instructions` | `0` |
| `features.activities` | `true` |
| `features.glossary` | `true` |
| `features.skills` | `true` |
| `features.instructions` | `true` |
| `features.budgets` | `true` |
| `features.lookup` | `true` |
| `features.on_demand` | `true` |

<!-- /generated -->

- `place`: an object with `activities` and `instructions`, each a whole number that places the content-type in the always-on text, a lower one first.
- `on_demand.file_pointers`, `on_demand.prompt_line`, `on_demand.loaded_log`, `on_demand.guard`: each true or false. `on_demand.guard` needs `on_demand.loaded_log`.
- `on_demand.pointer_line`, `on_demand.prompt_line_text`: each a text. `{name}` in `on_demand.pointer_line` stands for the skill's name.
- `on_demand.loaded_log_keep_days`: a whole number above zero.

The module reads its limits from the groups `general`, `activities`, `glossary` (`glossary.total` too), `instructions`, and `skills` of the profile's section `limits`, and from the group of any content-type whose loads it judges (the engine's `docs/load-order-and-settings.md`, section *Limits*).

`docs/session.md` says what the budgets and loading on demand do with these and with the limits, and `docs/forms.md` gives the forms of the activities, the glossary, and the instructions.

`docs/` holds one document per concept.
