---
description: Settle what a new module is (what it is for, its name, its folder, and the profile that loads it) through a short interview, confirm it with the architect, then create it with the engine, with its layout only.
triggered_by: architect
input: the module's name and what it is for
feature: creation
---

# Create module

A module is a folder with a `module.json` that brings content and features for a session. A profile loads it by its path. Settle what the new module is with the architect, then create it with the engine, with its layout only. Its content and features go in later. Ask only for what the input and the session leave open, one question at a time. The architect gives the name and the folder of the module: a suggestion is only a suggestion, and nothing is created until the architect confirms it.

## 1. Gather

Settle each of these, in this order:

- **What it is for:** the work whose content the module brings. Content that holds for one project belongs to that project's own module, and content that holds wider belongs to a module of that work.
- **The name:** the module's label, written as `name` in its `module.json` and shown beside its folder wherever the engine names the module. Ask the architect for it, unless the input gives it. When the work suggests a fitting name, offer it in the question, and use it only once the architect accepts it. Another module may have the same name.
- **The folder:** a new or empty folder whose parent exists. Ask the architect where it goes, unless the input gives it. Suggest the folder `<name>/` inside the folder the session started in. When the session shows a folder that already holds other modules of the architect, also suggest `<name>/` inside that folder, as a second choice. For a project's own module, suggest `.module/` at the project's root, beside its `.profile/`, as the second choice. The architect picks one of them or names another folder.
- **The profile that loads it:** the folder of a profile whose `profile.json` gets the module, such as the session's profile in `$ENGINE_PROFILE_FOLDER`, or a project's `.profile/`. With none, the module is created and no profile loads it yet.

## 2. Confirm

Before the call, say in one message the folder, the name, and the profile that loads the module, or that none does, and ask the architect to confirm them. Run step 3 only on the architect's yes. When the architect changes a value, settle it as step 1 says and confirm again.

## 3. Create

Run `{{SCRIPT:engine-word}} create-module --folder <folder> --name <name> [--profile <profile folder>]`.

It creates the module from the engine's template: a `module.json` with the name and the engine's version, each other field being added once the module has something for it; a `README.md` and a `MAINTENANCE.md` whose sections each say what to write; an `audit/items.json` with an empty list of audit items; and the folders `content/` and `features/`, each with an empty `.gitkeep` so that git keeps it. With `--profile`, it names the module in that profile's `profile.json`: a short name made from the module's folder, with the module's path under `modules`, and the name at the end of `load_order`, which becomes `["...", "<name>"]` when the profile states none. It refuses when the short name is taken, or when the profile already names the folder. When it refuses, it prints the problem and creates nothing: tell the architect why in one line, ask for the value to change, confirm it as step 2 says, and run it again.

## 4. Describe it

Set `description` in the module's `module.json` to one sentence on what the module is for. Write the module's `README.md` from what step 1 settled: its title is the module's name, and its first lines say what the module is for and what it will bring. Fill in each other section as its line says, with what the module has so far. Leave `MAINTENANCE.md` and `audit/items.json` as they are until the module has code or content.

## 5. Report

Report the module's folder, its name, and the profile that got it, or that none did. Say these things:

- A module starts with `content/` and `features/`, and gets each other folder or file when it has something for it:

  | Folder or file | What goes there |
  |---|---|
  | `content/<content-type>/<item>/` | What an agent reads or a session uses: a folder with a `README.md` that has a frontmatter, an optional `scripts/`, and background documents. Some content-types have one file per item, as their module says |
  | `features/<topic>/` | The code of one topic, with `scripts/` for the files that are started on an event of a session, by a skill, or by the architect, and `wiring/shared/` or `wiring/<brand>/` for its connectors |
  | `docs/` | One document per concept |
  | `audit/items.json` | The questions that an audit asks of the module's content |
  | `__tests__/`, `__fixtures__/` | The tests and their fixtures, mirroring the folders above |

- A feature is listed in `features` of `module.json` with `true` or `false`, and a profile switches it with `configuration.<module>.features.<feature>`.
- A profile that loads the module gets it at the next wiring, which `{{SCRIPT:engine-word}} wire --profile <profile folder> --brand <brand>` runs.
- A module that no profile loads yet is added to a profile by naming its path under `modules` and listing the name in `load_order`.
