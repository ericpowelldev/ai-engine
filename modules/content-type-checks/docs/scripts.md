# Scripts

| Script | What it does |
|---|---|
| `check <declaration file>` | Runs one check at an agent's event, with the event's input on standard input, and prints the answer in that agent's form. Its path holds the brand, so it starts with the brand of the wired folder that its event's line states |

The brand's action at the event starts it as `engine.py run --wired <wired folder> <module path> check <declaration file>`, with the module's folder as the module path.
