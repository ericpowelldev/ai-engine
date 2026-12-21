# When a check runs

A check runs at one value of `when` in a session. The values are the same for every brand, and the `README.md` of each `wiring/<brand>/` maps each value to an event of that agent.

| Value of `when` | The action |
|---|---|
| `session_start` | A session starts |
| `prompt` | The architect sends a prompt |
| `before_write`, `after_write` | The agent writes a file, before or after it |
| `before_shell`, `after_shell` | The agent runs a shell command, before or after it |
| `session_end` | A session ends |

`filetypes` belong to `before_write` and `after_write`, whose action has a file. A value of `when` that is unknown, one that the brand being wired has no event for, and `filetypes` on a value without a file are each a wiring issue, and the check is not wired.
