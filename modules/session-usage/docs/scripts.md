# The scripts

Each script starts as `engine.py run engine:modules/session-usage <script> [arguments...]`. A command that a wiring writes adds `--wired <wired folder>` before the module path, so the script runs for that session. The reports read the usage settings file of the session's wired folder.

| Script | What it does |
|---|---|
| `collect <wired folder> <lock wait seconds>` | The action at the end of a turn, a worker, or a session, in the agent's own form: reads the event and adds what the transcripts gained to the ledger |
| `status-line` | Reads the agent's status line input and prints the part `usage`: `CTX`, the share of the context in use with its tokens and limit, `5H` and `7D`, the share of the five-hour and seven-day rate limits in use with the time each resets. A share is green, then yellow, then red as it nears its limit. A part whose figure is missing is left out |
| `measure-session [--transcript <file>] [--session <id>]` | Reports where the tokens of one session went, from its transcript and its workers' transcripts: the calls and tokens of the main session and of the workers, the workers by model and the costliest of them, the main session's context, the calls that rewrote the cache, the tool results by tool, the files read more than once, and the procedures that ran. Without `--transcript`, the session is the one given, else the current one, and its transcript is the one the collector last read for it |
| `usage-report [--ledger <folder>] [--by <table>] [--session <id or its start>] [--since <day>] [--until <day>] [--top <n>]` | Summarizes the ledger, never reading a transcript: a header with the range, the counts, and the weighted tokens, then one table: `session` (the default, newest first), `prompt` (of one session, which needs `--session`), `procedure`, `flow`, `file`, `worker`, or `trend` (the last weeks). Days are `YYYY-MM-DD` |

The reports change nothing, and exit with `USAGE_EXIT_CODE` of `baseline/scripts/script_output.py` and a message when they cannot run. Weighted tokens are an estimate.
