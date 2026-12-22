# The atlas of the spring seed swap

An example of an atlas: the folder where the records of one project are tracked, here the preparation of one spring seed swap of the community seed library. It is meant to be laid over a launched profile in which the atlas module is on, such as a profile of the architect's own that builds on the engine's own profile and leaves `engine-atlas` on. A folder is an atlas when its profile names a project for the atlas module.

The atlas's own profile adds the atlas's own module to the load order, and it moves the type of record `assets` outside the atlas, to the library's shared photo album. Every other type of record keeps the place that the atlas module's defaults give it.

- `.profile/` is the atlas's profile: its name, the project it tracks, the map of records, and the name and place of the atlas's own module.
- `.module/` is the atlas's own module, with the instruction that holds in this project only.
- `AGENTS.md` is the short entry document for the agent.
- `explore/` holds the exploring records.
- `blueprint/` holds the blueprint records.
- `work/` holds the tasks and epics.
- `notes/` holds the standing notes for the agent and the log.
