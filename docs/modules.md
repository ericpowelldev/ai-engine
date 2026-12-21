# Modules

A module is a folder with a `module.json`. Nothing else makes a folder a module. It brings to a session content, procedures, scripts, and wiring for agents, and it only adds: it changes nothing of the engine or of another module. A profile loads a module by the path of its folder (`load-order-and-settings.md`), so a module can be anywhere on a machine.

Every module has the one form described here. A stock module is a module in `<engine>/modules/` that the engine's own profile lists (`stock-modules.md`), and a module of an architect's own, in the process folder or anywhere else, works the same way. `writing-a-module.md` goes through creating and filling one.

## The folders of a module

```
seed-library/
├── module.json          what makes the folder a module
├── README.md            what the module is, its options, scripts, procedures, and forms
├── MAINTENANCE.md       how the module is tested and maintained
├── docs/                how the module works, one document per concept
├── content/
│   └── <content-type>/  content of one content-type, one folder per content-type
├── procedures/          documents that a session follows when started by name
├── utils/
│   └── <topic>/         scripts and their tests, one folder per topic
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
    "catalogue": "utils/catalogue/list.sh"
  }
}
```

| Field | What it is | When it is missing |
|---|---|---|
| `name` | The module's own label, which creating sets. In a profile, the name of the module's entry in the load order identifies the module, and the two are usually the same | Empty |
| `engine_version` | The engine version the module was written for, in three numbers. A version with another breaking number is a warning (`maintenance.md`) | No check |
| `options` | Each option of the module with its default. A profile's settings are merged over them under the module's entry name (`load-order-and-settings.md`) | No options |
| `content_types` | The content-types this module handles, for every loaded module (below) | It handles none |
| `scripts` | The module's scripts by name, each with its path relative to the module's folder (below) | It has none |

A module has no type, no role, no version of its own, no list of dependencies, and no `enabled` flag. It names no other module, in its code, its defaults, or its documents, and holds no settings for another module. A procedure of another module is named by its own name, never by the module that brings it. Which modules load, and when, is the load order's concern.

## Content-types and content

A content-type is a kind of content, such as instructions or a glossary. One module handles a content-type by declaring it in `content_types`, and any loaded module brings content of that type by having a folder `content/<content-type>/`.

| Field of a declaration | What it is |
|---|---|
| `name` | The content-type's name: lowercase letters and digits joined by single hyphens |
| `path` | Where a module keeps items of this type, relative to its folder, usually `content/<content-type>` |
| `validator` | The Python file, relative to the module's folder, that reads one item into entries |
| `on_demand` | Optional, `true` or `false`: whether the entries are content loaded on demand, which the agent loads when the work reaches it. Without it, `false` |

`path` and `validator` stay inside the module's folder. When several loaded modules declare one content-type, the one that loads last handles it, and every other declaration of that name is set aside. Which module handles each content-type is settled from every `module.json` before any content is gathered, so the module that handles a content-type can load before or after the modules that bring its content.

At each wiring, the validator of the handling module reads the items of every loaded module, in load order: each entry of the content-type's folder, in name order, hidden ones left out. An entry of a later module replaces an entry of the same name of an earlier one. The validator receives the option `limits` of the handling module as the profile's settings resolve it, so a profile sets the limits of a content-type under the entry name of the module that handles it. The form of an item is the handling module's: its README describes it. `../baseline/docs/content.md` gives the validator's function and what it returns.

Two fields of an entry route it, when its content-type's form has them: `wiring` keeps an entry to some brands, agent roles, or platforms, and `filetypes` lists the file patterns that the entry's work is recognized by.

The stock modules named `content-type-<type>` each handle one content-type (`stock-modules.md`). Content of a content-type that no loaded module handles is ignored, with a warning.

## Procedures

A procedure is a set of steps that a session follows when it is started by name. A module brings one as a markdown document in `procedures/`, with no code:

```markdown
---
name: seed-intake
description: Log the seeds that a member returns from their harvest, and label each packet.
started_by: both
input: the member's name
---

1. For each packet, note its variety, its harvest year, and its donor.
2. Add each logged variety to the catalogue.
```

| Field | What it is |
|---|---|
| `name` | The procedure's name, which is the file's name without `.md`. A `name` that differs is a warning |
| `description` | What the procedure does, which tells when to start it |
| `started_by` | Who may start it: `agent`, `user` (the person working in the session), or `both`. Without it, the default that `DEFAULT_STARTED_BY` of `baseline/contributions/procedures.py` states |
| `input` | Optional: what the procedure is started with |
| `brand_keys` | Optional: a group of keys per brand, each read only by that brand's wiring |

The body is the steps. A procedure of a later module replaces a procedure of the same name of an earlier one. A text names a procedure as `{{PROCEDURE:<name>}}`, and a name that no loaded module brings is a warning. A brand's wiring writes each procedure in that agent's form (`contributions-and-wiring.md`).

## Scripts and the runner

A module's script is a Python file (`.py`) or a Bash file (`.sh`) that `scripts` of `module.json` names. Its path is relative to the module's folder and stays inside it. The one placeholder a path may hold is `{brand}`, which the runner fills with the brand of the session, or with the brand given to it, so that one script name starts the right file of each brand's wiring:

```json
"scripts": {
  "catalogue": "utils/catalogue/list.sh",
  "status": "wiring/{brand}/status.py"
}
```

Every script starts through the engine's entry script, by the entry name of its module in the load order:

```
"<engine>/baseline/scripts/run.sh" run [--profile <folder>] [--brand <brand>] <entry name> <script> [arguments...]
"<engine>/baseline/scripts/run.sh" run --wired <wired folder> <entry name> <script> [arguments...]
```

The runner finds the module in the session's load order, fills `{brand}`, checks that the file stays inside the module's folder, and starts it with the engine's root on the Python path and its entry name in the variable `ENGINE_ENTRY_NAME`. The script's exit code comes back as it is, and a script that cannot be found or started gets an exit code of its own, so that only a script's own exit counts as its answer. A line written with `--wired` names the wired folder, so it works in a session that no launcher started. `../baseline/docs/scripts.md` gives every option, the exit codes, and the functions through which a script reads its session, its module's settings, and its places.

A script reaches its own module's settings and data by its entry name, never by its folder's name: the data of a module for a profile is in the profile's `.local/modules/<entry name>/` (`profiles.md`).

## How modules meet

Modules meet through neutral forms, never through names. A module brings content of a type, or hands a value in a form, and whichever loaded module handles that type or reads that form picks it up. Neither module names the other: the name of the form is the only thing the two share. When nothing picks a value up, the wiring says so in a warning, and nothing fails.

- **Content-types:** a module brings content, and the module that handles the type reads it (above).
- **Contributions:** procedures, the always-on text, and content loaded on demand, which the baseline collects from every module and a brand's wiring writes (`contributions-and-wiring.md`).
- **Handed forms:** values that one module's wiring hands and another's reads, such as a part for the status line. Each form is stated in `lib/forms/`, and `lib/forms/forms.md` lists them (`contributions-and-wiring.md`).
- **Amendments:** a module changes a part of a text that another module brings, naming the text and its part and never the module that brings it (`contributions-and-wiring.md`).

A module's code uses the baseline and the engine's library (`library.md`), and never the code of another module.

## Warnings of a module

Each is a wiring issue: the part that is wrong is left out, the wiring goes on, and the agent still starts. Each names the module by its entry name.

- A `module.json` that cannot be read or holds no object, a `name` that is no text, an `engine_version` that is not three numbers, or `options` that is no object. The module does not load.
- A module written for another breaking version of the engine. It still loads.
- A content-type declaration of the wrong form, with a path that leaves the module's folder, or declared twice in one `module.json`. That declaration is left out.
- A script whose path is missing, leaves the module's folder, or holds a placeholder other than `{brand}`. That script is left out.
- Content of a content-type that no loaded module handles. It is ignored.
- An item of content that its validator finds wrong, or an entry whose routing fields are wrong. It is left out.
- An item of `procedures/` that is no markdown document, a frontmatter `name` that differs from the file's, and a `{{PROCEDURE:<name>}}` that no loaded module brings.
- A setting that the module's `options` lack (`load-order-and-settings.md`).
- A connectors file that fails to load, or a connector that raises (`contributions-and-wiring.md`).
