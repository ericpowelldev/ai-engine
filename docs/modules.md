# Modules

A module is a folder with a `module.json`. Nothing else makes a folder a module. It brings to a session content, procedures, scripts, and wiring for agents, and it only adds: it changes nothing of the engine or of another module. A profile loads a module by the path of its folder (`load-order-and-settings.md`), so a module can be anywhere on a machine.

Every module has the one form described here. A stock module is a module in `<engine>/modules/` that the engine's own profile lists (`stock-modules.md`), and a module of an architect's own, in the process folder or anywhere else, works the same way. `writing-a-module.md` goes through creating and filling one.

## The folders of a module

```
seed-library/
├── module.json          what makes the folder a module
├── README.md            what the module is, and its options
├── MAINTENANCE.md       how the module is tested and maintained
├── docs/                how the module works, its scripts, procedures, and forms, one document per concept
├── content/
│   └── <content-type>/  content of one content-type, one folder per content-type
├── procedures/          documents that a session follows when started by name
├── utils/
│   └── <topic>/         scripts, one folder per topic
├── wiring/
│   ├── shared/          wiring code for every brand
│   └── <brand>/         wiring code for one brand, one folder per brand
└── audit/
    └── items.json       what an audit of the module checks
```

Only `module.json` is required. Every other folder and file is there when the module uses it. `__tests__/` holds the module's tests, in the module's own folder structure. `__fixtures__/` holds the files those tests read, in the same structure.

`module.json`, `content/`, `procedures/`, `utils/`, `wiring/shared/`, `audit/`, and the module's documents name no brand of agent. Only a folder `wiring/<brand>/` holds code or words of one brand (`brands.md`).

## `module.json`

```json
{
  "name": "seed-library",
  "engine_version": "<the engine's version>",
  "options": {
    "label_style": "plain",
    "limits": {}
  },
  "content_types": [
    { "name": "varieties", "path": "content/varieties", "on_demand": true, "validator": "utils/varieties/validate.py" }
  ],
  "scripts": {
    "catalogue": "utils/catalogue/list.py",
    "status": "wiring/{brand}/status.py"
  }
}
```

| Field | What it is | When it is missing |
|---|---|---|
| `name` | The module's label: shown beside the module's folder in messages and in the output of the engine's calls, for reading only. It identifies nothing, keys nothing, and defaults nothing: a module is identified by the path of its folder. Creating a module writes it from the required `--name` | The folder is shown alone |
| `engine_version` | The engine version the module was written for, in three numbers. A version with another breaking number is a warning (`upkeep.md`) | No check |
| `options` | Each option of the module with its default. The `options` of the module's entries in a profile's load order are merged over them (`load-order-and-settings.md`) | No options |
| `content_types` | The content-types this module handles, for every loaded module (below) | It handles none |
| `scripts` | The module's scripts by name, each with its path relative to the module's folder (below) | It has none |

A module has no type, no role, no version of its own, no list of dependencies, no `enabled` flag, and no settings for another module. Which modules load, and when, is the load order's concern.

## Content-types and content

A content-type is a kind of content, such as instructions or a glossary. One module handles a content-type by declaring it in `content_types`, and any loaded module brings content of that type by having a folder `content/<content-type>/`.

| Field of a declaration | What it is |
|---|---|
| `name` | The content-type's name: lowercase letters and digits joined by single hyphens |
| `path` | Where a module keeps items of this type, relative to its folder, usually `content/<content-type>` |
| `validator` | The Python file, relative to the module's folder, that reads one item into entries |
| `on_demand` | Optional, `true` or `false`: whether the entries are content loaded on demand, which the agent loads when the work reaches it. Without it, `false` |

`path` and `validator` stay inside the module's folder. When several loaded modules declare one content-type, the one that loads last handles it, and every other declaration of that name is set aside. Which module handles each content-type is settled from every `module.json` before any content is gathered, so the module that handles a content-type can load before or after the modules that bring its content.

At each wiring, the validator of the handling module reads the items of every loaded module, in load order: each item of the content-type's folder, in name order, hidden ones left out. An entry of a later module replaces an entry of the same name of an earlier one. The validator receives the option `limits` of the handling module as the profile's settings resolve it, so a profile sets the limits of a content-type in the `options` of the entry of the module that handles it. The form of an item is the handling module's: its README describes it. `../baseline/docs/content.md` gives the validator's function and what it returns.

Two fields of an entry route it, when its content-type's form has them: `wiring` keeps an entry to some brands, agent roles, or platforms, and `filetypes` lists the file patterns that the entry's work is recognized by.

The stock modules named `content-type-<type>` each handle one content-type (`stock-modules.md`). Content of a content-type that no loaded module handles is passed over silently.

## Procedures

A procedure is a set of steps that a session follows when it is started by name. A module brings one as a markdown document in `procedures/`, with no code:

```markdown
---
name: seed-intake
description: Log the seeds that a member returns from their harvest, and label each packet.
input: the member's name
---

1. For each packet, note its variety, its harvest year, and its donor.
2. Add each logged variety to the catalogue.
```

| Field | What it is |
|---|---|
| `name` | The procedure's name, which is the file's name without `.md`. A `name` that differs is a warning |
| `description` | What the procedure does, which tells when to start it |
| `started_by` | Optional: `architect` when only the architect may start it, the one value that `STARTED_BY_VALUES` of `lib/forms/procedure.py` lists. Without it, the architect and the agent may both start it |
| `input` | Optional: what the procedure is started with |
| `text_name` | Optional: the name by which content steps know the procedure's texts (`lib/forms/forms.md`) |
| `brand_keys` | Optional: a group of keys per brand, each read only by that brand's wiring |

A document with a frontmatter (a procedure, a guide) opens with it between two lines of `---`, and `lib/documents/frontmatter.py` reads it. Each line of the frontmatter is `key: value`. A value is a plain text, a quoted text, a list in brackets in JSON's form, or a list of `- item` lines indented below its key. A key with no value opens a group, whose keys are indented by two spaces more.

The body is the steps. A procedure of a later module replaces a procedure of the same name of an earlier one. A text names a procedure as `{{PROCEDURE:<name>}}`, and a name that no loaded module brings is a warning. A brand's wiring writes each procedure in that agent's form (`contributions-and-wiring.md`).

## Scripts and the runner

A module's script is a Python file (`.py`) that `scripts` of `module.json` names. Its path is relative to the module's folder and stays inside it. The one placeholder a path may hold is `{brand}`, which the runner fills with the brand of the session, or with the brand given to it, so that one script name starts the right file of each brand's wiring:

```json
"scripts": {
  "catalogue": "utils/catalogue/list.py",
  "status": "wiring/{brand}/status.py"
}
```

Every script starts through the engine's entry script, by the path of its module's folder, in one of the four forms of a path (`load-order-and-settings.md`), where a relative path is from the current folder:

```
python3 "<engine>/engine.py" run [--profile <folder>] [--project-profile <folder>] [--brand <brand>] <module path> <script> [arguments...]
python3 "<engine>/engine.py" run --wired <wired folder> <module path> <script> [arguments...]
```

The runner resolves the module path, reads the `module.json` of that folder, fills `{brand}`, checks that the file stays inside the module's folder, and starts it with `PYTHONPATH` set to the engine's folder, the real path of the module's folder in the variable `ENGINE_MODULE_FOLDER`, and the profile's envs. It looks up no module to find the folder; only a script that asks for its module's settings needs the profile to load a module at that folder. The script's exit code comes back as it is, and a script that cannot be found or started gets an exit code of its own, so that only a script's own exit counts as its answer. A line written with `--wired` names the wired folder, so it works in a session that no launcher started. `../baseline/docs/scripts.md` gives every option, the exit codes, and the functions through which a script reads its session, its module's settings, and its places.

A script reaches its own module's settings and data by its module key, which is made from the path of its module's folder: the folder's final name in lowercase with every run of other characters as one hyphen, then a hyphen and a hash of the folder's full path (`lib/names/names.py`). So two modules whose folders share a final name never share a key. The data of a module for a profile is in the profile's `.local/modules/<module key>/` (`profiles.md`).

## How modules meet

Modules meet through neutral forms. A module brings content of a type, or hands a value in a form, and whichever loaded module handles that type or reads that form picks it up. Neither module needs to name the other: the name of the form is the only thing the two share. A module may name another module, such as to amend its procedure, without depending on it. When no loaded module picks a value up, the value is not used, with no warning, and nothing fails.

- **Content-types:** a module brings content, and the module that handles the type reads it (above).
- **Contributions:** procedures, the always-on text, and content loaded on demand, which the baseline collects from every module and a brand's wiring writes (`contributions-and-wiring.md`).
- **Handed forms:** values that one module's wiring hands and another's reads, such as a part for the status line. Each form is stated in `lib/forms/`, and `lib/forms/forms.md` lists them (`contributions-and-wiring.md`).
- **Amendments:** a module changes a part of a text that another module brings, naming the text and its part (`contributions-and-wiring.md`).

A module's code uses the baseline and the engine's library (`../lib/docs/imports.md`), and never the code of another module.

## Wiring issues of a module

The part that is wrong is left out, the wiring goes on, and the agent still starts. Each shows the module as its folder, with its label beside it.

- A `module.json` that cannot be read or holds no object, a `name` that is no text, an `engine_version` that is not three numbers, or `options` that is no object. The module does not load.
- A module written for another breaking version of the engine. It still loads.
- A content-type declaration of the wrong form, with a path that leaves the module's folder, or declared twice in one `module.json`. That declaration is left out.
- A script whose path is missing, leaves the module's folder, or holds a placeholder other than `{brand}`. That script is left out.
- An item of content that its validator finds wrong, or an entry whose routing fields are wrong. It is left out.
- An item of `procedures/` that is no markdown document, a frontmatter `name` that differs from the file's, and a `{{PROCEDURE:<name>}}` that no loaded module brings.
- A setting that the module's `options` lack (`load-order-and-settings.md`).
- A connectors file that fails to load, or a connector that raises (`contributions-and-wiring.md`).
