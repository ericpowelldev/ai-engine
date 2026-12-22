# Load order and settings

A profile states which modules load, in which order, and with which settings in its `load-order.json`, and named values in its `envs.json`. Both are laid over what the profile inherits, so a profile states only what differs.

## The load order

```json
{
  "modules": [
    { "path": "../../modules/seed-library", "options": { "label_style": "dated" }, "after": "engine:modules/content" },
    { "path": "engine:modules/atlas", "enabled": false },
    { "path": "engine:modules/workers", "options": { "hang_seconds": 900, "features": { "limits": false } } },
    { "path": "engine:modules/statusline", "remove": true }
  ]
}
```

A module that the load order lacks does not load. Where two modules bring the same thing, the later one wins.

| Field of an entry | What it is | Default |
|---|---|---|
| `path` | The folder of the module, in one of the four forms of a path (below). Required | |
| `enabled` | Whether the module loads. An entry that is off keeps its place in the list | `true` for an entry that introduces a module, else the inherited value |
| `options` | The module's settings, laid over what is there | Nothing changes |
| `after`, `before` | The path of a module to put this one right after or right before | A new entry goes last, and an entry laid over another keeps its place |
| `remove` | `true` takes the module at this path out of the list. When the list has no such module, nothing happens | Nothing is removed |

The entries of a file are applied to the inherited list in the order written. An entry whose path reaches a listed module is laid over that module's entry, and any other introduces its module. Beside the list, `"inherit": false` makes the file replace the inherited list whole, with the options that it set for the baseline too.

**The baseline** is the first module of every profile. A load order need not list it, and cannot turn it off, move it, or remove it. An entry with the path `engine:baseline` sets its options. Its features are fixed.

### Paths

A path is written in one of four forms, and in no other. The same forms hold for `after`, `before`, and `extends` (`profiles.md`).

| Form | Example | Resolved |
|---|---|---|
| Relative | `../../modules/seed-library` | From the folder of the file that states it, so a path in `.local/load-order.json` is from `.local/` |
| Absolute | `/Volumes/shop/till` | As written |
| Home | `~/process/modules/recipes` | From the home folder |
| Engine | `engine:modules/usage` | From the engine's own folder, written with `/` |

A path has no variables and no other named folders. Two paths are one module when they reach one folder, once `~` is expanded and links are followed.

## The settings

A module's settings are its options and the switches of its features. Their defaults are in the module's `module.json`, and its README describes them. A value that no file states takes its default silently.

- **An option** is set in `options.<option>` of the module's entry.
- **A feature** is switched in `options.features.<feature>`, with `true` or `false` (`modules.md`, *Features*).
- **By content-type:** in a module that handles content-types, `limits` is an object by content-type, and so are some other options, as the module's README says:

```json
{ "path": "engine:modules/content", "options": { "limits": { "skills": { "description_chars": 500 } } } }
```

## The envs

```json
{
  "envs": { "SEED_LIBRARY_SITE": "https://seed-library.example" },
  "secret_envs": ["SEED_LIBRARY_TOKEN"]
}
```

| Part of `envs.json` | What it is |
|---|---|
| `envs` | Named text values that every script the engine runs through `engine.py run` gets as environment variables, and that a module's wiring can use, such as the placeholder `{{ENV:<name>}}` in a text (`content.md`) |
| `secret_envs` | The names of the envs whose values are secrets |

- **Only scripts get them.** A launch sets no env into the agent's environment, so a secret never enters it.
- **A secret's value** is also withheld from every module's wiring, so it never reaches a wired folder.
- **The names in `secret_envs`** are joined from every file, so a profile adds secret names and never clears one that a profile beneath it names. A `secret_envs` that is not a list of texts makes every env a secret, with a warning.
- **An env whose value is empty,** or a secret env that no file states, takes the value of the real environment variable of its name, as in a cloud session with no local file. When the environment lacks it too, the env is left out, with no issue.
- **Each value is used as written.** A `~` or a relative path in it is not expanded.
- **Never set for a script:** an env that would replace a variable of the session, or one of the machine that `MACHINE_VARIABLES` in `baseline/features/launching/variables.py` lists, compared without case. Neither is an env whose name is not letters, digits, and underscores with no digit first, or whose value holds a null character. Standard error has a line for each.

## The local files

`.local/load-order.json` and `.local/envs.json` have the same form as the shared files, and hold what belongs to one machine: a path that is valid there only, and every secret, since `.local/` is never shared:

```json
{
  "modules": [
    { "path": "/Volumes/shop/till", "after": "engine:modules/content" },
    { "path": "~/process/modules/recipes", "options": { "api_key": "<the secret value>" } }
  ]
}
```

## The order of merging

Load orders, settings, and envs all merge in one order, from the weakest to the strongest:

1. The defaults of each module's `module.json`.
2. For each profile, from the engine's own profile to the launched one: its shared file, then its file in `.local/`.
3. A project's profile laid over the launched one: its shared file, then its file in `.local/` (`project-profiles.md`).

So a local file wins over the shared file of its own profile, and never over a profile that extends it.

Settings and envs merge by one rule:

- **An object** is merged key by key, to any depth.
- **A list replaces the list beneath it whole,** and an empty list does too.
- **`false` and `0`** are values, and replace.
- **An empty value never replaces anything.** An empty text, an empty object, and `null` leave the value beneath them as it is.

## Seeing the result

```
python3 "<engine>/engine.py" load-order [--profile <profile folder>] [--project-profile <folder>]
```

It prints what is in effect for a profile, each part with the file or the module it comes from, and writes nothing. In a session, the profile is the session's unless the call names one. It shows:

- the chain of profiles, and a project's profile laid over it.
- each module in load order, with its features and its settings, and the entries that do not load, with the reason.
- the flow: the session's, when the profile is the session's and one is selected, else the option `default_flow`.
- what each module's agent settings document enforces or ignores for the session's brand (`lib/forms/forms.md`).
- the envs, with each secret hidden.
- the issues of resolving the profile.

## Wiring issues

The entry or the value is skipped or ignored, the wiring goes on, and the agent still starts.

- An entry that is not an object, has no `path`, or reaches a folder with no `module.json`.
- One path listed twice in one file: the later entry is laid over the earlier.
- An `after` or `before` that names a module the list lacks, or the entry itself: the entry goes last. An entry that states both: `before` is ignored.
- A field of the wrong form, such as an `enabled` that is not `true` or `false`, or `options` that is not an object.
- An entry that tries to turn off, move, or remove the baseline, to place a module before it, or to switch one of its features.
- A load order with `"inherit": false` that lacks a stock module of the engine's own profile: one line names the paths of those modules, since a later engine version may have added them.
- A module written for another breaking version of the engine (`upkeep.md`). It still loads.
- A setting that is not an option of the module, or a switch of a feature it does not have, most often a typing mistake.
- A secret env whose value a shared `envs.json` states.
