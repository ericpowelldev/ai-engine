# The scripts

Each script starts as `engine.py run engine:modules/usage <script> [arguments...]`. A command that a wiring writes adds `--wired <wired folder>` before the module path, so the script runs for that session. The reports read the usage settings file of the session's wired folder.

| Script | What it does |
|---|---|
| `collect <lock wait seconds>` | The action at the end of a turn, a worker, or a session, in the agent's own form: reads the event and adds what the transcripts gained to the ledger |
| `collector-failure` | Runs as the part `usage` of the orientation report: prints one line while the collector's failure file is there, and nothing otherwise (`collector.md`, *The files beside the ledger*). It always exits with 0 |
| `measure-session [--transcript <file>] [--session <id>]` | Reports where the tokens of one session went, from its transcript and its workers' transcripts: the calls and tokens of the main session and of the workers, the workers by model and the costliest of them, the main session's context, the calls that rewrote the cache, the tool results by tool, the files read more than once, and the skills that ran. Without `--transcript`, the session is the one given, else the current one, and its transcript is the one the collector last read for it |
| `usage-report [--ledger <folder>] [--by <table>] [--session <id or its start>] [--since <day>] [--until <day>] [--top <n>]` | Summarizes the ledgers of all sessions, never reading a transcript. `--ledger` names the folder that holds the sessions' folders. It prints a header with the range, the counts, and the weighted tokens, then one table: `session` (the default, newest first), `prompt` (of one session, which needs `--session`), `skill`, `flow`, `file`, `worker`, or `trend` (the last weeks). In the table `flow`, a line with no flow counts under `default`, the default flow. Days are `YYYY-MM-DD` |

The reports change nothing, and exit with `USAGE_EXIT_CODE` of `baseline/features/entry/script_output.py` and a message when they cannot run. Weighted tokens are an estimate.
