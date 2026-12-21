# project-atlas

Atlases: an atlas is a project folder where the records of a project are tracked, with a map that says where each type of record is stored. The module brings the atlas script, the procedures that create an atlas and work in one, and the part `atlas` of the orientation report, which shows an atlas's status at the start of a session in it.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `project` | `""` |
| `statuses` | `["ready", "in_progress", "in_review", "blocked", "done"]` |
| `records.research.store` | `"local"` |
| `records.research.path` | `"explore/research"` |
| `records.blueprint.store` | `"local"` |
| `records.blueprint.path` | `"blueprint"` |
| `records.tasks.store` | `"local"` |
| `records.tasks.path` | `"work"` |
| `records.plans.store` | `"local"` |
| `records.plans.path` | `"work"` |
| `records.log.store` | `"local"` |
| `records.log.path` | `"notes/log.md"` |
| `records.notes.store` | `"local"` |
| `records.notes.path` | `"notes"` |
| `records.assets.store` | `"local"` |
| `records.assets.path` | `"assets"` |

<!-- /generated -->

- `project`: the project that an atlas tracks, set in the options of this module's entry in the atlas's `.profile/load-order.json`.
- `statuses`: the statuses of a task, in order: a new task gets the first, and the tasks with the first are next.
- `records`: the map of records, one entry per type of record, kept `local` at a `path` in the atlas, or `outside` with `where`, `form`, and an optional `tooling`.

`docs/` holds one document per concept.
