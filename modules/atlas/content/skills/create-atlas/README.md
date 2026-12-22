---
description: Create an atlas for a project, with its own profile, and a module of its own when one is wanted.
triggered_by: architect
input: the atlas's folder, its name, and the project it tracks
feature: atlas
---

# Create atlas

Create one atlas in a folder that the architect confirms: its profile, a README, an entry document, a log, and the places of its local records, and a module of its own only when the architect wants one.

## 1. Gather

Take the values from the input, and ask only for what is missing. Create nothing until the architect has confirmed the folder, the name, and the project.

- **The folder:** the atlas's own folder. It is new, or an existing empty folder, and its parent exists. Suggest the folder the session started in, or another place the work points to, and create nothing until the architect confirms it or names another.
- **The name:** the atlas's name, a label that its profile shows. Any text is a name, and another atlas or profile may have the same one. Suggest the folder's final name, and create nothing until the architect confirms it or gives another.
- **The project:** the project that the atlas tracks. Suggest the project that the work points to, and create nothing until the architect confirms it or names another.
- **A module of its own:** only when the architect wants the atlas to bring content of its own, such as rules or skills for this project. An atlas works without one.

## 2. Create

Run `{{SCRIPT:atlas}} create --folder <folder> --name <name> --project <project>`, with `--module` when the architect wants a module of its own. When the script refuses, tell the architect why in one line, ask for the value to change, and run it again.

The script writes the atlas's profile in `.profile/`: its `profile.json` with the name, the atlas module under `modules`, and a `configuration` of that module whose options name the project. With `--module`, it creates the module in `.module/` from the engine's template and adds it to the same file, under `modules` and in a `load_order` of the inherited modules and this one. Then it adds the profile to the engine's known profiles, so that a launcher started in the atlas lays the atlas's profile over the profile it launches.

## 3. Report

Report what was created: the atlas's folder, its profile, and its module when it has one. Say these things:

- A session started by a launcher in the atlas's folder works with the atlas's profile, and its orientation shows the atlas's status.
- Where the project keeps records outside the atlas, the map in `.profile/profile.json` says so. The skill {{SKILL:atlas-map}} explains the map.
- The overview in the atlas's `README.md` is for the architect to write.
