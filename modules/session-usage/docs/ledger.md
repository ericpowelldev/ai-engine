# The ledger

The ledger is a folder of files named by the run's local month, `<year-month>.jsonl` (the `time` of each line is in UTC), in the module's own folder of the profile's module data: `.local/modules/<module key>/` of the launched profile. Each line is one JSON object, for one prompt of a session or for one worker:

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
