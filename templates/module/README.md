# Module name

Write one or two sentences: what this module is and what it brings to a session.

- `module.json` declares the module.

Write one line for each other file or folder directly beneath the module's folder, in the form of the line above: what it holds, never the files inside it. Keep the lines of the folders the module has and remove the others. These are the candidates: `content/`, `procedures/`, `utils/`, `wiring/shared/`, `wiring/<brand>/`, `docs/`, `audit/`, `MAINTENANCE.md`, `__tests__/`, and `__fixtures__/`. Keep these two lines as they are for the folders the module has:

- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

When the module has a `docs/` folder, its line reads "`docs/` explains <the topics in a few words>, one document per topic." A topic on how a part works or how an architect uses it goes to a document of `docs/`, named for the topic in lowercase with hyphens.

Keep each section below only when the module has such a thing, and remove the others, except `## Options`, which stays in every module.

## Options

Write one line for each option of `module.json`: what it changes, and how a profile sets it under `modules.<entry name>` of its `module-config.json`. Never type a default: write "The defaults are in `module.json`." Write "This module has no options." when it has none.

## Scripts

Write one row for each script of `module.json` in a table of the columns *Script* and *What it does*, the script's arguments in its first column, then the line "It starts through the engine's entry script, as `run.sh run <entry name> <script>`."

## Procedures

Write one line for each document of `procedures/`: its name, who starts it, and what it settles or does.

## Forms handed and read

Write each form that the module hands to others or reads from others, with its shape. Write the form of the content the module handles too (for a content-type module: what an entry is, its files and its fields), and each amendment the module brings. Use a `###` sub-section for each form when there are several. A form is anything that another module or an architect's content must match.
