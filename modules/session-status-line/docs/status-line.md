# How the status line is drawn

The status line is drawn in two moments. At each wiring, the shared wiring settles the groups and writes them to the parts file. Each time the agent draws its status line, the brand's script reads the agent's input and the parts file and prints the groups. The README of this module gives the groups and the option, and the document `groups.md` gives how they are laid out and run; this document gives the detail of each moment.

## The parts file

The last connector of `wiring/shared/status_parts.py` writes the parts file, `<entry name>/status-line.json` in the wired folder, where `<entry name>` is the module's entry name in the load order. Its form belongs to `utils/status/status_parts_file.py`:

```json
{
  "brand": "<brand>",
  "groups": [
    { "name": "<built-in group>" },
    { "name": "<handed group>", "command": "<shell command>" }
  ],
  "wired_folder": "<the wired folder's absolute path>"
}
```

- `groups` holds the groups that show, in the order they show: the built-in groups of `BUILTIN_GROUPS` of `utils/status/status_line.py`, then each part handed in the form `status_line_part` of the engine's library, in the order handed. `lib/forms/forms.md` gives the form of a part.
- The option `groups` keeps the groups it names, in the order of the groups, not of the option. An option that is no list of texts is a wiring issue, and every group shows.
- `wired_folder` and `brand` are those of the wiring, which a group's command receives in its environment.

When the file is read, a group without a text name, or with a command that is no text, is left out, and a file that is missing or cannot be read gives no group, so the status line never shows an error.

## Drawing the groups

The brand's script turns the agent's input into the facts of the session, `StatusFacts` of `utils/status/status_line.py` (the folder the session works in, the model's name, its effort level, and the session's identifier), and gives the terminal's width when the agent tells it. Then, for each group of the parts file:

- **A built-in group** is drawn from the facts, and is empty when the agent tells nothing of it.
- **A handed group** is the output of its command, run through the shell with the agent's input as it is on standard input. Its environment is the script's own, with the session's wired folder and brand set from the parts file and the session's identifier set when it is valid. A command that exits with a code other than zero, or runs over `COMMAND_TIMEOUT_SECONDS` of `utils/status/status_line.py`, gives an empty group. Its output is trimmed, and may hold color codes.

An empty group is left out. Every space inside a group becomes a non-breaking space and each group ends with a color reset, so that a terminal that wraps a line wraps it only between two groups and a group's color never leaks into the next.

## Fitting the groups

The groups are put on lines, each joined to the one before by the separator `GROUP_SEPARATOR` of `status_line.py`. A group joins the current line when the line's visible width, color codes not counted, stays within the terminal's width with it; otherwise it starts the next line, whole. When the width is unknown, every group shares one line. Nothing is printed when no group has a text.
