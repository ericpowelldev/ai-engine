# docs

How the engine works, for the architect who uses and extends it. `baseline/docs/` and `lib/docs/` are for whoever changes the code of the baseline or calls the library.

In these documents, `<engine>` stands for the engine's folder, and a path to a part of the engine, such as `modules/atlas/README.md`, is relative to it.

Using the engine:

- `getting-started.md`: from a clone to a session, and what `setup` does.
- `profiles.md`: a profile and its files, its chain, making it ready, launching, and what the engine writes and changes on a machine.
- `project-profiles.md`: a project's profile and a project's own module, and an atlas.
- `load-order-and-settings.md`: the profile's names, load order, limits, and configuration, the envs and secrets, the machine files, and how all of them resolve and merge.
- `stock-modules.md`: the modules that come with the engine, and what is lost without each.
- `upkeep.md`: a later engine version, the doctor, unwiring, moving, and removing.

Extending it:

- `writing-a-module.md`: creating and filling a module of an architect's own, step by step.
- `modules.md`: a module's folders, `module.json`, features, content-types, and scripts, and how modules meet.
- `content.md`: items, skills, routing, placeholders, and amendments.
- `wiring.md`: what wiring code is written against: the phases, the context, the handed forms, the content steps, the wired folder, and wiring issues.
- `brands.md`: brands of agent, the launch facts, and how another brand is wired.

Behind both:

- `principles.md`: what the engine is for, and the rules of its design.
- `glossary.md`: the terms of these documents.
