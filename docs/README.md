# docs

How the engine works and how an architect uses it. An architect is the person who uses the engine: they create profiles, choose and write modules, and start an agent through a launcher. In these documents, `<engine>` stands for the engine's folder, and a path to a part of the engine, such as `modules/project-atlas/README.md`, is relative to the engine's folder.

- `getting-started.md`: the shortest path from a cloned engine to a session, and the next steps.
- `principles.md`: what the engine is for, and the rules of its design.
- `profiles.md`: a profile, its files, its chain to the engine's own profile, what the engine writes for it, and launching.
- `project-profiles.md`: a project's profile and a project's own module, how a launcher picks them up, and an atlas.
- `load-order-and-settings.md`: the load order and the settings of a profile, how each is laid over the one it builds on, and their warnings.
- `maintenance.md`: an architect's upkeep: a later engine version, moving and removing, the doctor, the stack, and unwiring.
- `modules.md`: a module, its folders, its `module.json`, and how modules meet.
- `contributions-and-wiring.md`: what the wiring collects from modules, its phases, and the wired folder.
- `writing-a-module.md`: creating and writing a module of an architect's own.
- `brands.md`: brands of agent, which brands the engine wires for, and how another brand is wired.
- `library.md`: the engine's library of functions.
- `stock-modules.md`: the modules that come with the engine, and the engine's own profile.
