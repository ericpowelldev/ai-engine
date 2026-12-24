# Wiring

Wiring turns a profile into a wired folder for one brand of agent: the folder of files that the agent reads. A launcher wires its profile at every start, and `engine.py wire` wires one on demand (`profiles.md`). A wiring resolves the profile, gathers the content of its modules, runs their wiring code in five phases, and writes the wired folder.

This document has what a module's wiring code is written against. `writing-a-module.md` shows a first connector, and `baseline/docs/connectors.md` how the baseline's code runs a wiring.

## Connectors

A module's wiring code is in its features. `features/<feature>/wiring/shared/connectors.py` runs for every brand, and `features/<feature>/wiring/<brand>/connectors.py` only when that brand is wired. A feature may have either file, both, or none. A connectors file states up to seven lists, each optional:

| List | What it holds |
|---|---|
| `HAND`, `READ`, `WRITE`, `LAST`, `MEASURE` | The connectors of each phase: functions that receive the context |
| `AMENDMENTS` | Pairs of a part's name and a function that amends it (*Amending what a connector builds*) |
| `CONTENT_STEPS` | Functions on a text, each alone or in a pair of its stage and the function (*Content steps*) |

A file imports other files of its module by relative imports that follow the folders. From `features/<feature>/wiring/<brand>/connectors.py`, `from . import sibling` reaches the same folder, `from ..shared import lines` the shared wiring, `from ...ledger import f` the feature's `ledger.py`, and `from ....<other feature>.ledger import f` a file of another feature.

## The five phases

1. **Hand.** Connectors hand their values. The baseline then collects the skills and the pieces of the always-on text, and runs the content steps once over every text.
2. **Read.** Connectors that read handed forms run, and may build from them.
3. **Write.** Connectors read the texts of the session and write them in that agent's form, and a module's wiring writes its own files.
4. **Last.** Connectors that need what the write phase handed or wrote run, and write their own files.
5. **Measure.** Connectors that judge the finished result run, with the measured loads of every file that the earlier phases wrote.

Each phase runs the connectors of every loaded module in load order. Inside a module, it follows the order of the features, and inside a feature, `shared` comes before the brand. So a module that reads a form sees every value handed under it, wherever each handing module is in the load order.

A connector that raises, or a connectors file that fails to load, is a wiring issue. The files that it wrote in the last wiring are kept, and the wiring goes on.

## The context

Every connector receives one context:

| Member | What it is |
|---|---|
| `phase` | The phase it runs in |
| `module_key`, `module_folder`, `connector` | Its module's key and folder, and its own name, `<feature>.<function>` |
| `options` | A copy of its module's resolved settings, with the switches of the features under `features`. An option under a feature is read as `options["<feature>"]["<option>"]`, and one by content-type as `options["<option>"]["<content-type>"]` |
| `option_defaults` | A copy of the options and features in its module's `module.json` |
| `profile`, `project_profile` | The name and folder of the launched profile, and of the project's, or None |
| `modules` | Each loaded module in load order: its key, folder, label, features with whether each is on, and the scripts that its `module.json` names |
| `brand`, `platform` | The wired brand, and the machine's platform |
| `envs` | The envs without the secret ones, in `values`, with `is_secret(name)` |
| `places` | The places of the wiring (`places.json`, below). `wired_module_folder(<module key>)` and `wired_documents_folder(<module key>)` give a loaded module's folders in the wired folder, and `wired_module_file(<module key>, <file name>)` a file in the first, as paths from the wired folder. `data_folder(<module key>)` gives the folder of a module's own data (`modules.md`) |
| `content` | The routed content before the content steps, read-only: the entries of each content-type in load order, each with its `name`, its `module` (a module key), its `fields`, and the lists of its routing |
| `handoffs`, `amender`, `writer`, `issues` | Handing, amending, writing, and reporting (below) |
| `texts` | The texts of the session, in the write phase only, else None |
| `measured_loads` | The measured loads, in the measure phase only, else None |
| `limits`, `limit_defaults` | The limits in effect by group, and those of the engine's own profile, both read-only at every depth (`load-order-and-settings.md`, *Limits*) |

A connector reads the settings of its own module only.

`agent_roles` of an entry is not applied for it: the wiring that writes an entry reads the list, to tell whether the main session, the workers, or both get it.

## The texts of a session

What an agent reads is always-on text or a skill:

- **A skill** is loaded by its name (`content.md`). A connector hands one in the form `skill`, and each entry of a content-type declared `on_demand` is one (`modules.md`, *Content-types*). One name is one skill, whatever its content-type: the later module's wins, and of one module the last handed, a handed skill over an entry on demand. Two skills of one name from one module, of two content-types, or with two names for their texts (*Content steps*) are a wiring issue too.
- **The always-on text** is what every session has. A connector hands a piece in the form `always_on_text`, with a place that orders it among the others, the lowest first.

A module may hand either for another loaded module by giving that module's folder in `module_folder`. The item then counts as that module's: for which of two skills wins, for its settings in the content steps, and for its measured loads.

In the write phase, `texts` has them after the content steps. A brand's wiring writes them in that agent's form (`brands.md`), and a member that it does not read is passed over silently:

| Member of `texts` | What it is |
|---|---|
| `skills` | The skills by name |
| `always_on`, `always_on_pieces` | The always-on text joined, and its pieces in order, each with its module and its content-type |
| `content` | The routed content by content-type |
| `added_chars` | The characters that amendments added to each text that they changed, by text name, read-only |
| `replaced_skills`, `replaced_content` | What later modules replaced, as it was before the steps, so that a connector can list every definition of a name |

## Handed forms

Modules hand each other values under the names of forms. A connector hands one with `context.handoffs.hand(<name>, <value>)`. `context.handoffs.get(<name>)` gives every value handed under a name, in the order handed, and `get_with_modules(<name>)` gives each with the module key of its module. Hand in the hand phase, and read in the read phase or later.

A `worker_part` or a text part of `orientation_report_part` that carries text of the content is different, since the content steps run after the hand phase. Hand it in the write phase from `context.texts.content`, so that its placeholders are filled and its amendments applied, and read it in the last phase. A skill or a piece of the always-on text handed after the hand phase is not collected, with a warning.

`lib/forms/forms.md` describes each form, and its file in `lib/forms/` has a function that builds a value and one that gives what is wrong with a value:

| Form | What it carries | Read by |
|---|---|---|
| `skill` | A text that an agent loads by its name | The baseline, for the brand's wiring |
| `always_on_text` | A piece of the always-on text | The baseline, for the brand's wiring |
| `worker_part` | A text that a worker carries, with its content-type | `engine-workers` |
| `status_line_part` | A group of the status line, shown from a shell command | `engine-statusline` |
| `orientation_report_part` | A part of the report printed at the start of a session: a text, or a module's script run in the folder the session started in | `engine-session` |
| `transcript_reader` | The place of the reader of one brand's transcripts | `engine-checks`, `engine-session`, `engine-usage`, and `engine-workers`, whose scripts read a session's transcript |
| `starting_flow` | The flow that a session works in when it has selected none | `engine-usage` |
| `on_demand_pointers` | Whether the files that point to skills are written, and their line | A brand's wiring |
| `outside_changes_claim` | A place of the wired folder whose outside changes a module leaves to itself | The baseline |

A value that no loaded module reads is passed over silently. A value that is not in its form is a wiring issue for that one value.

A brand's wiring also hands the launch facts and handoffs of its own (`brands.md`).

## Content steps

The content steps change each text of a routed item, a skill, or a piece of the always-on text once. A module adds its own:

```python
def fill_names(text, facts, issues):
    return text

CONTENT_STEPS = [fill_names, ("amend", add_names)]
```

They run in three stages. In each, the baseline's own step comes first, then the modules' in load order. A step stated with no stage runs in `fill`:

| Stage | The baseline's step | What a step of a module gets, and what it is for |
|---|---|---|
| `amend` | Applies the amendments of texts | The amended text, with every placeholder as written. The baseline still fills what the step adds, so it is the stage for a step that adds text with placeholders or markers, or that turns a short form of a module's own into them |
| `fill`, the default | Fills the placeholders | The text with its markers still in it. It is the stage for a step that fills a placeholder of its own, or that works on a finished path. The baseline fills no placeholder that it adds, but still reads a marker that it adds |
| `remove_markers` | Keeps or drops each `when` stretch, and removes the markers | The text as the agent gets it. It is the stage for a step that checks, measures, or lays out the final text. Nothing reads a placeholder or a marker that it adds |

A step that raises, or gives something other than a text, is a wiring issue, and the text goes on as it was. `facts` has the facts of the text:

| Field | What it is |
|---|---|
| `source` | How a wiring issue about the text names it |
| `module`, `settings` | The module that brought the text: its key, and a copy of its resolved settings. A step reads the settings of no other module |
| `text_type` | The content-type of the text. For a piece of the always-on text that states none, `ALWAYS_ON_TEXT_TYPE` of `baseline/features/content/collect.py` |
| `name` | The name of the text (`content.md`, *Amendments*). For a skill handed with a `text_name`, that name, and for a piece of the always-on text that states no content-type, `ALWAYS_ON_TEXT_TYPE` |
| `folder` | The folder of the text's item, or None |
| `skills` | Every skill of the wiring by name, read-only |
| `context` | The facts of the wiring that a connector's context has too, such as the brand and the envs |

## Amending what a connector builds

Beside amending a text, a module can amend a value that another module's connector declares as a part, without either naming the other.

- **Declaring:** `context.amender.declare(<part>, <check>)` states the part, with a check that gives the problem with an amended value, or an empty text. `context.amender.amend(<part>, <value>)` then gives the value with every amendment applied.
- **Amending:** a module lists `(<part>, <function>)` in `AMENDMENTS`. The function receives a copy of the value and gives the changed one. One that raises, or whose result fails the check, is a wiring issue, and the value before it goes on.
- **Order:** only a module that loads after the declaring one amends its part. An amendment from an earlier module, or of a part that nothing declares, changes nothing and passes silently. An amendment of a text has no such order: it applies from any module.

## The wired folder

A wired folder is everything that a wiring writes for one profile and one brand. `profiles.md` and `project-profiles.md` say where it is. A brand's wiring writes the agent's files outside `engine/`, in that agent's form, and the engine's shared files are in `engine/`, the same for every brand:

```
<wired folder>/
├── <the agent's files>
└── engine/
    ├── wiring-log.json, places.json, launch-facts.json
    ├── checks/<values of when>.json
    ├── documents/<module name>/<content-type>/...
    └── modules/<module name>/<file>
```

`modules.md`, *A module's name and key*, says how a module is named there.

A connector writes only through `context.writer`:

| Member | What it is |
|---|---|
| `write(path, content, loads=None, *, value=None)` | Writes a file at the end of the wiring, by its path relative to the wired folder, and gives True when its content differs from the disk. A `value` of plain JSON data is kept with the file in the wiring's log |
| `wired_folder` | The wired folder, as an absolute path |
| `dry_run` | Whether the wiring only lists its changes |
| `previous_log` | A copy of the log of the wiring before this one, or None. Its `value_of(<path>)` gives the value kept with a file, or None |

- **Rules that protect:** a path that leads outside the wired folder raises an error. A file that the wiring did not write is never written over: the write is dropped and reported. When two writers write one path, the later write is kept and both are reported.
- **The mark:** each written file whose format allows a comment has one line that names the module and the connector that wrote it.
- **Written whole:** a file is written only when its text changed, and a file of the last wiring that this one did not write is removed. `engine.py wire --dry-run` lists every change and writes nothing.

### Measured loads

A load is a text that the agent carries. A write states each load in its file as a `Load` of `baseline/features/wired_folder/writer.py`, one or a list, and connectors of the measure phase read the sizes in `context.measured_loads`:

| Field | What it is |
|---|---|
| `content_type` | The content-type the text comes from |
| `part` | `always_on`, `description`, or `body` |
| `module` | Optional: the module key of the module that brought the text. Without it, the writing module |
| `text` or `size` | Optional, one or neither: the text to measure, or the size in characters. With neither, the whole file is measured. A write with several loads states one for each |
| `name` | Optional: the name of the item it measures, such as a skill's name, or the content-type of a piece of the always-on text |
| `kind` | Optional: a word that the content-type chose for a body or an always-on text, by which a measure connector may judge it |
| `added_chars` | Optional: how many characters of the text amendments added |

A wrong load raises an error in the connector.

### Changes from outside

A change to a wired folder that the wiring did not make is a wiring issue, so that it can be moved into the module it belongs in. A changed or removed file is written again. An added one stays, and is reported until it is removed, claimed by a module in the form `outside_changes_claim`, or ignored. Added files are looked for only in the top-level folders that the wiring writes in, since an agent writes files of its own beside them.

The baseline's option `outside_changes` has two settings: `compare`, whether the folder is compared at all, and `ignore`, shell patterns matched against each path relative to the wired folder, where `*` also matches across folders.

### The baseline's own files

| File | What it is |
|---|---|
| `engine/wiring-log.json` | The wiring's log: the brand, the profile and any project's profile, each wired file with the module and connector that wrote it, a fingerprint of its text, and any value kept with it, every wiring issue, and the amendments that changed no text |
| `engine/places.json` | The places file, with absolute paths: `profile_folder`, `sessions_folder`, `module_data_folder`, `project_profile_folder` or `null`, `engine_root`, `module_folders`, each loaded module's folder by its module key, `module_names`, each one's name in the wired folder by its key, and `module_data_folders`, each one's folder of its own data by its key. A module's script finds its session's places through it (`modules.md`, *What a script gets*) |
| `engine/launch-facts.json` | What launching needs of the brand, as its wiring handed it |

## Wiring issues

A wiring issue is one thing that a wiring found wrong or worth a warning. The part that is wrong is left out, the rest goes on, and the agent still starts. A wiring stops only when it has no wired folder to write: for a brand that cannot name one, or an unusable version file of the engine.

`engine.py wire` prints every issue, a launch prints the first ones and the log they are in, `register` and `create-profile` print their count and the log, and the wiring's log lists them all. `modules.md`, `profiles.md`, and `load-order-and-settings.md` list the issues of each part.

An issue is a source and a message, both texts, and one that is added twice is kept once. A connector adds one with `context.issues.add(<source>, <message>)`, and a content step with the `issues` it receives. The source tells a reader which file or code to open, and shows a module as its folder with its label, never as a bare name:

| Source | Where the issue is |
|---|---|
| A file's path | A file of a profile, such as its `profile.json` |
| `module <folder> (<label>)` | A module, or its `module.json`. `context.issues.module_source(<module key>)` gives this text |
| `module <folder> (<label>), connector <connector>` | One connector |
| `module <folder> (<label>) <content-type>/<entry>` | One entry, or one item of content |
| `handoff <name>` | A handed form |
| `writer` | The writer of the wired folder |
| `baseline` | The wiring itself |
