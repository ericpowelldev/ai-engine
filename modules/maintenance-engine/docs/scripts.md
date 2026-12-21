# Scripts

Each script starts through the engine's entry script, as `engine.py run engine:modules/maintenance-engine <script> [arguments...]`. A script that works on the engine takes `--root <engine folder>`, else the engine's root of the session. Each script is named in the `scripts` of `module.json`.

| Script | What it does |
|---|---|
| `audits` | Runs the scripted audits of the engine outside `modules/` and prints one line per finding |
| `settings` | Prints the settings in effect of this module as the session's profile loads it, else this module's defaults, one line each with the file it comes from, and exits 1 when a number is no whole number above zero or a tier of `tiers` names no worker tier |
| `run-folder` | Makes a new empty folder for one audit run in this module's data folder of the session's profile, and prints its path |
| `inventory` | Writes the engine's files split into areas, each with this module's audit items |
| `gate` | Refuses the audit's report until every area was read in full, every item answered with quoted evidence, and every finding judged |
| `fixes` | Applies the accepted fixes of an audit, each proven by one test file within a time limit, and puts back each one whose proof fails |
| `forms` | Lists the changes of form since the forms recorded with the version, or records them with `--write` |
| `changelog` | Writes the changelog entry of the current version and records the forms |
| `options-table` | Writes the generated table of a module's options into its README, or checks it with `--check` |
