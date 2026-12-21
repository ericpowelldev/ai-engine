# A wiring run and its connectors

A wiring run wires one profile for one brand: it resolves the profile, loads each loaded module's wiring for the brand, gathers the content, runs the connectors in four phases, and writes the wired folder. `wire_profile` of `baseline/connectors/wire_profile.py` is the run, and the scripts `wire`, `launch`, `register`, and `create-profile` all call it. The engine's `docs/contributions-and-wiring.md` gives the same run from an architect's side.

## The connectors files

A module's wiring is in its `wiring/` folder. `wiring/shared/connectors.py` runs for every brand, and `wiring/<brand>/connectors.py` runs only when that brand is wired. `shared` is never a brand, and a brand is lowercase letters and digits joined by single hyphens (`brand_problem` of `baseline/connectors/wiring_load.py`). A module may have either file, both, or none, and a missing file is no issue.

`load_wiring` loads, for each loaded module in load order, its `shared` file and then its brand's file. Each module's `wiring/` folder is loaded as a package of its own, named for its place in the load order and its entry name, so the files of two modules never clash, and a connectors file can import its siblings and `..shared` relatively. A file that fails to load is a wiring issue, and the files that its module wrote in the last run are kept (`wired-folder.md`).

A connectors file states up to six lists, each optional:

| List | What it holds |
|---|---|
| `HAND`, `READ`, `WRITE`, `LAST` | The connectors of each phase: functions that receive the context. A connector's name is its function's name |
| `AMENDMENTS` | Pairs of a part's name and a function that amends that part (below) |
| `CONTENT_STEPS` | Pairs of a stage and a function on a text (`content.md`) |

A list that is no list, an item of a phase that is no function, and an item of a pair list that is no pair of a text and a function are wiring issues and are skipped.

The brands that the loaded modules have wiring for are the names of their `wiring/<brand>/` folders (`known_brands_of`). They are the brands that an entry's routing fields may name.

## The order of a run

1. Resolve the profile, with a project's profile laid over it (`profiles.md`). A brand, or a name of the launched profile or the project's profile, that cannot name a wired folder, or an unusable version file of the engine, raises `ValueError`, and nothing is written.
2. Open the writer of the wired folder (`wired-folder.md`), load the wiring of every loaded module, gather and route the content (`content.md`), and order the content steps.
3. **Hand.** Each module's connectors hand their values and contributions.
4. Collect the contributions that were handed with those the baseline gathered, check the names of procedures, and run the content steps once over every text (`content.md`).
5. **Read.** The connectors that read handed forms run, and may build from them.
6. **Write.** Connectors read the contributions and write them in that agent's form, and a module's wiring writes its own files.
7. **Last.** Connectors that need the finished result run, with the measured loads.
8. Read the launch facts, and write the places file and the launch facts file.
9. Report what nothing read, then write the files and the wiring's log.

Each phase runs the connectors of every loaded module in load order, and for one module its `shared` connectors before its brand's. The phases exist so that a module that reads a handed form sees what every module hands, wherever each is in the load order.

A connector that raises is a wiring issue that names its module, its connector, and the phase. The files that connector wrote in the last run are kept, and the run goes on.

## The context

Every connector receives one context, a `SessionContext` of `baseline/connectors/session_context.py`:

| Member | What it is |
|---|---|
| `phase` | The phase it runs in |
| `module`, `connector` | Its module's entry name, and its own name |
| `places` | The places of the run (below) |
| `profile`, `project_profile` | The launched profile's and the project's profile's name and folder; `project_profile` is None when none is laid over |
| `modules` | Each loaded module's entry name and folder, in load order |
| `brand`, `platform` | The wired brand, and the machine's platform |
| `options` | A copy of its module's resolved settings |
| `envs` | The envs of the session without the values of the secret ones, with `is_secret(name)` |
| `writer` | Its writer: it writes in its module's and its own name (`wired-folder.md`) |
| `issues` | The run's wiring issues, with `add(source, message)` (`issues.md`) |
| `handoffs` | The handoffs, in its module's name (below) |
| `amender` | The amender, in its module's name (below) |
| `content` | The routed content, before the content steps: the entries of each content-type, in load order, read-only |
| `contributions` | The contributions, in the write phase only, else None |
| `measured_loads` | The measured loads, in the last phase only, else None |

Reading the entries of a content-type in `content`, in any phase, notes that content-type as read. Asking whether a content-type is there, or listing the content-types, notes nothing. Each entry has `name`, `module`, `fields`, and the lists of its routing fields.

The same facts of the run, a `SessionFacts`, are the `context` of every content step. Beside what a connector sees, they hold each loaded module's resolved settings, read-only, which `settings_of(<entry name>)` gives as a plain copy.

### The contributions

In the write phase, `contributions` has five members, each text after the content steps:

| Member | What it is |
|---|---|
| `procedures` | The procedures by name |
| `always_on` | The always-on text, joined |
| `always_on_pieces` | The pieces of the always-on text in its order, each with its module and its content-type, so that each can be measured |
| `on_demand` | The pieces of content loaded on demand |
| `content` | The routed content by content-type |

Reading a member notes it as read, and reading `always_on_pieces` counts as reading `always_on`. After the write phase, each member that holds something and that no connector read is a warning (`contribution <member>`). The content is one warning that names each content-type with entries that no connector read in any phase; a content-type loaded on demand is left to the warning of `on_demand`. So a brand's wiring that lacks a feature leaves a warning, and nothing fails.

## Handoffs

A connector hands a value to other modules' connectors by a name, and reads every value handed under a name:

| Call | What it does |
|---|---|
| `context.handoffs.hand(name, value)` | Hands a value in its module's name, for a reader that some module is meant to be |
| `context.handoffs.hand(name, value, offer=True)` | Hands a value as an offer, for a reader that may be absent |
| `context.handoffs.get(name)` | Gives every value handed under the name, in the order handed, and notes the name as read |
| `context.handoffs.get_with_modules(name)` | The same, each value with the entry name of the module that handed it |

A value handed in one phase is there for every later connector, so a form handed in the hand phase is read in the read phase or later. Once the phases are done, each name that some module handed as more than an offer and that no connector read is a warning that names the modules that handed it. A name handed only as offers is silent when nothing reads it. The baseline reads the collected forms of the contributions and the launch facts itself, so those are no warning.

The neutral forms that modules hand each other are stated in `lib/forms/`, and `lib/forms/forms.md` lists them. A brand's own handoffs are handed among the wiring code of that brand, each under a name of that brand, and that brand's wiring documents state them.

## Amendments

An amendment lets a module change a part that another module's connector declares, without either naming the other.

- A connector declares a part with `context.amender.declare(name, check)`, or declares it and passes a value through its amendments with `context.amender.amend(name, value)`, which gives the amended value.
- A module lists `(name, function)` in its `AMENDMENTS`. The function receives a copy of the value and gives the changed value.
- Only a module that loads after the declaring module amends its part. Any other amendment is a warning and is not applied.
- A function that raises, or whose result fails the part's check, is a wiring issue, and the value before it goes on.
- An amendment of a part that no connector declared is a warning, once the phases are done. So an amendment of a text that may be absent costs nothing but that warning.

## The launch facts

A module's `wiring/<brand>/` hands the launch facts under the name `launch_facts` (`LAUNCH_FACTS_HANDOFF` of `baseline/launching/launch_facts.py`): what launching needs to know of that brand.

```json
{"program": "<program>", "config_folder_variable": "<VARIABLE>", "desktop": {"variable": "<VARIABLE>", "app_label": "<label>"}}
```

| Key | What it is |
|---|---|
| `program` | The program that starts the brand's agent, found on the path |
| `config_folder_variable` | The variable that names the agent's configuration folder. A launch sets it to the wired folder |
| `desktop` | Optional: `variable`, the variable that points the brand's desktop app at a configuration folder, and `app_label`, the app's name in a line that says to open it again. Each is optional |

A variable must be letters, digits, and underscores, not starting with a digit, and none of `REFUSED_VARIABLES` of `baseline/launching/launch_facts.py`: the machine's own and the session's. A value of another key, or of the wrong form, is a wiring issue and is not used. The last usable value wins, and launch facts handed by more than one module are a warning. The usable value is written into the wired folder as `launch-facts.json` (`LAUNCH_FACTS_FILE_NAME` of `baseline/file_names.py`).

## The places file

Every wired folder holds a places file, `places.json` (`PLACES_FILE_NAME` of `baseline/file_names.py`), so that a script that a session starts finds its places through the wired folder alone. `baseline/wired_folder/places.py` writes and reads it:

| Key | What it is |
|---|---|
| `profile_folder` | The launched profile's folder |
| `state_folder` | The profile's `.local/state/`, where each session leaves what it keeps |
| `module_data_folder` | The profile's `.local/modules/`, each module's own data under its entry name |
| `project_profile_folder` | The project's profile's folder, or `null` |
| `engine_root` | The engine's root |
| `module_folders` | Each loaded module's folder by its entry name |

Each path is absolute. `read_places` raises `PlacesError` for a file that is missing or not in this form. A script reads it through `session_places` of `baseline/scripts/script_session.py` (`scripts.md`).
