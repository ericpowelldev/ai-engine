---
description: Settle what a new profile is (its work, its name, its description, its folder, the profile it builds on, its modules, and its settings) through a short interview, confirm it with the architect, then create it with the engine and report how to launch it.
triggered_by: architect
input: the work the profile is for
feature: creation
---

# Create profile

A profile says which modules load, in which order, and with which settings, and an agent is launched from it. Settle what the new profile is with the architect, then create it with the engine. Ask only for what the input and the session leave open, one question at a time. The architect gives the name and the folder of everything this skill creates: a suggestion is only a suggestion, and nothing is created until the architect confirms it.

This skill creates a further profile. To set up a process folder on a machine, or to make its first profile, run `{{SCRIPT:engine-word}} setup <process folder>` instead.

## 1. The work

Ask what work the profile is for, unless the input says it. The answer decides the modules and the settings below.

## 2. The profile's form

Settle each of these, in this order:

- **The name:** lowercase letters and digits joined by single hyphens. It names the launchers, one per brand, as `<brand>-<name>`. Ask the architect for it, unless the input gives it. When the work suggests a fitting name, offer it in the question, and use it only once the architect accepts it. Another known profile may have the same name: the profile known first keeps each launcher name that the two share, and the engine prints a line that names both folders.
- **The description:** one sentence on what the profile is for, from the work, shown where profiles are listed.
- **The folder:** a new or empty folder whose parent exists. Ask the architect where it goes, unless the input gives it. Suggest the folder `<name>/` inside the folder the session started in. When the session shows a folder that already holds other profiles of the architect, also suggest `<name>/` inside that folder, as a second choice. The architect picks one of them or names another folder.
- **The profile it builds on:** none, or one other profile's folder. Every profile builds on the engine's own profile, which loads the engine's modules, so a profile states only what differs.

A project's own profile is a different case: it is the folder `.profile/` at the project's root, it is laid over whichever profile is launched in the project and gets no launcher of its own. Ask the architect which project folder it is for, suggesting the folder the session started in, and settle its name and its description as above. Once the architect confirms the project folder, the name, and the description, write `.profile/profile.json` with its `name` and `description`, add its modules and configuration as step 5 says, and add it to the known profiles with `{{SCRIPT:engine-word}} register <project folder>`. A module of the project's own is optional, and its recommended place is `.module/` at the project's root, named under `modules` in `.profile/profile.json` with the path `../.module` and listed in a `load_order` of `["...", "<name>"]`.

## 3. Confirm

Before the call, say in one message the folder, the name, the description, and the profile it builds on, and ask the architect to confirm them. Run step 4 only on the architect's yes. When the architect changes a value, settle it as step 2 says and confirm again.

## 4. Create it

Run `{{SCRIPT:engine-word}} create-profile --folder <folder> --name <name> [--description <text>] [--extends <profile folder>]`.

It creates the profile from the engine's template: a `profile.json` with the name, the description, and the profile it extends. Then it adds the profile to the known profiles, adds to its `.local/env.json` each env that it names and no file states, wires it for the brand of each agent module it loads, and writes its launchers. It prints each launcher's name and how to start it, and a line for each launcher name that a profile known before it keeps. When it refuses, it prints the problems and creates nothing: tell the architect why in one line, ask for the value to change, confirm it as step 3 says, and run it again.

A machine file, `machines/<machine name>.json` in the process folder, can name the profiles that its machine uses, in `profiles_used`, and `setup` skips any other. When the machine files have that list, ask the architect which machines use the new profile, and add its name to the list in the file of each.

## 5. Modules and settings

From the work, propose what the profile adds to the engine's own load order and settings, and write in its `profile.json` what the architect accepts:

1. **The modules:** under `modules`, a short name for each module the profile adds, in lowercase letters and digits joined by single hyphens, with its path: relative to the profile's folder for a module outside the engine, or `engine:modules/<module>` for a module of the engine. In `load_order`, list the names, with `"..."` standing for the inherited modules: `["...", "<name>"]` adds one after them. An inherited module keeps its name, and `"enabled": false` under its name in `configuration` turns it off. A path that differs per machine is stated with `{{ENV:<name>}}`. Each module's README says what it brings and which features and options it has.
2. **The configuration:** under `configuration.<name>`, only what differs from the module's defaults: `options`, and `features` with `false` for each feature that the work does not need. A value that differs per machine is stated as `{{ENV:<name>}}`, and the value of each env goes in `.local/env.json`, under `envs`, or under `secrets` for a secret one. That file is never shared. A secret is never filled into `profile.json`.
3. Check the result with `{{SCRIPT:engine-word}} load-order --profile <folder>`, which prints the issues, then each module in load order with its features and its settings and the file that sets each, the entries that do not load, and the envs. Fix what it reports.
4. Wire again for each brand with `{{SCRIPT:engine-word}} wire --profile <folder> --brand <brand>`, and fix each wiring issue it prints that the new settings cause.

## 6. Examples

Write an example item only when the architect asks for one, to show the form of a content-type. Mark each example so that it can be found again: `example: true` in the frontmatter of its document or of its folder's `README.md`, or in its JSON object. List the examples with `{{SCRIPT:examples}} list`, and remove them with `{{SCRIPT:examples}} remove` when the architect asks. Both search the `content/` folder of each loaded module outside the engine's root, or of each folder given with `--module <folder>`.

## 7. Report

Report the profile's folder, its name, its description, the profile it builds on, the modules and settings it adds, and each launcher with how to start it: the architect types the launcher's name in the folder to work in. Name each machine whose file you added the profile to. Name each launcher name that a profile known before it keeps, and each problem that is left for the architect to settle.
