---
name: create-profile
description: Settle what a new profile is (its work, its name, its description, its folder, its brands, the profile it builds on, its modules, and its settings) through a short interview, confirm it with the architect, then create it with the engine and report how to launch it.
started_by: architect
input: the work the profile is for
---

# Create profile

A profile says which modules load, in which order, and with which settings, and an agent is launched from it. Settle what the new profile is with the architect, then create it with the engine. Ask only for what the input and the session leave open, one question at a time. The architect gives the name and the folder of everything this procedure creates: a suggestion is only a suggestion, and nothing is created until the architect confirms it.

## 1. The work

Ask what work the profile is for, unless the input says it. The answer decides the modules and the settings below.

## 2. The profile's form

Settle each of these, in this order:

- **The name:** lowercase letters and digits joined by single hyphens. It names the launchers, one per brand, as `<brand>-<name>`. Ask the architect for it, unless the input gives it. When the work suggests a fitting name, offer it in the question, and use it only once the architect accepts it. Another known profile may have the same name: the profile known first keeps each launcher name that the two share, and the engine prints a line that names both folders.
- **The description:** one sentence on what the profile is for, from the work, shown where profiles are listed.
- **The folder:** a new or empty folder whose parent exists. Ask the architect where it goes, unless the input gives it. Suggest the folder `<name>/` inside the folder the session started in. When the session shows a folder that already holds other profiles of the architect, also suggest `<name>/` inside that folder, as a second choice. The architect picks one of them or names another folder.
- **The brands:** the brands of agent that the profile gets a launcher for, at least one. The session's own brand is in `$ENGINE_BRAND`.
- **The profile it builds on:** none, or one other profile's folder. Every profile builds on the engine's own profile, which loads the engine's modules, so a profile states only what differs.

A project's own profile is a different case: it is the folder `.profile/` at the project's root, it is laid over whichever profile is launched in the project, and it needs no brand. Ask the architect which project folder it is for, suggesting the folder the session started in, and settle its name and its description as above. Once the architect confirms the project folder, the name, and the description, write `.profile/profile.json` with its `name` and `description`, add its `load-order.json` and `envs.json` as step 5 says, and add it to the known profiles with `{{SCRIPT:engine-word}} register <project folder>`. A module of the project's own is optional, and its recommended place is `.module/` at the project's root, introduced in `.profile/load-order.json` with the path `../.module`.

## 3. Confirm

Before the call, say in one message the folder, the name, the description, the brands, and the profile it builds on, and ask the architect to confirm them. Run step 4 only on the architect's yes. When the architect changes a value, settle it as step 2 says and confirm again.

## 4. Create it

Run `{{SCRIPT:engine-word}} create-profile --folder <folder> --brand <brand> [<brand>...] --name <name> [--description <text>] [--extends <profile folder>]`.

It creates the profile from the engine's template: a `profile.json` with the name, the description, the brands, and the profile it extends, an empty `load-order.json`, and an `envs.json` with empty `envs`. Then it adds the profile to the known profiles, wires it for each brand, and writes its launchers. It prints each launcher's name and how to start it, and a line for each launcher name that a profile known before it keeps. When it refuses, it prints the problems and creates nothing: tell the architect why in one line, ask for the value to change, confirm it as step 3 says, and run it again.

## 5. Modules and settings

From the work, propose what the profile adds to the engine's own load order and settings, and write what the architect accepts:

1. **The modules:** in `load-order.json`, one entry per module the profile adds, as `{"path": "<path>"}`: a path relative to that file for a module outside the engine, or `engine:modules/<module>` for a module of the engine. An entry whose path reaches a module that an earlier profile loads, with `"enabled": false`, turns that module off. A module at a place that differs per machine goes in `.local/load-order.json`, which is never shared. Each module's README says what it brings and which options it has.
2. **The settings:** under `options` of the module's entry, only the options that differ from the module's defaults. A setting that is secret or that differs per machine goes under `options` of the module's entry in `.local/load-order.json`. Under `envs` of `envs.json` go the variables of a session. A secret variable goes in `.local/envs.json`, with its name in `secret_envs`.
3. Check the result with `{{SCRIPT:engine-word}} load-order --profile <folder>`, which prints each entry with whether it loads and why, and each warning. Fix what it reports.
4. Wire again for each brand with `{{SCRIPT:engine-word}} wire --profile <folder> --brand <brand>`, and fix each wiring issue it prints that the new files cause.

## 6. Examples

Write an example entry only when the architect asks for one, to show the form of a content-type. Mark each example so that it can be found again: `example: true` under `metadata` in the frontmatter of a markdown document, or under the entry's own `metadata` in a JSON document. List the examples with `{{SCRIPT:examples}} list`, and remove them with `{{SCRIPT:examples}} remove` when the architect asks. Both search the `content/` folder of each loaded module outside the engine's root, or of each folder given with `--module <folder>`.

## 7. Report

Report the profile's folder, its name, its description, its brands, the profile it builds on, the modules and settings it adds, and each launcher with how to start it: the architect types the launcher's name in the folder to work in. Name each launcher name that a profile known before it keeps, and each problem that is left for the architect to settle.
