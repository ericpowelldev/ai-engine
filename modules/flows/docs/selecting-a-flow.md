# Selecting a flow

A session works in one flow at a time, or in no flow. The flow is selected before the session starts, and the architect may switch it in the session. Nothing in the session asks which flow to work in.

1. **Before the session:** the option `default_flow`, set in this module's configuration in a profile or a project's profile, names the flow that a session works in when it has selected none.
2. **In the session:** the architect switches the flow by starting the flow's skill `flow-<flow>`, by naming the flow in the first prompt, or with the script `select`. The skill of a flow and each skill in it tell the agent to keep the flow with `select`.
3. **`select <flow>`** keeps the flow, as given, as the session's value `flow`, and prints the line `Flow:` that names it. A blank or missing flow is refused with a message, and nothing is kept.
4. **`current`** prints the line `Flow:`: the session's flow when the session has kept one, else the default flow marked as the default, else that no flow is selected. Without the session's identifier or its wired folder, the session has no flow kept. `current --name` prints only the flow's name, or nothing when no flow applies.

## Scripts

`select <flow>` and `current [--name]` start in a session as `engine.py run <module path> <script> [arguments]`. `current` exits with `USAGE_EXIT_CODE` of `baseline/features/entry/script_output.py` when the places file of the session's wired folder cannot be used or the session's values file is damaged. `select` then keeps nothing and leaves the file as it is.
