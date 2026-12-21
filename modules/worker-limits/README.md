# worker-limits

The limits on a worker: a guard that blocks a worker from starting a worker of its own, a soft token limit that gives a worker a note as its context grows, and a turn limit that stops a worker after a number of model calls. Each limit acts only on the calls of a worker, never on the main agent's.

- `module.json` declares the module, its options, and its scripts.
- `utils/` holds the neutral code of the limits and the code of the module's scripts.
- `wiring/shared/` writes the settings file of the limits, for every brand.
- `wiring/<brand>/`, one folder per supported brand, holds the scripts that read that agent's event input and answer in its form, and hands their actions to that brand's settings file. Its `README.md` gives the events, the answers, and the brand's features that it uses.
- `docs/` explains the three limits and the files of the limits and what they read of a worker's transcript, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

The defaults are in `module.json`.

| Option | What it does |
|---|---|
| `guard` | Whether the guard is on, true or false |
| `soft_token_limit` | The context in tokens at which the first note comes, a whole number above zero |
| `soft_token_step` | The tokens between two further notes, a whole number above zero |
| `turn_limit` | The model calls at which a worker's calls are blocked, a whole number. Zero means none |
| `tier_limits` | By tier, any of `soft_token_limit`, `soft_token_step`, and `turn_limit`, laid over the general ones for that tier's workers |

An option that cannot be used is a wiring issue, and then no limit is wired.

## Scripts

Each is an action at an event of the agent, in that agent's own form, and starts through the engine's entry script with the wired folder it is written into, which sets the brand, as `run.sh run --wired <wired folder> <entry name> <script> [arguments]`.

| Script | What it does |
|---|---|
| `guard` | Reads the event of a call of a tool that starts a worker, and blocks it when a worker makes it |
| `token-limit <wired folder>` | Reads the event after a call of a tool, and gives the worker the note of a newly passed step of the soft token limit |
| `turn-limit <wired folder>` | Reads the event before a call of a tool, and blocks it when the worker has reached its turn limit |

## Forms handed and read

### The transcript reader it reads

The place of a transcript reader handed for the brand being wired, in the form `transcript_reader` of the engine's library: the brand and the absolute path of a Python file that reads that brand's transcripts into the library's neutral model, with each worker's transcript. When several are handed for the brand, the last one counts. The soft token limit and the turn limit need it. Without it, only the guard is wired, with a wiring issue.
