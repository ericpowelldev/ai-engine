# The neutral forms

A neutral form is the shape of a value that one module hands and another reads, so that neither names the other. A module hands a value under the form's name, and a module that reads the form takes every value handed under that name. Each form has a file in this folder with its name, a function that builds a value, and a function that gives what is wrong with a value, or nothing. `handed_forms` of `handed.py` gives the values handed under a name that are in the form, and one problem for each value that is not.

A form that no loaded module reads is a wiring issue, unless every value handed under its name is an offer: a value for a reader that may be absent, handed with `context.handoffs.hand(<name>, <value>, offer=True)`. An offer that no module reads is ignored silently. The metadata of an entry and the place of a transcript reader are handed as offers, and every other form here is not.

## A procedure

Name: `procedure`. A procedure that a module's connector hands in the hand phase. The baseline collects it with the documents of every `procedures/` folder, a later module winning by name, and runs the content steps on its description and body.

```json
{"name": "close-till", "description": "Close the till and report the difference.", "started_by": "both", "body": "Count the till.", "input": "the day to close", "brand_keys": {"brandx": {"model": "small"}}}
```

- `name` is a text with no space, brace, or slash, that does not start with a dot.
- `description` is a text with something in it, and `body` is a text.
- `started_by` is `agent`, `user`, or `both`.
- `input` is optional: a text with something in it that says what the procedure is started with.
- `brand_keys` is optional: an object whose keys are brands, each holding an object of keys that only that brand's wiring reads.
- `brought_by` is optional: the entry name of the loaded module that brought the procedure, when another module hands it. The procedure is that module's for the order of a later module winning and for its measured loads. Without it, the procedure is the handing module's. A name that is no loaded module is a wiring issue, and the procedure is left out.

A document of `procedures/` may state `input` and `brand_keys` in its frontmatter too, as a group nested under `brand_keys`.

## A piece loaded on demand

Name: `on_demand_piece`. A piece of content that the agent loads when the work reaches it, handed in the hand phase. The baseline collects it with the pieces of every content-type declared `on_demand`, a later module winning by content-type and name, and runs the content steps on its description and body.

```json
{"name": "proofing", "content_type": "notes", "description": "How dough is proofed.", "body": "Proof the dough twice.", "filetypes": ["*.dough"]}
```

- `name` is a name as a procedure's is, and `content_type` is lowercase letters and digits joined by single hyphens.
- `body` is a text with something in it.
- `description` is optional, a text that may be empty.
- `filetypes` is optional, a list of file patterns that the piece's work is recognized by.
- `input`, `brand_keys`, and `brought_by` are optional, each as a procedure's.

## A piece of the always-on text

Name: `always_on_text`. A piece of the text that a session always has, handed in the hand phase. The baseline joins the pieces by place, a lower place first and pieces of one place in load order, and runs the content steps on each piece.

```json
{"text": "Greet each guest.", "place": 10, "content_type": "notes"}
```

`text` is a text, `place` a whole number, and `content_type` is optional, lowercase letters and digits joined by single hyphens. `brought_by` is optional, as a procedure's. The write phase receives the joined text and each piece with its module and its content-type, so that each piece can be measured.

## A part for a worker

Name: `worker_part`. A text that a worker carries, and the content-type it comes from, so that a worker can be given the parts of some content-types only.

```json
{"content_type": "glossary", "text": "The terms, one line each."}
```

Both fields are texts with something in them.

## A part for the status line

Name: `status_line_part`. A group of the status line, shown from the output of a shell command.

```json
{"name": "usage", "command": "<a shell line>"}
```

Both fields are texts with something in them. The command is a whole shell line, such as the line that `run_line` of `lib/runs/runs.py` builds to start a module's script through the engine's entry script: `run.sh run --wired <wired folder> <entry name> <script> [arguments]`. Every command written into a wired folder states that wired folder, which sets the script's session (its module, profile, and brand) whatever the session's variables say, so the command works in a session that no launcher started.

## A part for the orientation report

Name: `orientation_report_part`. A part of the report printed at the start of a session, in one of two shapes:

```json
{"name": "state", "text": "The text of the part."}
```

```json
{"name": "predicted", "module": "<the module's entry name>", "script": "predict", "arguments": ["--limit", "20"]}
```

- A text part has a `name` and a `text`. The text may be empty, and then the part has nothing to show.
- A script part names a script of a module by the module's entry name, with an optional list of text `arguments`. At the start of a session, the script is run through the engine's entry script with the wired folder, the arguments, then the folder the session started in as its last argument, and its output is the part. `script_part_line` builds that shell line.
- A part has a text or a script, never both.

## The metadata of an entry

Name: `entry_metadata`, handed as an offer. The `metadata` of one entry of a content-type, for a module that judges entries by it.

```json
{"content_type": "activities", "name": "keep-it-short", "kind": "rule", "metadata": {"impact": 7, "date": "2026-01-31"}}
```

`content_type`, `name`, and `kind` are texts with something in them, and `metadata` is an object. The kind tells apart the entries of a content-type that has several kinds, and is the content-type's word for its entries when it has one.

## The items of an audit

Not handed: the file `audit/items.json` of any module, a list of items.

```json
[{"name": "terms-stand-alone", "question": "Does each meaning stand alone?", "evidence": "The term and its meaning, quoted"}]
```

Each item has a `name`, a `question`, and the `evidence` that answers it, each a text with something in it. `read_audit_items` reads a module's file: a module with no file has no items, and an item that is not in the form is a problem and is left out.

## The place of a transcript reader

Name: `transcript_reader`, handed as an offer. The Python file that reads one brand's transcripts into the neutral model of a session's transcript.

```json
{"brand": "<the brand>", "path": "<the absolute path of the reader's file>"}
```

Both fields are texts with something in them, and the path is absolute. `transcript_reader_for` gives the place handed for a brand, the last one handed winning. What the reader's file holds, its functions and the weights of its brand's tokens that it may state, is in the docstring of `lib/transcripts/readers.py`.

## The pointers of content on demand

Name: `on_demand_pointers`. Whether the files that point to content on demand are written, and the line each one holds.

```json
{"enabled": true, "line": "Load this when the work reaches it."}
```

`enabled` is true or false, and `line` is a text, which may be empty only when `enabled` is false.

## A claim against outside changes

Name: `outside_changes_claim`. A place of the wired folder whose changes made from outside are left to the module that claims it, in one of two shapes:

```json
{"path": "values/state.json"}
```

```json
{"pattern": "logs/*.json"}
```

A claim has a `path` or a `pattern`, never both, written relative to the wired folder, never absolute and never leading up through `..`. A pattern matches as a shell pattern, where `*` also matches across folders. `claim_covers` tells whether a claim covers a file.

## The names of the worker tiers

Not handed: the names of the tiers of workers, from the smallest to the largest, in `WORKER_TIERS` of `worker_tiers.py`. A module that sets something per tier names the tiers by these names.

## A watcher

Not handed: a Python file with `watch(event, wired_folder, entry_name, clock)`, which gives a message or nothing. `run_watcher` of `lib/sessions/watchers.py` loads the file and calls it. An agent's wake adapter starts a watcher from a line of three words after the adapter's own command, each quoted for a shell: the watcher file's absolute path, the wired folder's absolute path, and the entry name of the module that wires the watcher. The watcher finds its module's files in the wired folder by that entry name.
