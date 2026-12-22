# Checks

A check is a script that runs at one time of a session, such as before the agent writes a file, and answers one yes-or-no question about the action at hand. A blocking finding stops the action.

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
| `on_finding` | Yes | `blocks` to stop the action on a finding, or `warns` to tell the agent and let it go on |
| `rule` | No | The name of the rule that the check enforces |
| `filetypes` | No | File patterns, relative to the project's folder, of the files whose writes the check looks at. Every action at the value of `when` when missing |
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

`filetypes` belong to `before_write` and `after_write`, whose action has a file. A value of `when` that is unknown, one that the wired brand has no event for, and `filetypes` on a value without a file are each a wiring issue, and the check is not wired.

## One run for the checks of an event

A brand's wiring has the agent run one command for all the checks of one of its events and matcher of its tools. It writes their declaration into the wired folder at `engine/checks/<values of when>.json`: the time limit of the option `timeout_seconds`, and each check's name, `when`, `on_finding`, script, and file patterns as regular expressions.

At the event, the checks that apply to the action run side by side, each script as a process of its own within the time limit, and the command gives one answer:

- When a blocking check has a finding, it blocks the action, with every message in the reason.
- Otherwise every message reaches the agent as context.

The messages come in the order of the checks: the order of the modules, then of the names. A check that fails or runs over its time is reported in a message of its own, blocks nothing, and leaves the others their answers.

## The script of a check

`scripts/check.py` runs with the Python that runs the engine, with the engine's packages on its import path, in a process group of its own, and with no standard input. A script over its time limit is stopped together with every process it started. It answers by its exit code:

- 0: the action passes.
- 2: a finding. What the script prints on standard error, then on standard output, is the message to the agent, or a line that names the check when it prints nothing.

Any other exit code is a failure.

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
