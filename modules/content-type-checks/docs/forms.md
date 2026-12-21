# Forms

## A check

The content-type sits at `content/checks/` of any module. Each check is a folder there, `<check>/`, with:

- `check.json`, the declaration;
- the script that answers the question, a Python file whose name ends in `.py`;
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
| `when` | Yes | When the check runs, one of the values that `when.md` lists |
| `on_finding` | Yes | `blocks` to stop the action on a finding, or `warns` to tell the agent and let it go on |
| `script` | Yes | The script's path, relative to the check's folder and inside it, ending in `.py` |
| `filetypes` | No | File patterns, relative to the project's folder, of the files whose writes the check looks at. Every action at the value of `when` when missing |
| `rule` | No | A plain label of what the check enforces |
| `enabled` | No | False for a check that runs only when the option `each` turns it on. True when missing |
| `wiring` | No | The routing lists `agent_brands` and `platforms` |

The validator turns each of these into a wiring issue that leaves the check out: an item that is no folder; a `check.json` that is missing or no JSON object; a `name` that is missing, of the wrong form, or other than the folder's name; a missing `when`, `on_finding`, or `script`; an `on_finding` other than `blocks` or `warns`; a `script` that leads outside the folder, does not end in `.py`, or is no file; a `filetypes` that is no list of texts, or a pattern that holds a brace or starts with `./`; a `rule` that is no text; an `enabled` that is not true or false; and a `wiring` whose lists are no lists of texts.

## Variables of a check

| Variable | Holds |
|---|---|
| `ENGINE_CHECK_WHEN` | The value of `when` that the check runs at. |
| `ENGINE_CHECK_FILE` | The path of the file that the action writes, or empty when the value of `when` has no file. |
| `ENGINE_CHECK_COMMAND` | The command that the action runs, or empty when the value of `when` has no command. |
| `ENGINE_SESSION_ID` | The identifier of the session, or empty when the agent gives none. |

Every other variable of the session's environment reaches the script as it is.
