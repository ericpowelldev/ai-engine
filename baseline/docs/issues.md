# Wiring issues

A wiring issue is one thing that a run found wrong or worth a warning: a file of the wrong form, a module that cannot load, a connector that raised. What nothing reads is no issue. The baseline gives warnings in place of rules: an issue names the problem, the one part that is wrong is left out, and the run goes on. A run stops only when it has no wired folder to write: for a brand that cannot name one, or an unusable version file of the engine.

## The list

`Issues` of `baseline/issues/issues.py` is an ordered list of `Issue`, each with a `source` and a `message`, both texts:

| Member | What it does |
|---|---|
| `add(source, message)` | Records an issue. Any value is taken and shown as text, so adding never raises |
| `extend(other)` | Records every issue of another list, in its order |
| `as_dicts()` | Gives the issues as objects with `source` and `message`, the form of the wiring's log |

One list goes through a whole run: reading the profile, gathering, the phases, the content steps, and the writer. A connector adds to it with `context.issues.add`, and a content step with the `issues` it receives.

## Sources

The source says where an issue comes from, so a reader finds the file or the code. A source or a message shows a module as its folder with its label, `<folder> (<label>)`, or the folder alone when its `module.json` has no `name`, never as a bare name. `module_text` of `baseline/issues/issues.py` gives that text, and `module_texts` gives it for a list of modules. The baseline's own sources follow these forms, and a module's code names its sources the same way:

| Source | Where the issue is |
|---|---|
| A file's path | A file of a profile, such as its load order or its settings |
| `module <folder> (<label>)` | A module, or its `module.json` |
| `module <folder> (<label>), connector <connector>` | One connector |
| `module <folder> (<label>) <content-type>/<entry>` | One entry, or one item of content |
| `module <folder> (<label>) procedures/<name>` | One procedure |
| `handoff <name>` | A handed form |
| `writer` | The writer of the wired folder |
| `baseline` | The run itself |

## Where issues are shown

- `engine.py wire` prints each issue as `issue: <source>: <message>`.
- `engine.py launch` prints the first issues, up to `SHOWN_ISSUES` of `baseline/scripts/launch.py`, then the count of the rest and the log they are in.
- `register` and `create-profile` print one line per wired brand that has issues, with their count and the log they are in.
- The wiring's log of each wired folder lists every issue of its last run (`wired-folder.md`).

Issues never change the exit code of `wire` or `launch`. `unwire` exits with `FAILURE_EXIT_CODE` when an issue is left (`scripts.md`).
