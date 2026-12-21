# Contributions and wiring

Wiring turns a profile into a wired folder for one brand of agent: the folder of files that the agent reads. A launcher wires its profile at every start, and `run.sh wire` wires one on demand (`profiles.md`). A wiring resolves the profile, gathers the content of its modules, runs their wiring code in four phases, and writes the wired folder. This document gives that run from an architect's side. `../baseline/docs/connectors.md`, `../baseline/docs/content.md`, and `../baseline/docs/wired-folder.md` give it in the detail that a module's wiring code is written against.

## Connectors

A module's wiring code is in its `wiring/` folder. `wiring/shared/connectors.py` runs for every brand, and `wiring/<brand>/connectors.py` runs only when that brand is wired. A module may have either file, both, or none.

A connectors file lists its connectors, functions that each receive the context of the wiring, by phase, in the lists `HAND`, `READ`, `WRITE`, and `LAST`. It may also list `AMENDMENTS` and `CONTENT_STEPS` (below). The context gives a connector its module's entry name and resolved settings, the profile, the loaded modules, the brand, the envs without the values of secret ones, the routed content, the handoffs, and a writer of the wired folder.

## The four phases

Each phase runs the connectors of every loaded module in load order, and for one module its `wiring/shared/` connectors before its `wiring/<brand>/` ones:

1. **Hand.** Connectors hand their values and contributions. The baseline then collects the contributions and runs the content steps once over every text.
2. **Read.** Connectors that read handed forms run, and may build from them.
3. **Write.** Connectors read the contributions and write them in that agent's form, and a module's wiring writes its own files.
4. **Last.** Connectors that need the finished result run, with the measured loads.

The phases let a module that reads a form see every value that is handed under it, wherever each handing module is in the load order. A connector that raises is a wiring issue that names its module, its connector, and its phase: the files that connector wrote in the last wiring are kept, and the wiring goes on.

## The contributions

A contribution is what a module brings for a session, in a neutral form. After the hand phase, the baseline collects each kind from every loaded module, in load order:

| Contribution | How a module brings it |
|---|---|
| **Procedures** | A document in `procedures/` (`modules.md`), or a connector hands one in the form `procedure` |
| **Content loaded on demand** | Entries of a content-type declared with `on_demand`, or a connector hands a piece in the form `on_demand_piece` |
| **Always-on text** | A connector hands a piece in the form `always_on_text`, with a place that orders it among the others |
| **Measured loads** | A write in the wired folder states the loads of the text it writes: its content-type, its part (always on, description, or body), and the module that brought it. Connectors of the last phase read their sizes |

A procedure or a piece loaded on demand of a later module wins over one of the same name of an earlier module. A module may hand a procedure or a piece for another loaded module by naming it in `brought_by`, and the item then counts as that module's.

In the write phase, the connectors of a brand's wiring read the contributions and write them in that agent's form (`brands.md`). A contribution that holds something and that no connector reads is a warning, so a brand whose wiring lacks a feature leaves a warning, and nothing fails.

## Handed forms

Beside the contributions, modules hand each other values under the names of neutral forms. A connector hands a value with `context.handoffs.hand(<name>, <value>)` and reads every value handed under a name with `context.handoffs.get(<name>)`. Each form is stated in `lib/forms/`, with a function that builds a value and one that gives what is wrong with a value, and `lib/forms/forms.md` describes each. The forms handed between modules, with the stock module that reads each:

| Form | What it carries | Read by |
|---|---|---|
| `worker_part` | A text that a worker carries, with its content-type | `worker-tiers` |
| `status_line_part` | A group of the status line, shown from a shell command | `session-status-line` |
| `orientation_report_part` | A part of the report printed at the start of a session: a text, or a module's script run with the folder the session started in | `session-orientation` |
| `entry_metadata` | The metadata of one entry of a content-type, handed as an offer | `content-scoring` |
| `transcript_reader` | The place of the reader of one brand's transcripts, handed as an offer | Scripts that read a session's transcript |
| `on_demand_pointers` | Whether the files that point to content on demand are written, and their line | A brand's wiring |
| `outside_changes_claim` | A place of the wired folder whose outside changes a module leaves to itself | `content-outside-changes` |

Two more forms are not handed: the items of an audit, in a module's `audit/items.json`, which the maintenance modules read; and a watcher, a Python file that a brand's wake adapter runs. The names of the worker tiers are a neutral form too, by which a module sets something per tier.

A value is handed either for a reader that some module is meant to be, or as an offer, for a reader that may be absent. A form that some module hands and no loaded module reads is one warning that names the modules that handed it. A form handed only as offers is ignored silently. A value that is not in its form is a wiring issue for that one value.

A brand's wiring also hands the baseline the launch facts, what launching needs of that brand, in a neutral form (`brands.md`). A brand's own handoffs, such as the entries of that agent's settings, are handed among the wiring code of that one brand, each under a name of that brand, and that brand's wiring documents state them.

## Content steps

A content step is a function on a text that a module lists in `CONTENT_STEPS` of a connectors file, with its stage. The steps run once over every text after the hand phase: the fields of each routed entry, each procedure, each piece loaded on demand, and each piece of the always-on text.

The stages run in a fixed order, whatever the load order: amend, then fill, then remove markers. Inside one stage, steps run in load order. A step reads the settings of the module that brought its text, so a condition in a text follows that module's options. The stock module `content-placeholders` fills placeholders, such as an env's value or the line that starts a module's script, and removes markers, such as a stretch kept only for one value of an option; its README lists them.

### Amendments

An amendment changes a part that another module declares. It names the text and its part, never the module that brings it, and neither module depends on the other. An amendment of a text that no loaded module brings, or with no loaded module that handles amendments, is a wiring issue. In code, a connector declares a part by its name, and a module lists the name with the function that changes it in `AMENDMENTS` of a connectors file. Only a module that loads after the declaring module amends its part, and an amendment of a part that nothing declares is a warning. In a text, a module marks a part as amendable, and content of the content-type `amendments`, which the stock module `content-type-amendments` handles, changes it in the amend stage; that module's README gives the markers.

## The wired folder

A wired folder is everything that a wiring writes for one profile and one brand, in the profile's `.local/wired/<brand>/<name>/` (`profiles.md`). Every connector writes through one writer, `context.writer`, by a path relative to the wired folder. A module's wiring writes its own files the same way: what no contribution carries, such as the definition files of workers and the data files that the module's scripts read.

The rules that protect:

- **Only inside the wired folder.** A write to a path that leads outside it is refused, and a link is never followed out of it.
- **Never over a file that the wiring did not write.** A file that the last wiring did not write, and that carries no mark of the engine, is the architect's: it is left as it is, and the wiring reports it.
- **Secrets withheld.** A connector receives the envs without the values of the secret ones, so no wired file holds a secret's value.
- **Two writers of one path.** The later write is kept, and the wiring reports both.

Each written file whose format allows a comment carries one line that names the module and the connector that wrote it. The folder is written whole at the end of the wiring: a file is written only when its text changed, and a file of the last wiring that this one did not write is removed. `run.sh wire --dry-run` lists every change and writes nothing.

## The files that the baseline writes

| File | What it is |
|---|---|
| `wiring-log.json` | The wiring's log: the brand, the profile and any project's profile, each wired file with the module and connector that wrote it and a fingerprint of its text, and every wiring issue of the last wiring |
| `places.json` | The places file: the profile's folder, its state and module data folders, any project's profile's folder, the engine's root, and each loaded module's folder by its entry name. A module's script finds its session's places through it, from the wired folder alone |
| `launch-facts.json` | What launching needs of the brand, as its wiring handed it (`brands.md`) |

`../baseline/docs/connectors.md` gives the keys of the places file, and `../baseline/docs/wired-folder.md` the form of the log.

## Wiring issues

A wiring issue is one thing that a wiring found wrong or worth a warning. It names its source, such as a file of a profile, a module, a connector, or a handed form, and the part that is wrong is left out while the rest goes on. `run.sh wire` prints every issue, a launch prints the first ones and the log they are in, and the wiring's log lists them all. A wiring stops only when it has no wired folder to write. `../baseline/docs/issues.md` lists the sources, and `modules.md`, `profiles.md`, and `load-order-and-settings.md` list the warnings of each part.

## Unwiring

Unwiring removes what the wiring wrote, by the wiring's log: each logged file of a wired folder, then the log and the folders it leaves empty. A file that no log lists stays. `run.sh unwire` unwires one profile, or every known profile with `--all` (`maintenance.md`).
