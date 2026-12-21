---
name: create-module
description: Settle what a new module is (its name, its folder, the profile that loads it, and what it brings) through a short interview, then create it with the engine, with its layout only.
started_by: user
input: the module's name and what it is for
---

# Create module

A module is a folder with a `module.json` that brings content, procedures, scripts, and wiring for a session. A profile loads it by its path. Settle what the new module is with the architect, then create it with the engine, with its layout only. Its content goes in later, one entry at a time. Ask only for what the input and the session leave open, one question at a time.

## 1. Gather

Settle each of these:

- **What it is for:** the work whose content the module brings. Content that holds for one project belongs to that project's own module, and content that holds wider belongs to a module of that work.
- **The name:** lowercase letters and digits joined by single hyphens. It names the module's entry in a load order, so it differs from the names of the other modules that the profile loads.
- **The folder:** a new or empty folder whose parent exists. The process folder for an architect's own profiles and modules has a `modules/` folder with one folder per module, so suggest `modules/<name>/` of it when the architect keeps one, else a folder in the folder the session started in. Create nothing until the architect confirms the place or names another. A project's own module is recommended at `.module/` in the project's root, beside its `.profile/`.
- **The profile that loads it:** the folder of a profile whose `load-order.json` gets the module's entry, such as the session's profile in `$ENGINE_PROFILE_FOLDER`, or a project's `.profile/`. With none, the module is created and no profile loads it yet.

## 2. Create

Run:

```
"$ENGINE_ROOT/baseline/scripts/run.sh" create-module --folder <folder> [--name <name>] [--profile <profile folder>]
```

It creates the module from the engine's template: a `module.json` with the name, the engine's version from its `version.json`, and empty `options`, `content_types`, and `scripts`; a `README.md` and a `MAINTENANCE.md` whose sections each say what to write; an `audit/items.json` with an empty list of audit items; and the empty folders `content/`, `procedures/`, and `wiring/shared/`. With `--profile`, it adds the module's entry to that profile's `load-order.json`, by a path relative to that file. The name is the folder's name unless `--name` gives one. When it refuses, it prints the problem and creates nothing: tell the architect why in one line, ask for the value to change, and run it again.

## 3. Describe it

Write the module's `README.md` from what step 1 settled: its title is the module's name, and its first lines say what the module is for and what it will bring. Fill in each other section as its line says, with what the module has so far. Leave `MAINTENANCE.md` and `audit/items.json` as they are until the module has content.

## 4. Report

Report the module's folder, its name, and the load order that got its entry, or that none did. Say these things:

- Content goes into the module one entry at a time: a content-type's content in `content/<content-type>/`, and a procedure as a document in `procedures/`.
- A profile that loads the module gets its content at the next wiring, which `"$ENGINE_ROOT/baseline/scripts/run.sh" wire --profile <profile folder> --brand <brand>` runs.
- A module that no profile loads yet is added to a load order by an entry with its name and its path.
