# content-type-checks

The module of the content-type `checks`: a script that runs at one moment of a session and answers one yes-or-no question about the action at hand, such as whether a recipe being written names an oven temperature.

- `module.json` declares the module, its content-type, its options, and its script.
- `utils/` holds the code of the module's validator and of its run of a check.
- `wiring/shared/` holds the moments, the choice of which checks run, and the declaration that a wiring writes for each check.
- `wiring/<brand>/`, one folder per supported brand, maps each moment to an event of that agent, hands the hook of each check to that brand's settings file, and has the adapter that turns a check's outcome into that agent's answer. Its `README.md` documents that wiring for the brand.
- `docs/` explains which checks run and what a wiring does with a check, one document per topic.
- `audit/` holds the questions that an audit asks of every module with checks.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

The defaults are in `module.json`.

| Option | What it sets |
|---|---|
| `each` | Which checks run, by name, as the document `docs/which-checks-run.md` says |
| `timeout_seconds` | The time limit of one run of a check's script, a whole number above zero. Any other value is a wiring issue, and no check is wired |

## Scripts

| Script | What it does |
|---|---|
| `check <declaration file>` | Runs one check for the hook of an agent's event, with the hook's input on standard input, and prints the answer in that agent's form. Its path holds the brand, so it starts with the brand of the wired folder that its hook's line states |

## Forms handed and read

### A check

The content-type sits at `content/checks/` of any module. Each check is a folder there, `<check>/`, with:

- `check.json`, the declaration;
- the script that answers the question;
- a README that states the question.

Each check is one entry of the content-type, named by its `name`, and a check of a later module replaces the check of the same name of an earlier one.

```json
{
  "name": "packet-year",
  "when": "before_write",
  "filetypes": ["packets/**/*.md"],
  "on_finding": "blocks",
  "script": "check.py",
  "rule": "cataloguing-harvest-year"
}
```

| Field | Required | Meaning |
|---|---|---|
| `name` | Yes | The check's name: lower-case letters and digits joined by hyphens, equal to the folder's name |
| `when` | Yes | The moment the check runs at |
| `on_finding` | Yes | `blocks` to stop the action on a finding, or `warns` to tell the agent and let it go on |
| `script` | Yes | The script's path, relative to the check's folder and inside it |
| `filetypes` | No | File patterns, relative to the project's folder, of the files whose writes the check looks at. Every action at the moment when missing |
| `rule` | No | A plain label of what the check enforces |
| `enabled` | No | False for a check that runs only when the option `each` turns it on. True when missing |
| `wiring` | No | The routing lists `agent_brands` and `platforms` |

A file pattern uses `**/` for any number of folders or none, `**` for any text, `*` for any text without a slash, and `?` for one character other than a slash. Each alternative is a pattern of its own, since a pattern with a brace never matches.

The validator turns each of these into a wiring issue that leaves the check out: an item that is no folder; a `check.json` that is missing or no JSON object; a `name` that is missing, of the wrong form, or other than the folder's name; a missing `when`, `on_finding`, or `script`; an `on_finding` other than `blocks` or `warns`; a `script` that leads outside the folder or is no file; a `filetypes` that is no list of texts, or a pattern that holds a brace or starts with `./`; a `rule` that is no text; an `enabled` that is not true or false; and a `wiring` whose lists are no lists of texts.

### Moments

| Moment | The action |
|---|---|
| `session_start` | A session starts |
| `prompt` | The architect sends a prompt |
| `before_write`, `after_write` | The agent writes a file, before or after it |
| `before_command`, `after_command` | The agent runs a shell command, before or after it |
| `session_end` | A session ends |

`filetypes` belong to `before_write` and `after_write`, whose action has a file. A moment that is unknown, one that the brand being wired has no event for, and `filetypes` on a moment without a file are each a wiring issue, and the check is not wired.

### The script of a check

A check's script ending in `.py` runs with the Python that runs the engine, and any other with Bash. It runs in a process group of its own, with no standard input, for at most the time limit, and a script over its time limit is stopped together with every process it started. It answers by its exit code:

- 0: the action passes.
- 2: a finding. What the script prints on standard error, then on standard output, is the message to the agent, or a line that names the check when it prints nothing.

Any other exit code, a script that is no file or cannot start, and a run over the time limit give one line that says so, and the action goes on. A brand's adapter gives a blocking finding as that agent's answer that stops the action, where the event allows it, and any other finding as context for the agent, where the event allows that.

### Variables of a check

| Variable | Holds |
|---|---|
| `ENGINE_CHECK_MOMENT` | The moment the check runs at. |
| `ENGINE_CHECK_FILE` | The path of the file that the action writes, or empty when the moment has no file. |
| `ENGINE_CHECK_COMMAND` | The command that the action runs, or empty when the moment has no command. |
| `ENGINE_SESSION_ID` | The identifier of the session, or empty when the agent gives none. |

Every other variable of the session's environment reaches the script as it is.
