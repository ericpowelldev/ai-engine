# Selecting a flow

A session works in one flow at a time, or in no flow. The flow is selected before the session starts, and the architect may switch it in the session. Nothing in the session asks which flow to work in.

1. **Before the session:** the option `default_flow`, set in the `options` of this module's entry in the load order of a profile or of a project's profile, names the flow that a session works in when it has selected none. Empty or not set, it means no flow. A name that is no routed flow takes the default, with a wiring issue.
2. **The settings file:** while at least one flow is routed, the wiring writes the checked `default_flow` into `flows.json` in the module's folder of the wired folder, `<module key>/flows.json`, where the scripts read it.
3. **In the session:** the architect switches the flow by starting the flow's procedure `flow-<flow>`, by naming the flow in the first prompt, or with the script `select`. The procedure of a flow and the procedure of each of its guides tell the agent to keep the flow with `select`.
4. **`select <flow>`** keeps the flow, as given, as the session's value `flow`, and prints the line `Flow:` that names it. A blank or missing flow is refused with a message, and nothing is kept. `select` takes no other argument.
5. **`current`** prints the line `Flow:`: the session's flow when the session has kept one, else the default flow marked as the default, else that no flow is selected. Without the session's identifier or its wired folder, the session has no flow kept.
6. **`current --name`** prints only the name of the flow that `current` names, or nothing when no flow applies.
7. **Where the line shows:** the orientation report runs `current` as its part `flow`, and the status line runs `current --name` as its part `flow`.

## Scripts

Each starts as `engine.py run <module path> <script> [arguments]` in a session: `select <flow>`, `current [--name]`. `current` exits with `USAGE_EXIT_CODE` of `baseline/scripts/script_output.py` when the places file of the session's wired folder cannot be used.
