# Scripts

Each script runs as `engine.py run engine:modules/authoring <script> [arguments...]`, where `<script>` is a name of `scripts` in `module.json` or a file's path in the module.

| Script | What it does |
|---|---|
| `engine-word <word> [<argument>...]` | Runs the entry script's word `create-module`, `create-profile`, `load-order`, `register`, `setup`, or `wire` with the arguments given, so that a skill states a line that the agent's wiring allows. `wire` takes the session's profile, brand, and project profile for each option the arguments leave out |
| `find-mentions [--limit <lines>] <name>...` | Prints each line that mentions a name, matched whole and ignoring case, over the loaded modules, the session's profiles, and the engine, each file once. For each name it prints every file's count and, up to the limit, its lines as `file:line: text`, and it says what it left out. It skips hidden files and folders inside a searched folder, Python's caches, and files that are not text. It writes nothing |
| `pull` | Moves the engine's folder to its newest stable version (`update.md`) |
| `content/skills/entry/scripts/entry_context.py <content-type> [<keyword>...]` | Prints the module that handles the content-type and the content-type's place in a module; the places an entry may go, which are that place in each loaded module outside the engine's root; the limits in effect; the entries whose name or text holds every word of the keyword as a whole word, ignoring case, each with its module and whether it is in effect, a shared document being listed once, as `~shared--<document>`; and each name that two modules define, with the module in effect. It writes nothing |
| `content/skills/study/scripts/study_places.py [--profile <folder>] [--project-profile <folder>]` | Prints the engine's root with the README files of the root, the baseline, and the library; the profile's chain; the loaded modules in load order with their READMEs; and each content-type with the module that handles it. It writes nothing |
| `content/skills/doctor/scripts/doctor.py [--profile <folder>] [--repair]` | Checks a profile on this machine (`doctor.md`) |
| `content/skills/create-profile/scripts/examples.py list\|remove [--module <folder>...]` | Lists or removes example items (`examples.md`) |

A script exits with `USAGE_EXIT_CODE` of `baseline/features/entry/script_output.py` when it cannot read its command line or cannot know the session.
