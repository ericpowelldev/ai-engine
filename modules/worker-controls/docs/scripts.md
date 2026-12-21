# Scripts

Each script is an action at an event of the agent, in that agent's own form. It starts through the engine's entry script with the wired folder it is written into, which sets the brand, as `engine.py run --wired <wired folder> engine:modules/worker-controls <script> [arguments]`.

| Script | What it does |
|---|---|
| `guard` | Reads the event of a call of a tool that starts a worker, and blocks it when a worker makes it |
| `token-limit <wired folder>` | Reads the event after a call of a tool, and gives the worker the note of a newly passed step of the soft token limit less its headroom |
| `turn-limit <wired folder>` | Reads the event before a call of a tool, and blocks it when the worker has reached its turn limit less its headroom |
