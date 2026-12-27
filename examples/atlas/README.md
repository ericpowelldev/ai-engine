# The atlas of the spring seed swap

An example of an atlas: the folder where the records of one project are tracked, here the preparation of one spring seed swap of the community seed library. It is meant to be laid over a launched profile in which the atlas module is on, such as a profile of the architect's own that builds on the engine's own profile and leaves `engine-atlas` on. A folder is an atlas when its profile names a project for the atlas module.

The atlas's own profile adds the atlas's own module to the load order, and it moves the type of record `assets` outside the atlas, to the library's shared photo album. Every other type of record keeps the place that the atlas module's defaults give it.

- `.profile/` is the atlas's profile: its name, the project it tracks, the map of records, and the name and place of the atlas's own module.
- `.module/` is the atlas's own module, with the instruction that holds in this project only.
- `AGENTS.md` is the short entry document for the agent.

## What goes where

| Record | Place | What goes there |
|---|---|---|
| handoff | `HANDOFF.md` | Where the work stands now, and what comes next |
| research | `knowledge/research` | The project's own research, one topic per document |
| references | `knowledge/references` | Material from outside the project |
| blueprints | `blueprints` | What to build, and how it should work |
| tasks | `work` | The tasks, one numbered folder each, and the generated task board |
| plans | `work` | The plans, beside the tasks |
| log | `knowledge/log.md` | The log: decisions and findings |
| notes | `knowledge/notes` | Freeform notes, in no set form |
| assets | the library's shared photo album | photos of the table layout and the sign sheets |
