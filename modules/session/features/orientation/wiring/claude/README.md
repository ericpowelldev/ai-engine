# The orientation report in a Claude session

`connectors.py` runs two hand connectors:

- **The instruction file,** `CLAUDE.md`, the file that Claude reads at the root of a project, handed under `instruction_files` as `{"name": "CLAUDE.md"}`, which the feature's shared wiring reads, so the part `entry documents` lists it before `README.md`.
- **The hook at the start of a session,** handed only while the features `values` and `cleanup` are off. `../../../values/wiring/claude/README.md` describes it.
