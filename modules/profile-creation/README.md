# profile-creation

The questions that settle what a new profile is, before the engine creates it, with the script that finds the example entries written to show a form.

- `module.json` declares the module and its script.
- `procedures/` holds the module's procedures.
- `utils/` holds the code of the module's script.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

This module has no options.

## Scripts

| Script | What it does |
|---|---|
| `examples list\|remove [--module <folder>...] [--wired <folder>]` | Lists or removes the example entries in the `content/` folders of modules. The modules are the folders given with `--module`, else the loaded modules that the places file of the wired folder names (the one given with `--wired`, else the session's), leaving out each module inside the engine's root |

`list` prints `Example: <module>: <file>` for a markdown example, and `Example: <module>: <file>: <entry>` for a JSON one, where the entry is its `name`, else its `term`, else its position in its list. `remove` deletes each markdown example, and writes each JSON document whole again without its examples, keeping every other entry. It prints `Removed:` with the same labels, and a second `remove` changes nothing. With no example, both print `No examples.` A JSON document that does not parse is left alone. The script exits 0, and with `USAGE_EXIT_CODE` of `baseline/scripts/script_output.py` for a command line it cannot read or when no module is known.

It starts through the engine's entry script, as `run.sh run <entry name> examples`.

## Procedures

- `create-profile`, which only the architect starts, with the work the profile is for as its input. It settles the profile's name, description, folder, brands, the profile it builds on, its modules, and its settings, and creates it with `run.sh create-profile --folder <folder> --brand <brand> [<brand>...] [--name <name>] [--description <text>] [--extends <profile folder>]`.

## Forms handed and read

### An example entry

An example is a markdown document whose frontmatter group `metadata` has `example: true`, or an object in a list directly in the object of a JSON document, whose `metadata.example` is true:

```
---
name: spring-swap
metadata:
  example: true
---
```
