# Changelog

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
