# session-wrap

Wrapping a session: the procedure `wrap`, which brings the records of a session up to date so the next session goes on where this one stopped, cleans up what the session made, and reports; and the cold wrap, a watcher that wakes an idle session which changed files since its last wrap, so that the agent captures what a compaction would lose.

- `module.json` declares the module, its options, and its scripts.
- `procedures/` holds the module's procedures.
- `utils/` holds the code of the module's scripts, and the neutral watcher of the cold wrap with the form of its settings file.
- `wiring/shared/` writes the watcher's settings file for any brand.
- `wiring/<brand>/`, one folder per supported brand, holds the watcher file that reads that agent's event and the hook that runs it through that brand's wake adapter. Its `README.md` documents that brand's wiring.
- `docs/` explains when the cold wrap wakes a session and how its watcher works, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

| Option | What it sets |
|---|---|
| `idle_seconds` | How long a session is idle before it is woken |
| `give_up_seconds` | How long a watcher lives |

Each is a number of seconds above zero. The defaults are in `module.json`. An option of another form is a wiring issue, and no cold wrap is wired.

## Scripts

Each starts through the engine's entry script, as `run.sh run <entry name> <script> [arguments]`, in a session or with the session's wired folder in `ENGINE_WIRED_FOLDER`. The session is the one that `ENGINE_SESSION_ID` names, else the one `--session` names.

| Script | What it does |
|---|---|
| `wrap-state [--folder <folder> ...] [--session <id>] [--hours <hours>]` | Prints when the session began, the values it kept, and the files changed since it began in the working folder and in each `--folder`. With no session, it lists the files changed in the last `--hours` hours. It skips dot folders (a project's `.module/` excepted), wired folders, the state folder, and links. It changes nothing, and exits 2 when the session it names cannot be used |
| `notes append [<text>] [--session <id>]` | Adds a dated entry to `notes.md` in the session's folder of the state folder, from the text or from standard input. It exits 2 when there is no session and 1 when the text is empty |

## Procedures

- `wrap`, started by the architect, brings the records up to date, cleans up, and reports.
- `cold-wrap` is run when the wake message names it.

## Forms handed and read

### The procedure `wrap`

It has the amendable parts `Records` and `Report`, which another module may amend.

### The transcript reader it reads

The place of a transcript reader handed for the brand being wired, in the form `transcript_reader` of the engine's library: the brand and the absolute path of a Python file that reads that brand's transcripts into the library's neutral model. When several are handed for the brand, the last one counts.

### The wake adapter it reads

The brand's wake adapter, which runs a watcher and wakes the session with the watcher's message. How the brand's wiring finds it is documented in `wiring/<brand>/README.md`.

Without a transcript reader or a wake adapter for the brand, the wiring reports an issue and wires no cold wrap.
