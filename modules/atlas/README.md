# engine-atlas

Atlases: an atlas is a project folder where the records of a project are tracked, with a map that says where each type of record is stored. `docs/` holds one document per concept.

## Features

| Feature | What it does |
|---|---|
| `atlas` | The atlas script and its template, the skills that create an atlas and work in one, their amendments of `wrap` and `idle-wrap`, and the part `atlas` of the orientation report, which shows an atlas's status and points to its handoff at the start of a session in it |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `project` | `""` |
| `statuses` | `["ready", "in_progress", "in_review", "blocked", "done"]` |
| `records.handoff.store` | `"local"` |
| `records.handoff.path` | `"HANDOFF.md"` |
| `records.research.store` | `"local"` |
| `records.research.path` | `"knowledge/research"` |
| `records.references.store` | `"local"` |
| `records.references.path` | `"knowledge/references"` |
| `records.blueprints.store` | `"local"` |
| `records.blueprints.path` | `"blueprints"` |
| `records.tasks.store` | `"local"` |
| `records.tasks.path` | `"work"` |
| `records.plans.store` | `"local"` |
| `records.plans.path` | `"work"` |
| `records.log.store` | `"local"` |
| `records.log.path` | `"knowledge/log.md"` |
| `records.notes.store` | `"local"` |
| `records.notes.path` | `"knowledge/notes"` |
| `records.assets.store` | `"local"` |
| `records.assets.path` | `"assets"` |
| `features.atlas` | `true` |

<!-- /generated -->

- `project`: the project that an atlas tracks, set in the `options` of this module's `configuration` in the atlas's `.profile/profile.json`.
- `statuses`: the statuses of a task, in order: a new task gets the first, and the tasks with the first are next.
- `records`: the map of records, one entry per type of record, kept `local` at a `path` in the atlas, or `outside` with `where`, `form`, and an optional `tooling`.

## Skills

| Skill | What it does |
|---|---|
| `create-atlas` | Creates an atlas in the folder, with the name, and for the project that the architect confirms. Only the architect starts it |
| `atlas-tasks` | Adds, moves, and changes the status of tasks |
| `atlas-log` | Writes to the log |
| `atlas-map` | Reads and changes the map of records |

The last three include the same section of `docs/working-in-an-atlas.md`. The amendments of `wrap` and `idle-wrap` add the same step to the part `Records`: each type of record goes to the place that the atlas's map gives it, tasks and the log go through the atlas script, and a type stored outside goes through its `tooling`. The amendment of `wrap` also has it rewrite the atlas's handoff.
