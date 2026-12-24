# Selecting a flow

A session works in one flow at a time. The default flow, named `default`, is working in no special flow, and is selected like any flow. The flow is selected before the session starts, and the architect may switch it in the session. Nothing in the session asks which flow to work in.

1. **Before the session:** the option `starting_flow`, set in this module's configuration in a profile or a project's profile, names the flow that a session works in when it has selected nothing.
2. **In the session:** the architect switches the flow by starting the flow's skill `flow-<flow>`, by naming the flow in the first prompt, or with the script `select`. The skill of a flow and each skill in it tell the agent to keep the flow with `select`. The skill `flow-default` leaves the session's flow, and tells the agent to keep the default flow with `select`.
3. **`select <flow>`** keeps the flow as the session's value `flow`, and prints the line `Flow:` that names it. It takes `default` and each routed flow. Any other name is refused with a message that lists these, a blank or missing one with a message too, and what the session has kept stays.
4. **`current`** prints the line `Flow:`: what the session has kept, else the starting flow, marked as the starting flow unless it is the default flow. Without the session's identifier or its wired folder, the session has nothing kept. `current --status-line` prints the flow's group of the status line: its name, first letter capitalized, in the color `PINK`, then `STATUS_LINE_LABEL` in parentheses in the color `GRAY`, all three of `features/flows/scripts/current_flow.py`.

## Scripts

`select <flow>` and `current [--status-line]` start in a session as `engine.py run <module path> <script> [arguments]`. `current` exits with `USAGE_EXIT_CODE` of `baseline/features/entry/script_output.py` when the places file of the session's wired folder cannot be used or the session's values file is damaged. `select` then keeps nothing and leaves the file as it is.
