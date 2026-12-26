# Checks

A check is a script that runs at one time of a session, such as before the agent writes a file, and answers one yes-or-no question about the action at hand. On a finding it warns the agent, stops the action once or each time, or corrects the written file.

## The item

A check is a folder in `content/checks/` of any module:

```
<name>/
├── README.md          its frontmatter, and what it asks, for a person
└── scripts/check.py   the script that answers
```

The name is the folder's, lower case letters and digits joined by hyphens. A check of a later module replaces the check of the same name of an earlier one.

```markdown
---
when: before_write
on_finding: blocks
filetypes: ["packets/**/*.md"]
---

# packet-year

Does the packet being written name its harvest year?
```

| Field | Required | Meaning |
|---|---|---|
| `when` | Yes | When the check runs (section *When a check runs*) |
| `on_finding` | Yes | What happens on a finding: `warns`, `pauses`, `corrects`, or `blocks` (section *What happens on a finding*) |
| `rule` | No | The name of the rule that the check enforces |
| `filetypes` | No | File patterns, relative to the project's folder, of the files whose writes the check looks at. Every action at the value of `when` when missing |
| `needs` | No | A list, such as `["new_text", "prompt"]`, of the facts that the script reads besides its variables (section *Facts a check can ask for*) |
| `enabled` | No | `false` for a check that runs only when the option `each` turns it on |
| `wiring` | No | The routing lists `agent_brands` and `platforms` |
| `feature` | No | A feature of the check's module: the check is left out when it is off |
| `metadata` | No | What is recorded about the check for the people who judge it, as the engine's `docs/content.md`, section *Metadata*, gives it. The agent never receives it |

A check with a problem in one of these, or without `scripts/check.py` inside its folder, is left out with a wiring issue. A problem of `metadata` is a wiring issue too, and the check stays.

## Which checks run

The option `each` is an object from a check's name to `true` or `false`, and it decides for the checks it names. A check that it does not name runs unless its own `enabled` is `false`. A name that no loaded module brings is a wiring issue, and an `each` of another form takes its default, with a wiring issue.

## When a check runs

The values are the same for every brand, and the `README.md` of each `wiring/<brand>/` of the feature maps them to the events of that agent.

| Value of `when` | The action |
|---|---|
| `session_start` | A session starts |
| `prompt` | The architect sends a prompt |
| `before_write`, `after_write` | The agent writes a file, before or after it |
| `before_shell`, `after_shell` | The agent runs a shell command, before or after it |
| `session_end` | A session ends |

`filetypes` belong to `before_write` and `after_write`, whose action has a file. Some results and facts belong to certain values too, as the next two sections say. A value of `when` that is unknown, one that the wired brand has no event for, and `filetypes`, a result, or a fact at a value that it does not belong to are each a wiring issue, and the check is not wired.

## What happens on a finding

| `on_finding` | What happens | At | Use it for |
|---|---|---|---|
| `warns` | The action goes on, and the agent gets the message | Every value of `when` | What is cheap to fix afterwards |
| `pauses` | The action is stopped once, with the message, and the same action then passes | `before_write`, `before_shell` | What is worth catching first, where the agent may still be right |
| `corrects` | The script has corrected the written file, and the message says what it changed | `after_write` | A mistake with one right form |
| `blocks` | The action is stopped each time | Every value of `when` | Real harm |

A warning before an action reaches the agent together with the action's result, so what the agent must read first needs `pauses` or `blocks`. Where a brand's event cannot stop anything, as at the start of a session, the message of `blocks` only informs.

### A pause

- **The same action** is that of the same agent, the main one or one worker, with the same command, or with the same file and the same new text. Each check counts on its own. The message plays no part, so an exact second try always passes, and a changed text that still has a mistake is paused again.
- **Two same calls at one moment:** when an agent sends the same action twice at once, one is stopped and the other passes.
- **Once in a session:** the record of a pause stays for the rest of the session. It is made also when a blocking check stops the same action, since the agent got the message.
- **A pause never becomes a block:** where no record can be made, because the session has no identifier or its folder cannot be written, the check warns.

### A correction

The script changes the written file, whose path is in `ENGINE_CHECK_FILE`, and no other file. It leaves everything else in the file as it was, line endings too, so it reads and writes the file as bytes or, in Python, opens it with `newline=""`. It exits 2 when it corrected something, and 0 when it had nothing to correct. A script that fails or runs over its time stops nothing: the engine puts the file back as it was before the script, its mode and a link in its place too, and the message of the failure says so.

## Facts a check can ask for

A script gets the variables of a check (section *Variables of a check*). What it needs beyond them it lists in `needs`:

| Fact | What it is | At |
|---|---|---|
| `new_text` | The whole text that the file will have after the write | `before_write` |
| `old_text` | The whole text that the file has now, empty for a new file, so that a script can tell a new mistake from an old one | `before_write` |
| `prompt` | The latest message of the architect, never the agent's words | Every value but `session_start` and `session_end` |

The facts come on standard input, as one JSON object that has just the names listed. One line of Python reads them, after `import json, sys`:

```python
facts = json.load(sys.stdin)
```

- **Line endings:** both texts have LF line endings, whatever the file has.
- **A fact that is not known is `null`,** and the script says what follows from that, most often a pass. Both texts are `null` for a notebook and for a file whose path cannot be resolved, and a text that builds on a file that is no UTF-8 text is `null` too. `new_text` is `null` for an edit whose old text is not found in the file. `prompt` is `null` when the transcript has no message of the architect or cannot be read, so a check that waits for the architect's word takes `null` as a finding.
- **At `prompt`,** the fact `prompt` is the text of the event itself, which can also be a notice, such as that of a background task. At every other value it comes from the session's transcript, for a worker's action too. That needs a transcript reader for the brand (the engine's `lib/forms/transcript_reader.py`). Without one, the check is wired with a wiring issue, and the fact is `null`.
- **An answer that the architect picks in a question of the agent** is no message, so `prompt` does not have it.
- **Only what is listed is read,** once for all the checks of an event, so a check without `needs` costs nothing more.
- **A bash script gets no facts.** A check that needs one is written in Python.

## One run for the checks of an event

A brand's wiring has the agent run one command for all the checks of one of its events and matcher of its tools. It writes their declaration into the wired folder at `engine/checks/<values of when>.json`: the settings of the run (the time limit of the option `timeout_seconds`, the limit on a message, the folder of all sessions, and the path of the transcript reader where a check needs one), and each check's name, `when`, `on_finding`, script, file patterns as regular expressions, and `needs`.

At the event, the checks that apply to the action run, each script as a process of its own within the time limit. The corrections run first, one after another in the order of the checks, so that no two change a file at once and every other check sees the corrected file. All others then run side by side. The command gives one answer:

- When a check that blocks or pauses stops the action, every message is in the reason.
- Otherwise every message reaches the agent as context.

The messages come in the order of the checks: the order of the modules, then of the names. A check that fails or runs over its time is reported in a message of its own, blocks nothing, and leaves the others their answers.

## The script of a check

`scripts/check.py` runs with the Python that runs the engine, with the engine's packages on its import path, in a process group of its own where the system has them, and with UTF-8 as the encoding of its standard streams. Its standard input has the facts that the check needs, and nothing for a check without `needs`. A script may leave it unread. A script over its time limit is stopped together with every process it started. It answers by its exit code:

- 0: the action passes.
- 2: a finding, or a correction made. What the script prints on standard error, then on standard output, is the message to the agent, or a line that names the check when it prints nothing.

Any other exit code is a failure.

### The message

Write one or two short sentences, and end them with a recommendation, such as "The label has no harvest year. Add it after the name." Put a list after the sentences, one item on each line.

The limit `checks.message` of the profile (the engine's `docs/load-order-and-settings.md`, section *Limits*) holds for the message of each check, that of a failure too. Of a longer message the agent gets the start, cut at the end of a line where one fits and else at a word, and the path of a file in the session's folder that has the whole. So a cut takes from the list, and the sentences stay. Without a folder for the session, the agent gets the whole message.

### A bash script

A check whose question a bash script answers holds the script beside `check.py`, which starts it with `lib/runs/bash_check.py`:

```python
"""check.py: run check_it.sh as the check it."""

from pathlib import Path

from lib.runs.bash_check import main

raise SystemExit(main(Path(__file__).with_name("check_it.sh")))
```

The docstring of `lib/runs/bash_check.py` states what the bash script reads. A shell file that several checks of a module share sits in the `scripts/` of a feature of that module, and each script reaches it by a path relative to its own folder.

## Variables of a check

| Variable | Holds |
|---|---|
| `ENGINE_CHECK_WHEN` | The value of `when` that the check runs at. |
| `ENGINE_CHECK_FILE` | The path of the file that the action writes, or empty when the value of `when` has no file. |
| `ENGINE_CHECK_COMMAND` | The command that the action runs, or empty when the value of `when` has no command. |
| `ENGINE_SESSION_ID` | The identifier of the session, or empty when the agent gives none. |

Every other variable of the session's environment reaches the script as it is.
