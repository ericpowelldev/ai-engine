# engine-content

What an agent reads: the content-types of a session and what is done with their texts.

| Feature | What it does |
|---|---|
| `activities` | Rules and gotchas by activity: each on-demand activity is the skill `activity-<activity>`, each always-on one part of the always-on text |
| `glossary` | The architect's terms, for the orientation report and for workers |
| `skills` | The skills of `content/skills/` |
| `instructions` | The instructions that open every session |
| `budgets` | The limits of what a session loads |
| `lookup` | The definition that each module brings of a name |
| `on_demand` | Pointers, a prompt line, the loaded log, and the guard before a write |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `budgets.content_type_limits` | `{}` |
| `budgets.exempt_skills` | `["audit-module", "entry", "retro", "study"]` |
| `budgets.headroom_percent` | `10` |
| `budgets.load_limits.always_on_chars` | `8000` |
| `budgets.load_limits.body_chars` | `20000` |
| `budgets.load_limits.description_chars` | `320` |
| `on_demand.file_pointers` | `true` |
| `on_demand.guard` | `true` |
| `on_demand.loaded_log` | `true` |
| `on_demand.loaded_log_keep_days` | `7` |
| `on_demand.pointer_line` | `"Before you work on this file, load {name}."` |
| `on_demand.prompt_line` | `true` |
| `on_demand.prompt_line_text` | `"Before you work on a file, load the skill that its pointer names."` |
| `limits.activities` | `{}` |
| `limits.glossary` | `{}` |
| `limits.instructions` | `{}` |
| `limits.skills` | `{}` |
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

- `limits`: by content-type, the most an item may hold, each a whole number. Without one, there is no limit, and what is over one is a wiring issue.
  - `activities`: `activity.load_when_chars`, and under each of `rule` and `gotcha`: `entry_chars`, `<field>_chars` for each text field, such as `statement_chars`, `max_parts`, `part_chars`, `example_lines`, and `example_chars`.
  - `glossary`: `meaning_chars`. `instructions`: `body_chars`. `skills`: `description_chars`.
- `place`: an object with `activities` and `instructions`, each a whole number that places the content-type in the always-on text, a lower one first.
- `budgets.load_limits`: an object with `always_on_chars`, `body_chars`, and `description_chars`, all three, each a whole number above zero.
- `budgets.content_type_limits`: by content-type, an object with any of those three keys.
- `budgets.headroom_percent`: a whole number from 0 to 99, how far below its limit a load is reported.
- `budgets.exempt_skills`: a list of names of skills whose body is measured and never reported.
- `on_demand.file_pointers`, `on_demand.prompt_line`, `on_demand.loaded_log`, `on_demand.guard`: each true or false. `on_demand.guard` needs `on_demand.loaded_log`.
- `on_demand.pointer_line`, `on_demand.prompt_line_text`: each a text. `{name}` in `on_demand.pointer_line` stands for the skill's name.
- `on_demand.loaded_log_keep_days`: a whole number above zero.

`docs/session.md` says what the budgets and loading on demand do with these, and `docs/forms.md` gives the forms of the activities, the glossary, and the instructions.

`docs/` holds one document per concept.
