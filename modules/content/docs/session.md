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
| A description | `description` | None |
| A body: a skill, an activity, a flow's text, or a background document | `body` on its own text, `body_amended` on the whole | Yes |
| A piece of the always-on text | `always_on` of its content-type | None |
| An always-on text with a kind that has a limit | The limit of its kind | Yes |
| Each file's whole always-on text | `general.always_on_total` | Yes |

- **Soft cap:** a limit of the profile (the engine's `docs/load-order-and-settings.md`, section *Limits*): `description` and `body` from the content-type's group, else from `general`.
- **Kind:** a load of a body or of an always-on text may state a kind. When the group of its content-type states a limit of that name, that limit judges it, and for a body `<kind>_amended` judges the whole. An always-on text judged this way counts toward no file's total.
- **Own size and whole size:** the own size of a body is its whole size less what amendments added. The amended limit comes from the content-type's group when that group states it or the limit on the own text, else from `general`. The larger of the two limits holds for the whole, so without an amended limit, or with one of 0, that is the limit on the own text. A limit of 0 on the own text means that neither applies.
- **What amendments added** is counted before placeholders are filled, so the own size is close and not exact.
- **Exempt skills:** `general.exempt_skills` exempts the body of a skill from both soft caps, and not from the hard cap, and not the skill's background documents.
- **Hard cap:** the limit `general.hard_cap`, which no profile raises. A limit that can judge a load and is set above it is held to it, with a wiring issue.
- **Warnings:** one for each load: the hard cap's on the whole size, else the soft cap's on the own text, else the soft cap's on the whole, which says how many characters amendments added. A warning names the size, the cap, and the size to cut to: the cap less the limit `general.cut_percent`. For the hard cap, the size to cut to is that of the soft cap on the whole.

Every judged load goes to `loads.json` in the module's folder of the wired folder, and the script `loads` reads it:

- `loads` prints each load and each always-on total with its caps and what is left below them, and for a load also its kind and what amendments added.
- `loads --path <wired file> --after <file> [--before <file>] [--amendment]` prints what a change to a wired file would give: each cap that the change counts toward, the size after it, and what is left. `--after` holds the new text, and `--before` the text that it replaces, left out for added text. Both hold only the text that the agent gets, with no frontmatter. With `--amendment`, the change is to an amendment, so it counts toward the whole and what amendments added, and not toward the own size.
- With `--check`, the script exits 1 when a size is over a cap. It exits 2 for a wrong argument, a path with no load, or no readable loads file.

## Lookup

The script `lookup <name> [--content-type <name>]` prints the definition that each loaded module brings of a name, in load order, with the one in effect marked. The feature writes the definitions as `definitions.json` in the module's folder of the wired folder, from the routed content and the skills, with those that a later module replaced. The script exits 1 when nothing matches, and 2 for an unknown content-type or an unreadable definitions file.
