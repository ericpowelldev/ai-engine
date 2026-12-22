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

The feature `budgets` judges every measured load against `budgets.load_limits`, or the content-type's own limits in `budgets.content_type_limits`, less `budgets.headroom_percent`. `always_on_chars` of `budgets.load_limits` limits each file's whole always-on text, and that of a content-type limits each of its pieces. Every judged load goes to `loads.json` in the module's folder of the wired folder, and the script `loads` prints it, with `--check` to exit 1 when a load is over.

## Lookup

The script `lookup <name> [--content-type <name>]` prints the definition that each loaded module brings of a name, in load order, with the one in effect marked. The feature writes the definitions as `definitions.json` in the module's folder of the wired folder, from the routed content and the skills, with those that a later module replaced. The script exits 1 when nothing matches, and 2 for an unknown content-type or an unreadable definitions file.
