# Modules

A module is a folder with a `module.json`. Nothing else makes a folder a module. It brings content, scripts, and wiring for agents to a session, and it only adds: it changes nothing of the engine or of another module. A profile names the folder of a module and lists that name in its load order (`load-order-and-settings.md`), so a module can be anywhere on a machine.

The baseline, the stock modules, and an architect's own modules all have the one form described here. `writing-a-module.md` goes through creating and filling one.

## The folders of a module

```
seed-library/
├── module.json                  what makes the folder a module: its features, options, envs, content-types, and scripts
├── README.md                    what the module is, with its features and its options
├── MAINTENANCE.md               how the module is tested and maintained
├── docs/                        how the module works, one document per concept
├── content/<type>/<item>        what an agent reads or a session uses (`content.md`)
├── features/<feature>/          the code of one thing the module does
│   ├── scripts/                 the scripts that an event of the agent, several items, or the architect starts
│   └── wiring/
│       ├── shared/              wiring code for every brand
│       └── <brand>/             wiring code for one brand
├── audit/items.json             what an audit of the module checks
└── __tests__/, __fixtures__/    the tests, and the files they read, in the module's own folder structure
```

Only `module.json` is required, and a module has only the folders it uses. Nothing outside a folder `wiring/<brand>/` names a brand of agent, but for an agent settings document (`brands.md`).

## `module.json`

```json
{
  "name": "seed-library",
  "description": "The work of a community seed library.",
  "engine_version": "<the engine's version>",
  "features": {
    "varieties": true,
    "status": true
  },
  "options": {
    "label_style": "plain",
    "status": { "show_count": true }
  },
  "envs": {
    "SEED_LIBRARY_SITE": { "description": "The library's public page" },
    "SEED_LIBRARY_TOKEN": { "description": "The key of the library's catalogue service", "secret": true }
  },
  "content_types": {
    "varieties": { "feature": "varieties" }
  },
  "scripts": {
    "status": "features/status/wiring/{brand}/status.py"
  }
}
```

The fields are written in this order, and a field with nothing in it is left out.

| Field | What it is | When it is missing |
|---|---|---|
| `name` | The module's label, shown beside its folder in messages. It identifies nothing: a module is identified by the path of its folder | The folder is shown alone |
| `description` | What the module is, shown by `engine.py load-order` | Nothing is shown |
| `engine_version` | The engine version the module was written for, in three numbers (`upkeep.md`). A module inside the engine states none | No check |
| `features` | Each feature of the module, with whether it is on by default | No features |
| `options` | Each option of the module with its default | No options |
| `envs` | The envs the module needs, by name | None |
| `content_types` | The content-types this module handles, for every loaded module, by name | It handles none |
| `scripts` | Scripts by name, each with its path relative to the module's folder | None is named |

A module has no type, no version of its own, no list of dependencies, no `enabled` flag, and no settings for another module. Which modules load, and when, is the profile's concern.

## Options

A module with several features has each option of one feature under that feature's name in `options`, as `options.<feature>.<option>`. An option of no single feature stays at the top. A module with one feature has its options flat. A profile states a value in the same shape, in `configuration.<name>.options` (`load-order-and-settings.md`), and an option in a condition of a text takes its dotted name (`content.md`). A limit on content is no option: no `module.json` states one, and a profile states it in its section `limits` (`load-order-and-settings.md`, *Limits*).

## Envs

Each name in `envs` is an object with a `description`, an optional `secret`, `true` or `false`, and an optional `filled_with`. A module lists each env that its texts name (`content.md`): a text that names an env which no loaded module lists is a wiring issue. A declared `secret` makes the env a secret wherever its value comes from. `load-order-and-settings.md` says where a machine states the values.

`"filled_with": "process_folder"` marks an env whose value is the process folder, so that setup fills it in with the folder it is given. Any other value is an issue and counts as not stated. A secret env cannot state the field: that is an issue too, and the field is ignored.

## Features

A feature is one thing that a module does, with its code in `features/<feature>/`. A profile switches each one on or off in its configuration (`load-order-and-settings.md`). Its name is lowercase letters, digits, and underscores, starting with a letter, since Python imports it. The order of `features` is the order in which a module's features run.

While a feature is off:

- its wiring is not loaded.
- a content-type declared with it is not handled.
- an item that states it is left out.
- a script in its folder is neither started nor allowed without a prompt.

A feature has no manifest, options, or load order of its own: all of them are the module's.

## Content-types

A content-type is a kind of content, such as instructions or a glossary. One module handles it by declaring it in `content_types`, and any loaded module brings content of that type by having a folder `content/<type>/`.

Each name in `content_types` is the content-type's name, lowercase letters and digits joined by single hyphens, and its value is an object:

| Field of a declaration | What it is | When it is missing |
|---|---|---|
| `path` | Where a module has its items of this type, relative to its folder. Each entry of that folder is an item, hidden ones left out, and a path that names a file is one item | `content/<name>` |
| `validator` | The Python file, relative to the module's folder, that reads one item (below) | `features/<feature>/validate.py`, when `feature` is stated |
| `feature` | The feature that handles the type | The module handles it whatever its features |
| `on_demand` | `true` or `false`: whether each entry is also a skill that the agent loads by its name | `false` |

- **One handler:** when several loaded modules declare one content-type, the one that loads last handles it. The type `amendments` is always the baseline's, and another declaration of it is a wiring issue.
- **Any order:** the handler can load before or after the modules that bring its content.
- **No handler:** content of a type that no loaded module handles is passed over silently.
- **Reaching a session:** handling a type only reads its items. With `on_demand`, each entry also reaches a session as a skill, with no wiring code: its name, its fields `description` and `body`, and its `filetypes` are the skill's. An entry without a body, or with a name of other characters than letters, digits, hyphens, and underscores, is a wiring issue and gives no skill. Otherwise the items reach a session when the module's wiring hands them on (`wiring.md`), as `examples/process-folder/modules/seed-library/` does with its feature `varieties`.
- **With the module `engine-content` off,** these skills still load by name and by description, since the brand's module writes them. The pointers by file pattern, the line added to each prompt, the loaded log, and the guard come from its feature `on_demand`.

### A validator

A validator file has one function:

```python
def validate(path, limits):
    return entries, problems
```

- **`path`** is one item.
- **`limits`** is a copy of the content-type's group of the profile's limits (`load-order-and-settings.md`, *Limits*), with `cut_percent` added: the limit `general.cut_percent` (`cut_percent_in` of `lib/options/caps.py` reads it, and the warnings of that file take it).
- **`entries`** is a list, each entry an object with `name`, a text, and `fields`, an object.
- **`problems`** is a list of texts, each a wiring issue of that item.

A validator that fails to load or raises is a wiring issue, and that content-type or that item gives no entry.

## Scripts

A script sits in the first of these places that fits:

1. `scripts/` of the item, when only that item uses it.
2. `scripts/` of the feature that uses it, or from which several items share it. A script of one brand sits in that feature's `wiring/<brand>/`.
3. The engine's library, when several modules of the engine need it.

Every script is a Python file (`.py`) and starts through the engine's entry script, in the current folder:

```
python3 "<engine>/engine.py" run [--profile <folder>] [--project-profile <folder>] [--brand <brand>] <module path> <script> [arguments...]
python3 "<engine>/engine.py" run --wired <wired folder> <module path> <script> [arguments...]
```

- **`<module path>`** takes the four forms of a path of `load-order-and-settings.md`, and a relative one is from the current folder. Only the `module.json` there is read, so the module need not be in the profile.
- **`<script>`** is a name of `scripts` in `module.json`, or the path in the module of a file in a `scripts/` folder, such as `content/skills/seed-intake/scripts/list_catalogue.py`.
- **`{brand}`** is the one placeholder that a path in `scripts` may hold. It is filled with the brand of the session, or with the brand given, so one name starts the right file of each brand.
- **The profile** is the session's inside a session. Outside, `--profile` names it.
- **`--wired`** takes the whole session from a wired folder, in place of the other options and of the session's own variables. A line written into a wired folder always states it, so the line works in a session that no launcher started. A script has no such option of its own: to run one for another session, pass `--wired` to `run`.

`run_line` of `lib/runs/runs.py` builds the line that a wiring writes, with the Python that ran the wiring, so the line needs no command on the path. `event_run_line` of the same file builds the line that an event of the agent starts. It exits 0 when the engine's folder has moved, so that a session that is still open is never blocked or woken by it.

### What a script gets

- **The environment:** the profile's envs as text, secrets included (`load-order-and-settings.md`), and the module's real folder in `ENGINE_MODULE_FOLDER`. Without a profile, no env is set.
- **Its imports:** the engine's packages by name (`lib/docs/imports.md`), and other files of its module by relative imports (`lib/docs/own-files.md`).
- **Its session,** through the functions of `baseline/features/entry/script_session.py` and in no other way. Each raises `ScriptSessionError` with the reason when what it needs is missing:

| Function | What it gives |
|---|---|
| `script_module_folder`, `script_module_key` | The real folder of the script's module, and its module key (*A module's name and key*) |
| `script_wired_module_folder` | The module's folder in the session's wired folder (`wiring.md`) |
| `script_engine_root` | The engine's root a script works on: the one given, else the session's, else the engine that runs the script |
| `script_profile` | The profile that the script runs under: the engine's root, the home folder, the session's profile folder, and the module's folder |
| `script_module_settings` | The script's own module with its resolved settings, from a `script_profile`. The profile must load the module, and a script reads the settings of no other |
| `resolve_script_profile` | The whole resolved profile: the one given, else the session's, with a project's profile laid over it |
| `run_profile_folders` | The folders of that profile and of the project's profile |
| `session_places` | The places file of the session's wired folder (`wiring.md`) |
| `script_sessions_folder` | The profile's `.local/sessions/`, where `find_session_folder` and `make_session_folder` of `lib/sessions/folders.py` give a session's folder |

**Its exit code** comes back as it is. When a script cannot be found or started, its feature is off, or the places file of the folder given with `--wired` does not list its module, the code is `START_FAILURE_EXIT_CODE` of `baseline/features/entry/script_output.py`. `USAGE_EXIT_CODE` of the same file always comes from the script itself, so a caller can read it as a deliberate answer, such as a block.

### A module's name and key

Both are made from the path of the module's folder, and never from the `name` of its `module.json`:

- **The module key** is the folder's final name in lowercase with every run of other characters as one hyphen, then a hyphen and a hash of the folder's full path. So two modules whose folders share a final name never share a key.
- **The module name** is the same words without the hash, with `engine-` before them for a module of the engine, such as `engine-usage` for the engine's `modules/usage/`. A module outside the engine has its whole key as its name when its folder's name has no such words, or gives a name that another module has. In a wired folder, only the loaded modules count. *A module's data*, below, says which count for the folder of its data, so a module can have the plain name in one and its key in the other.

### A module's data

A module's data for a profile is in the profile's `.local/modules/<module name>/`. `data_folder(<module key>)` of the places gives the folder, to a connector as `context.places` and to a script through `session_places`. The module makes the folder when it first writes there.

The folder is the same in every project: whether another module has the name is judged among the engine's modules and all those that the launched profile and the ones it builds on name, loaded or not. A module that only a project's profile names has its module key as its folder's name, so that two projects never share data.

## How modules meet

A module's code uses the baseline and the engine's library, and never the code of another module. Two modules share only a name: that of a content-type, which one brings and the other handles, of a handed form, which one hands and the other reads (`wiring.md`), or of a text, which one brings and the other amends (`content.md`).

A module may name another module, such as to amend its skill, without depending on it. What no loaded module picks up is not used, with no warning, and nothing fails. So a module that is off never breaks another, but what it handled or showed is gone (`stock-modules.md`).

## Wiring issues of a module

`wiring.md` says what a wiring issue is. These concern a module:

- A `module.json` that cannot be read or holds no object, a `name` that is no text, an `engine_version` that is not three numbers, or `options` that is no object or that lists `features`. The module does not load.
- A module written for another breaking version of the engine (`upkeep.md`). It still loads.
- A `description` that is no text, an entry of `envs` of the wrong form, and a `filled_with` that is unknown or stated for a secret. The part is left out.
- A text that names an env which no loaded module lists in `envs`.
- A feature whose name or switch is of the wrong form, and a folder of `features/` that `module.json` does not list. Neither loads.
- A content-type declaration of the wrong form, with a path that leaves the module's folder, or with a feature that the module does not list. That declaration is left out.
- A script whose path is missing, leaves the module's folder, or holds a placeholder other than `{brand}`. That script is left out.
- An item that its validator finds wrong, that states a feature its module does not list, or whose routing fields are wrong. It is left out.
- A connectors file that fails to load, or a connector that raises (`wiring.md`).
