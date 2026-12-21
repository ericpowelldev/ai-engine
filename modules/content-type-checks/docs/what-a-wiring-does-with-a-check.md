# What a wiring does with a check

For each check that runs, a brand's wiring writes the check's declaration into the wired folder at `checks/<check>.json`: its name, its `when`, its `on_finding`, its absolute script, its file patterns as regular expressions anchored at both ends, and the time limit of the option `timeout_seconds`. It then hands the agent's action at the event of its `when` to that brand's settings file, which runs the script `check` on the declaration through the engine's entry script. A failure of the entry script never stops the action.
