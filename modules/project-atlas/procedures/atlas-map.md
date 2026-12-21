---
name: atlas-map
description: Read and change the map of records of an atlas, including records stored outside it. Use when a record's place is unclear or a type of record is moved.
started_by: both
---

# Atlas map

## The atlas

An atlas is the place where the records of a project are tracked. A folder is an atlas when its profile, in `.profile/`, names a project in the settings of the atlas module. Its map of records says where each type of record is stored, and the atlas script keeps its tasks and its log.

Three procedures cover the work in an atlas:

- {{PROCEDURE:atlas-tasks}}: tasks, epics, cards, and statuses.
- {{PROCEDURE:atlas-log}}: the log.
- {{PROCEDURE:atlas-map}}: the map of records, and records stored outside the atlas.

Every action starts the same way: `{{SCRIPT:atlas}} <action> ...`. The script finds the atlas from the working folder upward, or from `--atlas <folder>`, and reads the atlas's settings from the session's profile with the atlas's profile laid over it. It exits 2 with a reason when it refuses a request, and 3 when a record stored outside has no tooling or its tooling lacks the action: report either plainly to the architect, and never do by hand what the script refused.

To read where the work stands, run `show`. It prints the project, the number of tasks in each status, and the tasks that are next.

## The map

The map is the option `records` of the atlas module: one entry per type of record. The atlas sets it in its profile, in `.profile/module-config.json` under `modules`, the atlas module's entry name, `records`. The settings of the profiles merge object by object, so name only the types that the atlas stores differently, and in each of them only the keys that differ: every other value comes from the profiles below.

An entry has a `store`:

- `local`: the record is kept in the atlas, at the entry's `path`.
- `outside`: the record is kept elsewhere. `where` says where, `form` says how it is stored there, and `tooling` names the script that reaches it, as `<entry name>/<script name>`: a script that a loaded module names, such as one of the atlas's own module. Read `where` and `form` when you need such a record.

The task actions work on the types `tasks` and `log`. When one of them is stored outside, the script hands the action to its tooling, with the same action and arguments and the atlas's folder in `--atlas`, and prints the tooling's result. When the entry has no tooling, or the tooling lacks the action, the script says so and exits 3: tell the architect, and do not do the action by hand.

Run `{{SCRIPT:atlas}} verify` after a change to the map. It checks each entry, each tooling, and the structure of the atlas.
