# Placeholders

The content step of the fill stage fills each placeholder of a text from the module that brings the text:

| Placeholder | What it becomes |
|---|---|
| `{{INCLUDE:<path>#<heading>}}` | The section under that heading of a document of the text's own module, up to the next heading of the same or a higher level. With no `#<heading>`, the whole document without its frontmatter. An included section holds no include |
| `{{ENV:<name>}}` | The value of that env of the profile. A secret env is never filled |
| `{{SCRIPT:<name>}}` | The line that starts that script of the text's own module through the engine's entry script, stating the wired folder that the text is written into. The script must be named in the module's `scripts` |
| `{{UTIL:<path>}}` | The absolute path of the file at `<path>` inside the `utils/` folder of the text's own module. The path stays inside `utils/` and names a file |

The includes are filled first, so that an included section has its envs, scripts, and utils filled too. Then come the envs, the scripts, and the utils, in that order.

A placeholder inside a code fence is literal text. A placeholder that cannot be filled stays as written, with a wiring issue that names the text: an include, a script, or a util of a module that is not loaded, an include or a util whose path leaves its folder or names no file, an include whose heading is missing, a secret env or one that is not set, and a script that the module does not name in its `scripts`.
