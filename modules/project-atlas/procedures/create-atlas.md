---
name: create-atlas
description: Create an atlas for a project, with its own profile, and a module of its own when one is wanted.
started_by: user
input: the atlas's name and the project it tracks
---

# Create atlas

Create one atlas: a new folder with its profile, a README, an entry document, a log, and the places of its local records, and with a module of its own only when the architect wants one.

## 1. Gather

Take the values from the input, and ask only for what is missing.

- **The name:** lowercase letters and digits joined by single hyphens. It is the atlas's folder name and the name of its profile, so no other known profile may have it.
- **The project:** the name of the project that the atlas tracks. When the architect has not said, ask what the project is, and create nothing until it is answered.
- **The folder:** where to create the atlas. When the architect names none, suggest the folder the session started in, and create nothing until the architect confirms it or names another.
- **A module of its own:** only when the architect wants the atlas to bring content of its own, such as rules or procedures for this project. An atlas works without one.

## 2. Create

Run `{{SCRIPT:atlas}} create <name> --folder <folder>`, with `--project <text>` and `--module` as needed. When the script refuses, tell the architect why in one line, ask for the value to change, and run it again.

The script writes the atlas's profile in `.profile/`: its `profile.json`, and its `module-config.json`, which names the atlas's project in the settings of the atlas module. With `--module`, it creates the module in `.module/` from the engine's template and introduces it in `.profile/load-order.json`. Then it adds the profile to the engine's known profiles, so that a launcher started in the atlas lays the atlas's profile over the profile it launches.

## 3. Report

Report what was created: the atlas's folder, its profile, and its module when it has one. Say these things:

- A session started by a launcher in the atlas's folder works with the atlas's profile, and its orientation shows the atlas's status.
- Where the project keeps records outside the atlas, the map in `.profile/module-config.json` says so. The procedure {{PROCEDURE:atlas-map}} explains the map.
- The overview in the atlas's `README.md` is for the architect to write.
