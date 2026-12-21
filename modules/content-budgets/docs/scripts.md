# Scripts

| Script | What it does |
|---|---|
| `loads [--check]` | Prints from the loads file each load with its size, its estimated tokens, and its limit, then the sum, each file's always-on total, and each load or total over its limit. The wired folder is the session's. With `--check` it exits with `FAILURE_EXIT_CODE` when something is over its limit. A missing or unreadable loads file exits with `USAGE_EXIT_CODE`. Both constants are in `baseline/scripts/script_output.py`. It changes nothing |

It starts through the engine's entry script, as `engine.py run engine:modules/content-budgets loads`.
