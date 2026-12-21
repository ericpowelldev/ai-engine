# How the collector fills the ledger

The README of this module gives the ledger's lines. An action at the end of a turn, of a worker, and of a session reads the agent's event input and runs the collector, which reads only what each transcript gained since its stored position, through the transcript reader handed for the brand. This document gives the detail a maintainer or a brand's wiring meets: the usage settings file, the neutral event, how one run turns transcripts into lines, and the files the collector keeps beside the ledger. The collector prints nothing and never blocks or holds up a session.

## The usage settings file

The shared wiring, `wiring/shared/usage_settings_file.py`, runs in the read phase and writes the usage settings file, `<entry name>/usage.json` in the wired folder, where `<entry name>` is the module's entry name in the load order. Its keys are named in `utils/ledger/usage_settings.py`:

| Key | What it holds |
|---|---|
| `ledger_folder` | The ledger's folder: the folder named after the entry name in the profile's folder of module data |
| `state_folder` | The profile's state folder, where the session's values are |
| `transcript_reader` | The absolute path of the transcript reader handed for the brand, in the form `transcript_reader` of the engine's library, the last one handed counting |
| `profile` | The name of the profile being wired |
| `project` | The name of the project's profile laid over it, or an empty text |

Without a transcript reader handed for the brand, the file is not written, with a wiring issue. The scripts find the file by their own entry name in the wired folder given to them, and a file that is missing or not of its form makes the collector do nothing and the reports stop.

## The neutral event

A brand's action reads its agent's event into a `UsageEvent` of `utils/ledger/collector.py` and calls `collect_event` with the settings and the wait for the lock:

| Field | What it holds |
|---|---|
| `session` | The session's identifier |
| `transcript` | The path of the session's transcript |
| `worker_transcript` | For a worker that ended, the path of its transcript, else empty |
| `worker_id`, `worker_type` | For a worker that ended, its identifier and its type |
| `launch_id` | For a worker that ended, the identifier of the call that launched it, which finds the prompt it belongs to |

An event without a worker's transcript is the end of a turn. An event whose session identifier is not valid, or that has no transcript, does nothing.

## One run

A run takes the ledger's lock, waiting at most the wait given, and does nothing when it cannot. With the lock, it:

1. Deletes each read state whose transcript is gone, or that names none.
2. Reads what the session's transcript gained since its stored place, through the reader's `read_increment`, and builds one line per prompt that ended. The prompt at the transcript's end stays open: its figures are kept in the read state and join the figures it gains later, until a later prompt begins or the turn ends, which writes its line. A prompt's time is the time its transcript gives, else the time kept when it opened, else the run's time.
3. For a worker that ended, reads what the worker's transcript gained and builds one worker line, with the run's time, under the prompt that the session's read state records for its launch.
4. Appends the lines to the ledger file of the run's month, in one write, writes each read state, and removes the failure file.

The labels of each line are the profile and the project of the settings file and the session's value `flow` at the time of the run. The weighted figure uses the weights that the reader states (`token_weights` of the library's `lib/transcripts/readers.py`). When an increment holds a new version of a call that an earlier read already counted, the old call's figures are taken away from its prompt, which is why a line's figures can be a difference.

A run that fails anywhere writes the failure file, and the collector never raises.

## The files beside the ledger

The ledger's folder holds, beside the monthly files:

- **`offsets/`:** one read state per transcript, a JSON object in a file named after a hash of the transcript's path. It holds `transcript`, `session`, `worker` (whether it is a worker's transcript), `cursor` (the saved place, in the form of the library's transcript model), `open` (the open prompt's figures with its number under `prompt`, or `null`), `open_time`, and `launches` (each worker launch's call identifier with its prompt number, the newest `LAUNCHES_KEPT` of `utils/ledger/usage_state.py` kept). A state that is missing or malformed starts fresh, and a transcript that is now shorter than its saved place starts fresh too, read again from its start. The script `measure-session` finds a session's transcript as the main transcript whose state names the session.
- **`lock/`:** the lock folder, there only while a run writes, with a file `owner` that holds the run's process identifier. A lock whose owner process is gone, or that is older than `STALE_LOCK_SECONDS` of `usage_state.py`, is broken.
- **`collector-failure.txt`:** after a failed run, the lines `time=<time>` and `error=<the error's type>: <its message>`, replaced by the next failure and removed by the next run that succeeds.
