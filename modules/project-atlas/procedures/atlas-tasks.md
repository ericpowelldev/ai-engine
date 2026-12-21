---
name: atlas-tasks
description: Add, move, and change the status of the tasks of an atlas. Use when work in an atlas starts, stops, or is planned as tasks.
---

# Atlas tasks

## The atlas

{{INCLUDE:docs/working-in-an-atlas.md#The atlas}}

## Tasks and epics

A task is a folder `<n> <name>` with a card, its `README.md`. An epic is a folder `<n> <name>` with no card, which holds tasks. The name is in lowercase kebab case: lowercase letters and digits joined by single hyphens, such as `1 prepare-the-swap-day`, and the script refuses any other. A task or an epic is named by its numbers from the top, such as `2/1`.

## Actions

Each is run as `{{SCRIPT:atlas}} <action>`:

- `task add <name>`: with the name in lowercase kebab case, a new task with a card whose status is the first of the option `statuses`. Add `--goal <text>` and `--scope <text>` to fill the card, `--in <epic>` to add it to an epic, and `--epic` to make an epic instead.
- `task move <task>`: moves a task or an epic into the epic named by `--to`, or to the top when `--to` is left out. The number changes to the next one of the new parent, so say the new numbers back to the architect.
- `status <task> <status>`: changes the status on the card. Only a status of the option `statuses` is accepted.

## The card

The card holds a status, a goal, a scope, and where the task stands. The script writes the status. Edit the other lines of the card directly, and keep "where it stands" current: it is what the next session reads first.

## The generated file

The tasks folder holds a generated `README.md` that lists the tasks and what is next. The script writes it after every task action. Never edit it, and never add or rename a task folder by hand, since that leaves it out of date. `verify` reports it when it is.
