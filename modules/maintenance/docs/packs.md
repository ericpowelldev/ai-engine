# Packs of evidence

A judged item is answered from a pack: pieces that a script gathers from the target, such as a function or a section of a document, which one reader reads in full. A piece shows the lines that its questions are about, with what surrounds them as far as it bears on them, and names each place with its path and lines, so that a reader can open it. Each pack has one collector (`features/audits/collectors.py`). The pieces of a pack are split into packs of about `audits.pack_chars` characters. A piece is never split, so a larger one makes a larger pack.

A function counts as changed when it differs from the state that the last run of every pack that passed recorded (`gate.md`). Before there is such a run, `changed_code` gathers each function.

| Pack | What it gathers |
|---|---|
| `aliases` | Each second name of a thing, each function that only passes a call on, and each comment that speaks of a name or a shape that is kept for a setup |
| `brand_shapes` | Each handed form of the library, and each neutral function that hands a value, reads a handed one, loads the code of a brand, or reads a field of an agent's event or file by a key that it types |
| `changed_code` | Each changed function |
| `claims` | Each section of a document that names a part of the code, with that part |
| `content` | What the items of a module judge in a target: its content of the content-types that the module handles, and an agent module's settings document for its brand. For a module with neither that is judged itself, its own content and settings. An item with no `pack` is answered from this one |
| `documents` | Every document of the target: one piece, or two when they are over the pack's size, those at the top and in `docs/`, and the others with a digest of the first |
| `everything` | Every line of the target's documents, code, and JSON files, tests included and fixtures left out |
| `failures` | Each function that catches or raises an error, or that limits a number of things |
| `issues` | Each function that adds a wiring issue, states the text of a problem, holds a text or a list to a size, or sets or reads which modules, features, and options are on |
| `options` | Each option and feature with its default, the lines of its module's `README.md` and `docs/` that name it as a key, the code that reads it, and the tests that name it |
| `placement` | The outline of each file of code and of each document, with what uses it |
| `project_reads` | Each function that builds a path from a project's folder |
| `tests` | Each test that only makes a weak assertion, and each changed test |
| `texts` | Each text of a `content/` folder, and each function and constant whose text is handed to an agent: through the builder of a handed form, as the message of a watcher, or by what the wiring of a brand writes into the wired folder or prints. The code of every known module is searched for them, so a text of the baseline that an agent module writes is found too |
| `writes` | Each function that writes, moves, or removes a file, or says where one that does writes, each that answers one of these whether a place may be written or removed or whose it is, and each that builds a path of the wiring or of a module's state from a name |

`changed_code` and `tests` also gather each piece that already has a verdict. The report names each item that no piece was found for. Which packs a run hands out, and which pieces of them, is in `scripts.md`.
