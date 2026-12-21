# Load order and settings

A profile states two things about its modules in its load order: which modules load and in which order, and how they behave, in the `options` of each module's entry. Its envs file, `envs.json`, states the envs. All of them are laid over what the profile inherits, so a profile states only what differs from the profile it builds on.

## The load order

`load-order.json` lists the modules that load, in order. A module that the load order lacks does not load. The order is followed exactly as listed: a later module's content wins over an earlier one's.

```json
{
  "modules": [
    { "path": "../../modules/seed-library", "options": { "label_style": "dated" } },
    { "path": "engine:modules/project-atlas", "enabled": false },
    { "path": "engine:modules/session-hang-check", "options": { "hang_seconds": 900 } }
  ]
}
```

Every entry is one object in one form, and a field that an entry lacks takes its default:

| Field | What it is | Default |
|---|---|---|
| `path` | The folder of the module, which holds its `module.json`, in one of the four forms of a path (below). Required | |
| `enabled` | Whether the module loads. An entry that is off keeps its place in the list | `true` for an entry that introduces a module, else the inherited value |
| `options` | The module's settings: an object laid over the module's defaults | Nothing changes |
| `after` | The path of a module to put this one right after | A new entry goes last, and an entry laid over another keeps its place |
| `before` | The path of a module to put this one right before | As for `after` |
| `remove` | `true` takes the module at this path out of the list | Nothing is removed |

Beside the list, `"inherit": false` makes the file replace the inherited list whole, in place of being laid over it. Its default is `true`.

A module is identified by its path alone. Two paths are one module when they reach one folder, once `~` is expanded and links are followed. The `name` in a module's `module.json` is a label, shown beside the module's folder in messages and in the `load-order` call's output (`modules.md`).

### Paths

A path is written in one of four forms, and in no other:

| Form | Example | Resolved |
|---|---|---|
| Relative | `../../modules/seed-library` | From the folder of the file that states it, so a path in `.local/load-order.json` is from `.local/` |
| Absolute | `/Volumes/shop/till` | As written |
| Home | `~/process/modules/recipes` | From the home folder |
| Engine | `engine:modules/session-usage` | From the engine's own folder: `engine:` followed by a path relative to it, written with `/` |

A path has no variables and no other named folders. A stock module is reached through the engine form, so one profile works on every machine. The same forms hold for `after`, `before`, and `extends` (`profiles.md`).

A path that is valid on one machine only, such as a module in a folder that differs per machine, goes into the profile's `.local/load-order.json`.

### Laid over the inherited list

Each entry of a file is applied to the list so far, in the order written:

- **An entry whose path reaches the folder of a module already in the list** is laid over that module's entry: a stated `enabled` replaces, its `options` are merged over the entry's options (*The merge*, below), and a stated `after` or `before` moves it.
- **An entry whose path reaches no listed folder** introduces the module when the folder holds a `module.json`, beside its `after` or `before` module, or last. A folder with no `module.json` is skipped, with a warning.
- **An entry with `"remove": true`** takes the module whose folder its path reaches out of the list. When the list has no such module, nothing happens.
- **`after` and `before`** are resolved from the file that states them, and matched by folder against the list as it stands.

So turning a stock module off, moving a module, and removing one are each one line:

```json
{
  "modules": [
    { "path": "engine:modules/project-atlas", "enabled": false },
    { "path": "../../modules/seed-library", "after": "engine:modules/content-type-instructions" },
    { "path": "engine:modules/session-status-line", "remove": true }
  ]
}
```

### The order of the files

The load order of a profile is built from the engine's own profile to the launched one. For each profile in the chain, its `load-order.json`, then its `.local/load-order.json`, is laid over the list so far. A project's profile laid over the launched one comes last, with its own two files (`project-profiles.md`).

### The local load order

`.local/load-order.json` has the same form as `load-order.json`, and is laid over it. It holds this machine's part of the load order and the secret values of options, and is never shared between machines:

```json
{
  "modules": [
    { "path": "/Volumes/shop/till", "after": "engine:modules/content-type-guides" },
    { "path": "~/process/modules/recipes", "options": { "api_key": "<the secret value>" } }
  ]
}
```

## The settings

A module's settings are the `options` of its entries. Only what differs from the defaults in the module's `module.json` is stated. A value that no file states takes its default silently. Each module's options and their defaults are in its `module.json`, and its README describes them.

### The chain of settings

The settings in effect are one deep merge, from the weakest to the strongest:

1. the defaults of each module's `module.json`.
2. for each profile from the engine's own profile to the launched one: the `options` of the entries of its `load-order.json`, then of its `.local/load-order.json`.
3. a project's profile laid over the launched one: the `options` of the entries of its `load-order.json`, then of its `.local/load-order.json`.

A local file wins over the shared file of its own profile, and never over a profile that extends it. The file that set each value is kept, so the `load-order` call and the stock module `session-stack` can show it.

### The merge

- **An object** is merged key by key, to any depth.
- **An empty value never replaces anything.** An empty text, an empty object, and `null` leave the value beneath them as it is.
- **A list replaces the list beneath it whole,** and an empty list does too.
- **`false` and `0`** are values, and replace.

## The envs

`envs.json` and `.local/envs.json` hold the profile's envs, and nothing about single modules:

```json
{
  "envs": { "SEED_LIBRARY_SITE": "https://seed-library.example" },
  "secret_envs": ["SEED_LIBRARY_TOKEN"]
}
```

| Part | What it is |
|---|---|
| `envs` | Named text values that every script the engine runs through `engine.py run` gets, and that a module's wiring can use, such as a placeholder in content that `content-placeholders` fills with an env's value |
| `secret_envs` | The names of the envs whose values are secrets |

The files are read in the order of the files of the load order, and `envs` are merged by the rule of *The merge*.

### Envs in a session

The merged envs reach only the scripts that `engine.py run` starts (`profiles.md`, *The envs of a session*).

### Secret envs

The names in `secret_envs` are joined from every file of the chain, shared and local, so a profile adds secret names and never clears one that a profile beneath it names. The value of a secret env is never given to a module's wiring, so it never reaches a wired folder, and never enters the agent's environment. It reaches the scripts that the engine runs, like any env. A secret's value belongs in `.local/envs.json`, which is never shared:

```json
{
  "envs": { "SEED_LIBRARY_TOKEN": "<value>" },
  "secret_envs": ["SEED_LIBRARY_TOKEN"]
}
```

An env whose value is empty, or a secret env that no file states, takes the value of the real environment variable of the same name, as in a cloud session with no local file. When the real environment lacks it too, the env is left out, with no issue.

A `secret_envs` that is not a list of texts makes every env a secret, with a warning.

## Wiring issues

The entry or the value is skipped or ignored, the wiring goes on, and the agent still starts.

- An entry that is not an object or has no `path`.
- An entry whose path reaches a folder with no `module.json`.
- One path listed twice in one file: the later entry is laid over the earlier.
- An `after` or `before` that names a module the list lacks, or the entry itself: the entry goes last. An entry that states both: `before` is ignored.
- A field of the wrong form, such as an `enabled` that is not `true` or `false`, or `options` that is not an object.
- A load order with `"inherit": false` that lacks a stock module of the engine's own profile: one line names the paths of those modules, since a later engine version may have added them.
- A module written for another breaking version of the engine (`upkeep.md`).
- A setting that is not an option of the module, most often a typing mistake.
- A secret env whose value a shared `envs.json` states.

## Seeing the result

The `load-order` call prints a profile's resolved load order: each module in order, as its folder with its label, with whether it loads and the file that each of its fields `path`, `enabled`, and `place` comes from, and each option that a load order sets, with its file, then each skipped entry, as its path with its reason and its file, then the warnings. `place` is the module's position in the list, and comes from the file that last moved it with `after` or `before`, else the file that introduced it.

```
python3 "<engine>/engine.py" load-order --profile <profile folder> [--project-profile <folder>]
```

The stock module `session-stack` shows the settings in effect too, with the file each value comes from (`upkeep.md`).
