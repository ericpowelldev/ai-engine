# The handed forms

A handed form is the shape of a value that one module hands and another reads, so that neither names the other. A module hands a value under the form's name, and a module that reads the form takes every value handed under that name. Each form has a file in this folder with its name, a function that builds a value, and a function that gives what is wrong with a value, or nothing. `handed_forms` of `handed.py` gives the values handed under a name that are in the form, and one problem for each value that is not.

A value handed under a form's name that no loaded module reads is passed over silently.

## A skill

Name: `skill`. A text that an agent loads by its name, handed in the hand phase. The baseline collects it, one skill per name, and runs the content steps on its description and body.

```json
{"name": "close-till", "description": "Close the till and report the difference.", "body": "Count the till.", "triggered_by": "any", "input": "the day to close", "brand_keys": {"brandx": {"model": "small"}}}
```

- `name` is a text of letters, digits, hyphens, and underscores, which every file system takes as a folder or a file name.
- `description` is a text with something in it, and `body` is a text.
- `triggered_by` is optional, one of `TRIGGERED_BY_VALUES` of `skill.py`: `any`, which a missing value means; `agent`, the agent alone; `architect`, the architect alone; `skills`, only another skill that opens it.
- `content_type` is optional, lowercase letters and digits joined by single hyphens. Without it, it is `DEFAULT_CONTENT_TYPE` of `skill.py`.
- `input` is optional: a text with something in it that says what the skill is started with.
- `filetypes` is optional, a list of file patterns that the skill's work is recognized by.
- `brand_keys` is optional: an object whose keys are brands, each holding an object of keys that only that brand's wiring reads.
- `text_name` is optional: a text with something in it, the name that the content steps know the skill's description and body by. Without it, they know them by the skill's name.
- `module_folder` is optional: the absolute folder of the loaded module that brought the skill, when another module hands it. The skill is that module's for the order of a later module winning and for its measured loads. Without it, the skill is the handing module's. A folder that is no loaded module's is a wiring issue, and the skill is left out.
- `folder` is optional: the absolute folder of the skill's item, where its placeholders look for files first.
- `kind` is optional: a text with something in it, the word that the skill's content-type chose for the kind of its body, for the module that writes the skill to state in the measured load of the body. Without it, the body has no kind.

## A piece of the always-on text

Name: `always_on_text`. A piece of the text that a session always has, handed in the hand phase. The baseline joins the pieces by place, a lower place first and pieces of one place in load order, and runs the content steps on each piece.

```json
{"text": "Greet each guest.", "place": 10, "content_type": "notes"}
```

`text` is a text, `place` a whole number, and `content_type` is optional, lowercase letters and digits joined by single hyphens. `module_folder` is optional, as a skill's. The write phase receives the joined text and each piece with its module and its content-type, so that each piece can be measured.

## A part for a worker

Name: `worker_part`. A text that a worker carries, and the content-type it comes from, so that a worker can be given the parts of some content-types only.

```json
{"content_type": "glossary", "text": "The terms, one line each."}
```

Both fields are texts with something in them. A part that carries text of the content is handed in the write phase from `context.texts.content`, after the content steps, so a module reads this form in the last phase.

## A part for the status line

Name: `status_line_part`. A group of the status line, shown from the output of a shell command.

```json
{"name": "usage", "command": "<a shell line>"}
```

Both fields are texts with something in them. A status line runs the command with the agent's status line input, as it is, on standard input. The command is a whole shell line, such as the line that `run_line` of `lib/runs/runs.py` builds to start a module's script through the engine's entry script, in the form `engine.py run --wired <wired folder> <module folder> <script> [arguments]`. Every command written into a wired folder states that wired folder, which sets the script's session (its module, profile, and brand) whatever the session's variables say, so the command works in a session that no launcher started.

## A part for the orientation report

Name: `orientation_report_part`. A part of the report printed at the start of a session, in one of two shapes:

```json
{"name": "state", "text": "The text of the part."}
```

```json
{"name": "predicted", "module_folder": "<the absolute folder of the module>", "script": "predict", "arguments": ["--limit", "20"]}
```

- A text part has a `name` and a `text`. The text may be empty, and then the part has nothing to show.
- A script part has a `name`, the `module_folder` of the module whose script it runs (an absolute path), the `script`'s name, and an optional list of text `arguments`, and `build_script_part` builds it. At the start of a session, the script is run through the engine's entry script with the wired folder and the arguments, in the folder the session started in, which the script reads as its working folder, and its output is the part. `script_part_words` gives the words that run it with no shell.
- A part has a text or a script, never both.
- A text part that carries text of the content is handed in the write phase from `context.texts.content`, after the content steps, so a module reads this form in the last phase.

## The items of an audit

Not handed: the file `audit/items.json` of any module, a list of items. Each is of one of three kinds:

```json
[
  {"name": "terms-in-order", "audit": "term_order", "principle": "Terms are in order"},
  {"name": "terms-stand-alone", "question": "Does each meaning stand alone?", "evidence": "The term and its meaning, quoted"},
  {"name": "terms-are-wanted", "unchecked": "Only the architect knows which terms the work needs."}
]
```

| Kind | Fields | Judged by |
|---|---|---|
| Scripted | `audit`, the name of a scripted audit | That audit |
| Judged | `question`, and the `evidence` that answers it | A reader |
| Unchecked | `unchecked`, the reason why nothing checks it | Nobody |

Each item has a `name` and the fields of exactly one kind (`KIND_FIELDS` of `audit_items.py`), and each field is a text with something in it. These fields are optional:

- `principle` is the bold lead of the principle that the item guards, without the mark that closes it.
- `pack`, for a judged item only, is the name of the pack of evidence that the question is answered from. Without it, the pack is `DEFAULT_PACK`.
- `opens`, for a judged item only, is a list of what the question has its reader open beyond the piece, each one of `OPENS_VALUES`. A kept verdict of the item counts only while what these lead to from the piece stays the same, so an item whose verdict can change with something outside its piece states it.

| `opens` | What the reader opens |
|---|---|
| `amended` | The documents that an amendment of the piece changes |
| `called` | What the functions of the piece call, the setup of their files and classes, and the helpers that their files import from a tests folder |
| `callers` | The functions that call those of the piece |
| `catchers` | The callers, and above each one that does not catch around its call, its callers |
| `engine_glossary` | The engine's `docs/glossary.md` |
| `engine_principles` | The engine's `docs/principles.md` |
| `forms` | The handed forms in `lib/forms/` |
| `item_tests` | The tests and fixtures that a list of files in the piece names |
| `maintained` | For a `MAINTENANCE.md` of the piece, what its module writes and which forms of the library its code imports |
| `module_glossaries` | The glossary of every module |
| `module_texts` | Every document of the content of the module that holds the piece |
| `named` | The skills and documents that the piece names |
| `naming_tests` | The tests of a module that name the option or feature that the piece declares |
| `options` | The options of every module, and the limits of the engine's own profile |
| `resembled` | The functions that the piece says one of its own resembles |
| `shown_files` | The files of code that the piece shows a place of, whole |

- `target` is one of `TARGETS`, the one kind of thing that the item judges, a module or the engine. Without it, the item judges both.

`item_kinds` gives the kind of an item. `read_audit_items` reads a module's file: a module with no file has no items, and an item that is not in the form is a problem and is left out.

## The exceptions of an audit

Not handed: the file `audit/exceptions.json` of a module or of the engine's root, a list of the findings of scripted audits that are right to leave.

```json
[{"audit": "repeated_lines", "path": "docs/till.md", "text": "the line \"Count the till.\" appears 2 times: docs/till.md:4, docs/close.md:9", "reason": "Each page is read alone."}]
```

`audit` is the name of the audit, `path` is the file relative to the audited folder, `text` is the finding's whole message, and `reason` says why the finding is right to leave. Each is a text with something in it, except that `path` is empty for a finding without a file. `exception_covers` tells whether an exception covers a finding: the audit, the path, and the message are the same. The line of the finding, and a line number that its message gives after a file, do not count. `read_exceptions` reads the file: a missing file has no exception, and an entry that is not in the form is a problem and is left out.

## The planted pieces of an audit

Not handed: the file `audit/planted.json` of a module, a list of invented pairs that prove the module's judged items: a reader who judges a planted piece wrong did not judge well.

```json
[{"item": "terms-stand-alone", "path": "content/terms/float.md", "breaks": "Float: see above.", "keeps": "Float: the cash in the till at opening."}]
```

`item` is the name of the item in the module's `audit/items.json`, and `path` is the invented place that the piece is shown under, relative to the audited folder. `breaks` is a piece that breaks what the item asks for, and `keeps` is one that keeps it. Each is a text with something in it. An item may have several pairs.

`breaks` and `keeps` may each begin with a line that says their place, `--- <path>, lines <first> to <last> ---` (`PLACE_LINE`). The piece is then shown at that path and those lines, and `path` does not count. The line itself is not shown when it is the only one of the text. A text with such a line above each of several parts is one piece of several places, and is shown with its lines. `read_planted` reads the file as `read_exceptions` does.

## An agent settings document

Not handed: the file `content/settings/<brand>.json` of any module (`DOCUMENT_PATH` of `settings_document.py`), the settings of a brand's agent that the module enforces or leaves to the architect.

```json
{"enforce": [{"why": "The site is read by scripts.", "settings": {"env": {"SITE": "north"}}, "replace": ["env"]}], "ignore": [{"why": "The architect picks it.", "patterns": ["theme"]}]}
```

`enforce` and `ignore` are optional lists of groups, each with a `why`, a text with something in it. An `enforce` group has `settings`, an object, and optionally `replace`, a list of dotted paths. An `ignore` group has `patterns`, a list of texts with at least one item. `read_settings_document` gives the valid groups and one problem for each group or list that is left out. A missing file has no group. The brand's agent module applies the document, and `engine.py load-order` shows it.

## The place of a transcript reader

Name: `transcript_reader`. The Python file that reads one brand's transcripts into the neutral model of a session's transcript.

```json
{"brand": "<the brand>", "path": "<the absolute path of the reader's file>"}
```

Both fields are texts with something in them, and the path is absolute. `transcript_reader_for` gives the place handed for a brand, the last one handed winning. What the reader's file holds, its functions and the weights of its brand's tokens that it may state, is in the docstring of `lib/transcripts/readers.py`.

## The starting flow

Name: `starting_flow`. The flow that a session works in when it has selected none, handed in the hand phase.

```json
{"flow": "bake"}
```

`flow` is a text with something in it. `handed_starting_flow` gives the name of the last one handed, or an empty text, and one problem for each value out of its form.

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

## The product words of a brand

Not handed: the file `features/<feature>/wiring/<brand>/product-words.json` (`PRODUCT_WORDS_FILE` of `product_words.py`) of the brand's agent module, in which the brand's module lists the words and the names of its product that no neutral part of the engine or of a module uses. The module's architect writes it, and `product_words_of` and `product_names_of` of `modules/maintenance/features/audits/rules/brand_words.py` read it for the audits.

```json
{"words": ["gadget", "side car"], "names": ["TurnGadget"]}
```

Each list holds texts with something in them, and a missing list, or one out of its form, is read as empty:

- `words` are the words of the product as people write them, read by `read_product_words`. The pattern of a word, by `product_word_patterns`, matches it as a whole word in any case, with an optional plural `s`, a space or a hyphen inside it matching either. A word counts wherever it stands.
- `names` are the names that the product's program reads, such as its tools, its events, and the keys of its input and output, read by `read_product_names`. The pattern of a name, by `product_name_patterns`, matches it whole and in its own case. A name counts in a text and in a string value or a comment of Python, and never as an identifier of Python, since neutral code may give its own class the same name.

A name that is also an ordinary word or the name of something outside the product, such as `Read` or the name of a shell, is not listed.

## A watcher

Not handed: a Python file of a module with `watch(event, wired_folder, module_key, clock)`, which gives a message or nothing. `run_watcher` of `lib/sessions/watchers.py` loads the file with the loader it is given (`../docs/watchers.md`) and calls it. An agent's wake adapter starts a watcher from a line of three words after the adapter's own command, each quoted for a shell: the watcher file's absolute path, the wired folder's absolute path, and the module key of the module that wires the watcher. The watcher finds its module's files in the wired folder by that key.
