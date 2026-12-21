# session-status-line

The status line of a session: a row of groups. The built-in groups show first, in this order: `folder`, the last name of the folder the session works in (the home mark for the home folder), and `model`, the model's name with its effort level in parentheses. Each group that a loaded module hands as a part for the status line shows after them, in the order handed, from the output of its command.

- `module.json` declares the module, its option, and its script.
- `utils/` holds the neutral code of the status line.
- `wiring/shared/` writes the parts file of the wired folder from the built-in groups, the handed parts, and the option.
- `wiring/<brand>/`, one folder per supported brand, hands the status line setting in that agent's form to that brand's settings file, and holds the script that reads that agent's input and prints the status line. Its `README.md` documents that brand's wiring.
- `docs/` explains how the groups are laid out and run, and how the status line is drawn, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

| Option | What it sets |
|---|---|
| `groups` | The names of the groups that show, in the order of the groups. An empty list shows every group. A name that is no group is a wiring issue |

## Scripts

| Script | What it does |
|---|---|
| `status-line <parts file>` | Prints the status line for the agent's input on standard input, in the agent's own form |

## Forms handed and read

### The parts it reads

Every part handed in the form `status_line_part` of the engine's library. A value that is not in the form, and a part whose name is a built-in group's or an earlier part's, is a wiring issue and is left out.
