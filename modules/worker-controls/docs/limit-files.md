# What the limit scripts read and keep

The scripts of the soft token limit and the turn limit run at an agent's events, apart from any wiring, so they read the module's options from a file that the wiring writes, and the worker's progress from its transcript. The guard reads only the event's input.

## The settings file

In the read phase, the shared wiring writes the settings file into the wired folder, under the folder named after the module's key. `utils/limits/limit_settings.py` names its path (`settings_path`), renders it, and reads it, and it imports only the engine's library, so the wiring and the scripts share it. The file is written only when the options can be used and a transcript reader is handed for the brand. It holds:

| Key | What it holds |
|---|---|
| `tier_limits` | Every tier, each with `soft_token_limit`, `soft_token_step`, and `turn_limit`: the general option, with the tier's own from the option `tier_limits` laid over it. So the file states each tier's limits in full |
| `headroom_percent` | The option `headroom_percent`. The scripts take this headroom from each tier's `soft_token_limit` and `turn_limit` before they compare |
| `state_folder` | The profile's state folder, where the step file of each worker is kept |
| `transcript_reader` | The path of the transcript reader handed for the brand |

A script gets the wired folder as its argument and the module's key from the session it runs in. A settings file that is missing, or that lacks a key, a usable headroom, or a tier's limit in its form, reads as none, and the call passes.

## The worker's transcript

An event names the session's transcript and the worker that makes the call. The script loads the transcript reader through the engine's library (`load_reader`), finds the worker's own transcript with the reader's `worker_transcript`, and reads its model calls with `read_thread`:

- The turn limit counts those model calls.
- The soft token limit takes the context of the latest model call.

A call whose worker or session identifier is not safe as a file name, or whose worker has no transcript yet, passes. A reader that cannot be loaded passes the call as well, since every problem of a script lets the call through.

## The tier of a worker

The tier is the last part of the worker's type after a hyphen, when that part is the name of a tier of the engine's library. A worker of any other type takes the largest tier's limits.

## The steps of the soft token limit

The step that a context has reached is none below `soft_token_limit`, the first from it, and one more for each whole `soft_token_step` above it. A note comes when the step reached is higher than the step noted before, and it says the context's size and asks the worker to finish and report soon.

The step noted is kept in a step file per worker: in the session's folder of the state folder (the folder named after the session's identifier), under the subfolder `STATE_SUBFOLDER` of `utils/limits/worker_reading.py`, named after the worker's identifier with the suffix `MARKER_SUFFIX` of the same file. The file holds one whole number. A missing or unreadable file counts as no step noted, so the next note restates the current step.

## The words a worker gets

`utils/limits/limit_rules.py` holds every text: the guard's block (`GUARD_TEXT`), the note of a step (`token_note_text`), and the block of the turn limit (`turn_block_text`). A brand's wiring passes each text on in its agent's form: a block stops the call, and a note goes beside the tool's result.
