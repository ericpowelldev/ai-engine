# Changelog

## 1.0.0 (2026-12-21)

The engine turns an architect's content into the files that an agent reads, and launches the agent on them. This version holds:

- The baseline, which reads a profile, orders its modules by the profile's load order, collects what each module brings, wires the result for one brand of agent into a wired folder, and launches the agent.
- The library, the functions that the baseline and the modules share.
- The stock modules, by family: placeholders in texts; the content-types (activities, checks, flows, the glossary, guides, instructions, settings, and amendments); the care of content (budgets, entry, lookup, loading on demand, outside changes, retro, and scoring); workers (tiers and limits); sessions (values, the hang check, orientation, the stack, the status line, usage, and the wrap); projects (atlases); setting up and understanding the engine (profile creation, the profile doctor, module creation, the study, and the update); maintenance (the audit of a module and the maintenance of the engine); and the brand module `agent-claude`.
- The engine's own profile, which lists every stock module in its tested order and on which every profile builds.
- The templates of a new profile and of a new module, and the creating that copies them, fills them in, and wires a new profile.
- The examples: a filled-in process folder, a project with its own profile, and an atlas.

Changes of form:

- none
