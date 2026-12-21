# session-usage

The usage ledger of a profile and its reports. Each turn, each worker, and the end of each session add the token use that the session's transcripts gained to the ledger. Two reports read it: one measures a single session, and one summarizes the ledger. The module also hands the status line a part that shows the context and the rate limits in use.

- `module.json` declares the module and its scripts.
- `utils/` holds the neutral code of the ledger and of the module's scripts.
- `wiring/shared/` writes the usage settings file, for every brand.
- `wiring/<brand>/`, one folder per supported brand, holds the scripts that read that agent's event input and status line input, and hands their actions to that brand's settings file and the part to the status line. Its `README.md` documents that brand's wiring.
- `docs/` explains what the collector does and how it fills the ledger, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

This module has no options.

## Scripts

Each starts through the engine's entry script, as `run.sh run --wired <wired folder> <entry name> <script> [arguments]`, the wired folder setting the session and the brand. The reports find the usage settings file in the wired folder given to the report with its own `--wired`, else in the session's wired folder.

| Script | What it does |
|---|---|
| `collect <wired folder> <lock wait seconds>` | The action at the end of a turn, a worker, or a session, in the agent's own form: reads the event and adds what the transcripts gained to the ledger |
| `status-line` | Reads the agent's status line input and prints the part `usage`: `CTX`, the share of the context in use with its tokens and limit, `5H` and `7D`, the share of the five-hour and seven-day rate limits in use with the time each resets. A share is green, then yellow, then red as it nears its limit. A part whose figure is missing is left out |
| `measure-session [--transcript <file>] [--session <id>] [--wired <folder>]` | Reports where the tokens of one session went, from its transcript and its workers' transcripts: the calls and tokens of the main session and of the workers, the workers by model and the costliest of them, the main session's context, the calls that rewrote the cache, the tool results by tool, the files read more than once, and the procedures that ran. Without `--transcript`, the session is the one given, else the current one, and its transcript is the one the collector last read for it |
| `usage-report [--ledger <folder>] [--wired <folder>] [--by <table>] [--session <id or its start>] [--since <day>] [--until <day>] [--top <n>]` | Summarizes the ledger, never reading a transcript: a header with the range, the counts, and the weighted tokens, then one table: `session` (the default, newest first), `prompt` (of one session, which needs `--session`), `procedure`, `flow`, `file`, `worker`, or `trend` (the last weeks). Days are `YYYY-MM-DD` |

The reports change nothing, and exit 2 with a message when they cannot run. Weighted tokens are an estimate.

## Forms handed and read

### The part `usage` of the status line

The script `status-line` prints the part `usage`, which the module hands to the status line.

### The ledger

The ledger is a folder of files named by the run's local month, `<year-month>.jsonl` (the `time` of each line is in UTC), in the module's own folder of the profile's module data: `.local/modules/<entry name>/` of the profile. Each line is one JSON object, for one prompt of a session or for one worker:

| Key | Value |
|---|---|
| `kind` | `prompt` or `worker` |
| `session` | The session's identifier |
| `prompt` | The prompt's number, counted from 1, and 0 for what came before the first prompt. For a worker, the number of the prompt that launched it, and 0 when that is not known |
| `worker`, `worker_type` | A worker's line only: the worker's identifier and its type |
| `time` | An ISO 8601 time in UTC, from the transcript, or the collector's time when the transcript has none. A worker's line always has the collector's time |
| `profile` | The profile the session was launched from |
| `project` | The project's profile laid over it, or `null` |
| `flow` | The session value `flow` when the line was written, or `null` |
| `model` | The model of most of the line's calls, or an empty text |
| `calls` | The number of model calls |
| `input`, `cache_write`, `cache_read`, `output` | The tokens of each kind |
| `weighted` | The four kinds counted by the weights that the brand's transcript reader states, every kind alike when it states none |
| `peak_context` | The largest context of the line's calls |
| `procedures` | The names of the procedures that ran, each once, in order |
| `files_read` | A list of `path`, `reads`, and `chars`: each file read, how often, and the characters of its results |
| `files_reread` | The paths of `files_read` with more than one read |
| `tool_output` | Each tool's name with the characters of its results |

Two lines with the same session and prompt, or the same session and worker, belong together, since a transcript can gain entries after the line of its turn was written. A reader adds them together. A line's token figures can be a difference, when it corrects a call that an earlier line already counted. A reader skips and counts a line that is no JSON object, or that lacks a key from `model` on, or holds one of another type.
