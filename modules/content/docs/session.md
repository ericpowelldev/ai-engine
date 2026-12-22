# Loading on demand, budgets, and lookup

The module's README says what each option named here accepts.

## Loading on demand

The feature `on_demand` works from the skills that carry `filetypes`, whatever their content-type.

- **Pointers:** with `on_demand.file_pointers`, files that match point to the skill, with `on_demand.pointer_line`.
- **Prompt line:** while `on_demand.prompt_line` is on, `on_demand.prompt_line_text` is added to each prompt.
- **Loaded log:** the names of the skills that a session loaded, cleared at a clear or a compaction, and after `on_demand.loaded_log_keep_days`.
- **Guard:** a write of a file that matches a skill's `filetypes` is blocked until the session has loaded the skill. Only a skill that the agent may load by itself is guarded.

`features/on_demand/wiring/<brand>/` does this in each brand's form.

## Budgets

The feature `budgets` judges every measured load of a wiring against its caps. A cap only warns, as a wiring issue, and never leaves content out.

| What is measured | Soft cap | Hard cap |
|---|---|---|
| A description | `description_chars` | None |
| A body: a skill, an activity, a flow's text, or a background document | `body_chars` | Yes |
| Each file's whole always-on text, such as the definition of a worker | `always_on_chars` of `budgets.load_limits` | Yes |

- **Soft cap:** from `budgets.load_limits`, or the content-type's own limits in `budgets.content_type_limits`, where `always_on_chars` limits each piece of the always-on text. `budgets.exempt_skills` exempts the body of a skill from it, and not the skill's background documents.
- **Hard cap:** one number that no option raises, held in `lib/options/caps.py` of the engine. A limit set above it is lowered to it, with a wiring issue.
- **Warnings:** a warning names the size, the cap, and the size to cut to: the cap less the baseline's option `caps.cut_percent`. A size over both caps gets the hard warning alone, with the size to cut to of the soft cap.

Every judged load goes to `loads.json` in the module's folder of the wired folder, and the script `loads` reads it:

- `loads` prints each load and each always-on total with its caps and what is left below them.
- `loads --path <wired file> --after <file> [--before <file>]` prints what a change to a wired file would give: each cap that the change counts toward, the size after it, and what is left. `--after` holds the new text, and `--before` the text that it replaces, left out for added text. Both hold only the text that the agent gets, with no frontmatter.
- With `--check`, the script exits 1 when a size is over a cap. It exits 2 for a wrong argument, a path with no load, or no readable loads file.

## Lookup

The script `lookup <name> [--content-type <name>]` prints the definition that each loaded module brings of a name, in load order, with the one in effect marked. The feature writes the definitions as `definitions.json` in the module's folder of the wired folder, from the routed content and the skills, with those that a later module replaced. The script exits 1 when nothing matches, and 2 for an unknown content-type or an unreadable definitions file.
