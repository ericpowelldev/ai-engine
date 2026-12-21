# Load order and settings

A profile states two things about its modules: which modules load and in which order, in its load order, and how they behave, in its settings. Both are laid over what the profile inherits, so a profile states only what differs from the profile it builds on.

## The load order

`load-order.json` lists the modules that load, in order. A module that the load order lacks does not load. The order is followed exactly as listed: a later module's content wins over an earlier one's.

```json
{
  "modules": [
    { "name": "seed-library", "path": "../../modules/seed-library" },
    { "name": "project-atlas", "enabled": false }
  ]
}
```

Every entry is one object in one form, and a field that an entry lacks takes its default:

| Field | What it is | Default |
|---|---|---|
| `name` | The entry's name: the profile's label for the module. Required | |
| `path` | The folder of the module, which holds its `module.json` | The path of the inherited entry with the same name |
| `enabled` | Whether the module loads. An entry that is off keeps its place in the list | `true` for a new entry, else the inherited value |
| `after` | The name of an entry to put this one after | Its place stays, or a new entry goes last |
| `before` | The name of an entry to put this one before | As for `after` |
| `remove` | `true` takes the entry with this name out of the list | `false` |

Beside the list, `"inherit": false` makes the file replace the inherited list whole, in place of being laid over it. Its default is `true`.

A path loads a module, and the name only identifies it. The name is what `after`, `before`, and `remove` refer to, what keys the module's settings in `module-config.json`, what names the module's data folder in `.local/modules/`, what a module's script is started by (`run.sh run <entry name> <script>`), and what warnings print. Two entries with one name are one entry: the later one is laid over the earlier one.

### Laid over the inherited list

Each entry of a file is applied to the list it inherits, one after another:

- **An entry whose name the list lacks** introduces a module, so it needs a `path`. It goes beside its `after` or `before` entry, or last.
- **An entry whose name the list has** is laid over that entry: each field it states replaces, and the rest stay. It turns the module on or off with `enabled`, moves it with `after` or `before`, or gives it another `path`.
- **An entry with `"remove": true`** takes the entry with its name out of the list.

So turning a stock module off, moving it, and removing it are each one line:

```json
{
  "modules": [
    { "name": "project-atlas", "enabled": false },
    { "name": "seed-library", "path": "../../modules/seed-library", "after": "content-type-instructions" },
    { "name": "session-status-line", "remove": true }
  ]
}
```

A module is unique by its folder: an entry whose path is the folder of another entry's module is skipped.

### Paths

- A relative path is resolved from the folder of the file that states it. So a path in `.local/load-order.json` is relative to `.local/`.
- An absolute path, and a path from the home folder (`~/`), are valid.
- A path has no variables and no named folders.

Inside the process folder, relative paths work on every machine. A path that is valid on one machine only, such as a module in a folder that differs per machine, goes into the profile's `.local/load-order.json`.

### The order of the files

The load order of a profile is built from the engine's own profile to the launched one. For each profile in the chain, its `load-order.json`, then its `.local/load-order.json`, is laid over the list so far. A project's profile laid over the launched one comes last, with its own two files (`project-profiles.md`).

### The local load order

`.local/load-order.json` has the same form as `load-order.json`, and is laid over it. It holds this machine's part of the load order, and is never shared between machines.

## The settings

`module-config.json` holds only settings that change behavior. Which modules load is the load order's concern.

```json
{
  "modules": {
    "seed-library": { "label_style": "dated" },
    "session-hang-check": { "hang_seconds": 900 }
  },
  "envs": { "SEED_LIBRARY_SITE": "https://seed-library.example" }
}
```

| Part | What it is |
|---|---|
| `modules.<entry name>` | The options of the module whose load order entry has that name. Only what differs from the defaults in the module's `module.json` |
| `envs` | The variables of a session: named text values that a launch sets for the agent and every script it starts, and that a module's wiring can use, such as a placeholder in content that `content-placeholders` fills with an env's value |
| `secret_envs` | The names of the envs whose values are secrets |

A value that a file does not state takes its default silently. Each module's options and their defaults are in its `module.json`, and its README describes them.

### The chain of settings

The settings in effect are one deep merge, from the weakest to the strongest:

1. the defaults of each module's `module.json`.
2. for each profile from the engine's own profile to the launched one: its `module-config.json`, then its `.local/module-config.json`.
3. a project's profile laid over the launched one: its `module-config.json`, then its `.local/module-config.json`.

A local file wins over the shared file of its own profile, and never over a profile that extends it.

### The merge

- **An object** is merged key by key, to any depth.
- **An empty value never replaces anything.** An empty text, an empty object, and `null` leave the value beneath them as it is.
- **A list replaces the list beneath it whole,** and an empty list does too.
- **`false` and `0`** are values, and replace.

`envs` are merged by the same rule.

### Envs in a session

A launch sets each env of the merged settings, as written, in the agent's environment. A `~` or a relative path in a value is not expanded. A session's own variables win over an env of the same name, and an agent started without a launcher has none of the envs. `profiles.md` (*The envs of a session*) gives the details.

### Secret envs

The names in `secret_envs` are joined from every file of the chain, shared and local, so a profile adds secret names and never clears one that a profile beneath it names. The value of a secret env is never given to a module's wiring, so it never reaches a wired folder. A launch still sets it in the session, like any env. A secret's value belongs in `.local/module-config.json`, which is never shared:

```json
{
  "envs": { "SUPPLIER_KEY": "<value>" },
  "secret_envs": ["SUPPLIER_KEY"]
}
```

A `secret_envs` that is not a list of texts makes every env a secret, with a warning.

## Warnings

Each is a wiring issue: the entry or the value is skipped or ignored, the wiring goes on, and the agent still starts.

- An entry that is not an object or has no name.
- An entry with a path that has no `module.json`, or with no path and a name that the inherited list lacks.
- An entry whose path is the folder of another entry's module.
- An `after` or `before` that names an entry the list lacks, or the entry itself: the entry goes last. An entry that states both: `before` is ignored.
- A field of the wrong form, such as an `enabled` that is not `true` or `false`.
- A load order with `"inherit": false` that lacks a stock module of the engine's own profile: one line names the modules, since a later engine version may have added them.
- A module written for another breaking version of the engine (`maintenance.md`).
- Settings for a module that does not load, except settings that the engine's own profile states.
- A setting that the module does not have, most often a typing mistake.
- A secret env whose value a shared `module-config.json` states.

## Seeing the result

The script `load-order` prints a profile's resolved load order: each entry in order with whether it loads, and the file that each of its fields `name`, `path`, `enabled`, and `place` comes from, then each skipped entry with its reason, then the warnings. `place` is the entry's position in the list, and comes from the file that last moved it with `after` or `before`, else the file that introduced it.

```
"<engine>/baseline/scripts/run.sh" load-order --profile <profile folder> [--project-profile <folder>]
```

The stock module `session-stack` shows the settings in effect too, with the file each value comes from (`maintenance.md`).
