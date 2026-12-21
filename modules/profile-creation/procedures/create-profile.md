---
name: create-profile
description: Settle what a new profile is (its work, its name, its description, its folder, its brands, the profile it builds on, its modules, and its settings) through a short interview, then create it with the engine and report how to launch it.
started_by: user
input: the work the profile is for
---

# Create profile

A profile says which modules load, in which order, and with which settings, and an agent is launched from it. Settle what the new profile is with the architect, then create it with the engine. Ask only for what the input and the session leave open, one question at a time.

## 1. The work

Ask what work the profile is for, unless the input says it. The answer decides the modules and the settings below.

## 2. The profile's form

Settle each of these:

- **The name:** lowercase letters and digits joined by single hyphens. It names the launchers, one per brand, as `<brand>-<name>`, and no other known profile may have it.
- **The description:** one sentence on what the profile is for, from the work, shown where profiles are listed.
- **The folder:** a new or empty folder whose parent exists. The process folder for an architect's own profiles and modules has a `profiles/` folder with one folder per profile and a `modules/` folder with one folder per module, so suggest `profiles/<name>/` of the process folder when the architect has one, else a folder in the folder the session started in. Create nothing until the architect confirms the place or names another.
- **The brands:** the brands of agent that the profile gets a launcher for, at least one. The session's own brand is in `$ENGINE_BRAND`.
- **The profile it builds on:** none, or one other profile's folder. Every profile builds on the engine's own profile, which loads the engine's modules, so a profile states only what differs.

A project's own profile is a different case: it is the folder `.profile/` at the project's root, it is laid over whichever profile is launched in the project, and it needs no brand. For it, write `.profile/profile.json` with its `name` and `description`, add its `load-order.json` and `module-config.json` as step 4 says, and add it to the known profiles with `"$ENGINE_ROOT/baseline/scripts/run.sh" register <project folder>`. A module of the project's own is optional, and its recommended place is `.module/` at the project's root, introduced in `.profile/load-order.json` with the path `../.module`.

## 3. Create it

Run:

```
"$ENGINE_ROOT/baseline/scripts/run.sh" create-profile --folder <folder> --brand <brand> [<brand>...] [--name <name>] [--description <text>] [--extends <profile folder>]
```

It creates the profile from the engine's template: a `profile.json` with the name, the description, the brands, and the profile it extends, an empty `load-order.json`, and a `module-config.json` with empty `modules` and `envs`. The name is the folder's name unless `--name` gives one. Then it adds the profile to the known profiles, wires it for each brand, and writes its launchers. It prints each launcher's name and how to start it. When it refuses, it prints the problems and creates nothing: tell the architect why in one line, ask for the value to change, and run it again.

## 4. Modules and settings

From the work, propose what the profile adds to the engine's own load order and settings, and write what the architect accepts:

1. **The modules:** in `load-order.json`, each module the profile adds, by a name and a path relative to that file, such as `../../modules/<module>` for a module of the process folder. An entry with `"enabled": false` turns off a module that an earlier profile loads. A module at a place that differs per machine goes in `.local/load-order.json`, which is never shared. Each module's README says what it brings and which options it has.
2. **The settings:** in `module-config.json`, under `modules.<entry name>`, only the options that differ from a module's defaults, and under `envs` the variables of a session. A secret goes in `.local/module-config.json`, with its name in `secret_envs`.
3. Check the result with `"$ENGINE_ROOT/baseline/scripts/run.sh" load-order --profile <folder>`, which prints each entry with whether it loads and why, and each warning. Fix what it reports.
4. Wire again for each brand with `"$ENGINE_ROOT/baseline/scripts/run.sh" wire --profile <folder> --brand <brand>`, and fix each wiring issue it prints that the new files cause.

## 5. Examples

Write an example entry only when the architect asks for one, to show the form of a content-type. Mark each example so that it can be found again: `example: true` under `metadata` in the frontmatter of a markdown document, or under the entry's own `metadata` in a JSON document. List the examples with `{{SCRIPT:examples}} list`, and remove them with `{{SCRIPT:examples}} remove` when the architect asks. Both search the `content/` folder of each loaded module outside the engine's root, or of each folder given with `--module <folder>`.

## 6. Report

Report the profile's folder, its name, its description, its brands, the profile it builds on, the modules and settings it adds, and each launcher with how to start it: the architect types the launcher's name in the folder to work in. Name each problem that is left for the architect to settle.
