# The baseline's documents

How each mechanism of the baseline works, in the detail that a person needs who maintains the baseline or writes a module's wiring against it. The engine's `docs/` explain the same mechanisms from an architect's side: what a profile, a module, and a launcher are, and how to use them. These documents state what the code does and name the code that does it.

In these documents, `<engine>` stands for the engine's folder, and a path to a part of the engine, such as `baseline/scripts/run.sh`, is relative to the engine's folder. A value that the code holds, such as an exit code or a limit, is named by its constant and its file, never typed.

- `scripts.md`: the entry script, each of its words with its arguments, output, and exit codes, and what a module's script reads of its session.
- `profiles.md`: reading a profile: its chain, its load order, its settings and envs, and the known profiles.
- `content.md`: gathering the content of each content-type, validators and their limits, routing, procedures, the contributions, and the content steps.
- `connectors.md`: a wiring run: the connectors files, the four phases, the context of a connector, the handoffs, amendments, the launch facts, and the places file.
- `wired-folder.md`: the writer and its rules that protect, measured loads, the mark, the wiring's log, and unwiring.
- `launching.md`: making a profile ready, the launchers, the entry on the machine's path, the desktop setting, a launch, the variables of a session, and the pickup of a project's profile.
- `creating.md`: creating a profile or a module from the templates, and writing a project's `.profile/`.
- `issues.md`: the list of wiring issues, how each names its source, and where it is shown.
