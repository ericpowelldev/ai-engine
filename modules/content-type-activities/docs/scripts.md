# Scripts

The script runs through the engine's entry script, as `engine.py run engine:modules/content-type-activities <script> [arguments...]`.

| Script | Arguments | What it does |
|---|---|---|
| `predict` | The patterns file, the folder | Prints each activity whose file patterns match a file in the folder, with its first matching file and how many more match |

The part `predicted activities` of the orientation report runs `predict` with the patterns file that the wiring writes, in the folder the session started in. How `predict` walks the folder and what it prints are in `validation-and-rendering.md`, under *The predicted activities*.
