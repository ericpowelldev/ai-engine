# content-placeholders

Placeholders and markers in the texts that modules bring: procedures, the always-on text, content loaded on demand, and the content of every content-type. It runs as two content steps of every wiring, for every brand, on each text once.

- `module.json` declares the module.
- `wiring/shared/` holds the two content steps.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

This module has no options.

## Forms handed and read

### The fill stage

Each placeholder is filled from the module that brings the text:

| Placeholder | What it becomes |
|---|---|
| `{{INCLUDE:<path>#<heading>}}` | The section under that heading of a document of the text's own module, up to the next heading of the same or a higher level. With no `#<heading>`, the whole document without its frontmatter. An included section holds no include |
| `{{ENV:<name>}}` | The value of that env of the profile. A secret env is never filled |
| `{{SCRIPT:<name>}}` | The line that starts that script of the text's own module through the engine's entry script, stating the wired folder that the text is written into. The script must be named in the module's `scripts` |

Includes are filled first, so that an included section has its envs and scripts filled too.

### The stage that removes markers

- A `when` stretch, from `<!-- when: <option>=<value> -->` to `<!-- /when -->`, is kept when that option of the text's own module, as the profile's settings resolve it over the module's defaults, has that value, and dropped with its markers otherwise. An option given as anything but a text is compared in its JSON form. The text's own module is the module that brought the text (for a handed piece, the module named by its `brought_by`, else the module that handed it), so a condition never reads the options of another module.
- An `amendable` part, from `<!-- amendable: <name> -->` to `<!-- /amendable -->`, loses its markers and keeps its text. Amendments change these parts in the stage before.

A `when` stretch may hold an `amendable` part, and no other marker sits inside another.

### What is never filled

A placeholder or a marker inside a code fence is literal text. A placeholder that cannot be filled, and a text whose markers are broken, stay as written, each with a wiring issue that names the text.
