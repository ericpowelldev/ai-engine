# Changelog

## 2.0.0 (2026-12-24)

The default flow, named `default`, is working in no special flow. `select default` chooses it, `select` refuses a name that is no flow, the skill `flow-default` leaves a flow, and no flow folder may have the name. The option that names the flow a session starts in is `starting_flow`, so a profile that sets `default_flow` renames that option. The status line shows the flow's name capitalized, with the label `(Flow)`, by `current --status-line`, which takes the place of `current --name`, the usage ledger records the flow in effect, so a session that selected none counts under its starting flow, and the usage report counts every line with no flow under the default flow. A flow is made to be shared, so its texts name no content of an architect's own.

The skill `entry` adds as little as possible: it cuts or changes content before it adds any. The study around a place, which `entry`, `retro`, and `study` share, also reads what the documents say about the content-type and, for a place inside the engine's root, the engine's own standards.

The default of the limit `workers.definition` is higher, so a worker can carry more of the architect's content.

Changes of form:

- added features.baseline.machines: bool
- added features.baseline.setup: bool
- added options.flows.starting_flow: str
- removed options.flows.default_flow

## 1.0.0 (2026-12-21)

The engine turns an architect's content into the files that an agent reads, and launches the agent on them. This version holds:

- The baseline, which reads a profile, orders its modules by the profile's load order, collects what each module brings, amends the texts and fills their placeholders, wires the result for one brand of agent into a wired folder, reports the changes made to that folder from outside, and launches the agent.
- The library: the functions that the baseline and the modules share, and the forms that modules hand each other.
- The stock modules, each with features that a profile switches: `engine-content` (skills, activities, the glossary, instructions, budgets with soft caps and a hard cap, lookup, and loading on demand), `engine-checks`, `engine-flows`, `engine-request-reminders`, `engine-session` (values, the orientation report, the wrap, the idle wrap, and the cleanup of unused session folders), `engine-statusline`, `engine-usage`, `engine-workers` (tiers, limits, and the hang check), `engine-atlas`, `engine-authoring` (entry and retro, the study, the doctor, creating profiles and modules, and the update), `engine-maintenance` (the audits of a module and of the engine), and the brand module `engine-agent-claude`.
- The engine's own profile, which lists every stock module in alphabetical order and on which every profile builds.
- The word `setup`, which sets up a process folder on a machine, for a person or an agent: it makes a first profile, fills in the values from the machine files of the folder, wires each profile and writes its launchers, and puts the launchers on the path, which `unwire --all` takes back.
- The templates of a new process folder, profile, and module, and the creating that copies them, fills them in, and wires a new profile.
- The examples: a filled-in process folder, a project with its own profile, and an atlas.

Changes of form:

- none
