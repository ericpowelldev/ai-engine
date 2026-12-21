# Scripts

| Script | What it does |
|---|---|
| `context <content-type> [<keyword>...]` | Prints the module that handles the content-type and the content-type's place in a module; the places an entry may go, which are that place in each loaded module outside the engine's root; the limits in effect, which are the option `limits` of the module that handles the content-type; the entries whose name or text holds every word of the keyword as a whole word, ignoring case, each with its module and whether it is in effect; and each name that two modules define, with the module in effect. An empty section prints `(none)`. It writes nothing |
| `engine-word <word> [<argument>...]` | Runs the entry script's word `create-module` or `wire` with the arguments given, so that a procedure states a line that the agent's wiring allows. `wire` takes the session's profile, brand, and project profile for each option the arguments leave out |

The script reads the session from the places file of the session's wired folder, and resolves the profile and the project's profile that the places file names. It exits 0 when it printed the context, and with `USAGE_EXIT_CODE` of `baseline/scripts/script_output.py` when the content-type is missing or unknown (it then lists the content-types on standard error), when no wired folder is known, or when the places file or the profile cannot be read.

It starts through the engine's entry script, as `engine.py run <module path> context <content-type> [<keyword>...]`, with the module's folder as the module path.
