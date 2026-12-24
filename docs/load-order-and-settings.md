# Load order and settings

A profile states in its `profile.json` which modules it names, in which order they load, with which settings, and which limits on content it changes. It is laid over what the profile inherits, so a profile states only what differs. It is the same on every machine: what differs between machines goes in envs, in `.local/env.json`.

## The profile file

```json
{
  "name": "seed-swap",
  "description": "Everyday work of a community seed library.",
  "extends": "../base",
  "modules": {
    "seed-library": "../../modules/seed-library",
    "till": "{{ENV:PATH_SHOP_TILL}}"
  },
  "load_order": ["engine-content", "engine-checks", "...", "seed-library", "till"],
  "configuration": {
    "engine-atlas": { "enabled": false },
    "till": { "enabled": "{{ENV:TILL_ON}}" },
    "seed-library": { "options": { "label_style": "dated" } },
    "engine-workers": { "features": { "limits": false }, "options": { "hang_check": { "hang_seconds": 900 } } }
  },
  "limits": { "general": { "description": 500 } }
}
```

This profile builds on the profile in the sibling folder `base/`. It names two modules of its own, loads `engine-content` and `engine-checks` first, then every other inherited module, then its own two. It turns off `engine-atlas`, sets options of `seed-library` and `engine-workers`, and switches off one feature of `engine-workers`. It changes one limit (*Limits*, below). Where the module `till` is, and whether it loads, differs between machines, so each machine states both in its `.local/env.json`:

```json
{
  "envs": { "PATH_SHOP_TILL": "/Volumes/shop/till", "TILL_ON": true },
  "secrets": { "SEED_LIBRARY_TOKEN": "<the secret value>" }
}
```

The fields `name`, `description`, and `extends` are the profile's own (`profiles.md`). The others are described below.

## Names

`modules` gives a module's folder a short name: lowercase letters and digits joined by single hyphens. The name is a label for the profile's own text. It is turned into the folder at once, and everything after that goes by the folder.

- **Names are inherited,** so a profile uses the names of the profiles beneath it. The engine's own profile names every stock module and the baseline, each with the prefix `engine-`. Give a module of your own a name without that prefix, so that the two never clash.
- **Another folder for an inherited name:** the profile uses the new folder in its own `load_order` and `configuration`, with a wiring issue. What lies beneath keeps the old folder.
- **A second name for a folder** that already has one, in the same file or beneath, is an alias of it. Two names for one folder in one file are a wiring issue, and both reach the folder.
- **A named module that is in no load order** does not load, with a wiring issue.

## The load order

`load_order` is a list of names. Where two modules bring the same thing, the later one wins.

- **Missing, `null`, or empty:** the inherited order.
- **`"..."`** stands for every inherited module that the list does not name, in the inherited order. It stands once: a further one is ignored, with a wiring issue.
- **Without `"..."`,** the list is the whole order. The inherited modules that it lacks do not load, and one wiring issue names them, leaving out each whose `enabled` is `false`.
- **A name** that is unknown, or listed twice, is skipped, with a wiring issue.

So a profile that adds a module writes `["...", "<name>"]`, and one that moves a module names it where it goes, on either side of `"..."`. A module that is left out of the order, or turned off in the configuration, does not load.

**The baseline** is the first module of every profile and is fixed. A load order need not list it, and `engine-baseline` in a list is ignored, with a wiring issue.

### Paths

A path is written in one of four forms, and in no other. The same forms hold for `extends` (`profiles.md`).

| Form | Example | Resolved |
|---|---|---|
| Relative | `../../modules/seed-library` | From the profile's folder |
| Absolute | `/Volumes/shop/till` | As written |
| Home | `~/process/modules/recipes` | From the home folder |
| Engine | `engine:modules/usage` | From the engine's own folder, written with `/` |

A path may hold the placeholder of an env (*Envs in a profile*, below), and has no other variables or named folders. Two paths are one module when they reach one folder, once `~` is expanded and links are followed.

## The configuration

`configuration` is an object by name. Each of its objects has any of these three fields, which mirror `module.json` (`modules.md`):

| Field | What it is | When no profile states it |
|---|---|---|
| `enabled` | Whether the module loads. A module that is off keeps its place in the order | It loads |
| `features` | Feature switches, `true` or `false` | The switches of the module's `module.json` |
| `options` | The module's options | The defaults of the module's `module.json` |

The baseline takes `options` only: it cannot be turned off, and its features are fixed.

A module's settings are its options and the switches of its features. Their defaults are in its `module.json`, and its README describes them. A value that no file states takes its default silently.

- **Options by feature:** a module with several features has each option of one feature under that feature's name, as `options.<feature>.<option>`. A module with one feature has its options flat.
- **By content-type:** in a module that handles content-types, some options, such as `place`, are an object by content-type, as the module's README says:

```json
"engine-content": { "options": { "place": { "instructions": 5 } } }
```

The model and effort of a worker belong to one brand, so their defaults are in that brand's folder, `modules/workers/features/tiers/wiring/<brand>/`. A profile changes them with the option `tiers.brand_tiers` of `engine-workers`.

`engine.py load-order --profile <folder>` prints each option in effect with the file that sets it.

## Limits

The section `limits` of `profile.json` holds the budgets and limits on content, by group. The engine's own profile, `<engine>/profiles/stock/profile.json`, states every one of them, and every profile builds on it. Edit a value in the engine's own profile to change it for every profile. No `module.json` states a limit.

A profile that needs another value states only that one, in its own `limits`:

```json
"limits": { "workers": { "tiers": { "sm": { "turns": 30 } } } }
```

It is merged as configuration is (*The order of merging*, below), so every other limit stays as it was.

- **Names:** the engine's own profile says which names a group has, and the kind of each value: a whole number of 0 or more, a list of texts, or an object. An unknown name is ignored, with a wiring issue.
- **Groups of content-types:** the group of any content-type may also state `always_on`, `description`, `body`, and `body_amended`. A group that the engine's own profile lacks is usable when a module that the profiles name handles a content-type of its name, whether or not that module loads. It takes any name, for a whole number or an object of them, so that the module's validator can have limits of its own. Any other group is ignored, with a wiring issue.
- **A wrong kind:** the value is ignored, with a wiring issue, so the value beneath it holds.
- **Out of range:** the engine's own value applies, with a wiring issue. `general.hard_cap` is at least 1 and at most the engine's own. A number that is divided or counted by is at least 1: `general.chars_per_token`, `token_step`, and those of `script_output` and `audits`. `general.cut_percent` and `workers.headroom_percent` are percentages.
- **0 is no limit,** wherever a size or a count is compared with the limit. A limit that ends in `_amended` is the exception: at 0, the limit on the own text holds for the whole (*Amended texts*, below).

`engine.py load-order --profile <folder>` prints every limit in effect with the file that sets it.

### The hard cap

`general.hard_cap` is the most characters that any body, and the whole always-on text of a file, may have. Agents keep only the start of a longer text, for example after a compaction, so the rest is lost to them. A profile may lower it, and never raise it or turn it off. Any limit on a body, its amended one too, on a description, or on always-on text that is set above it is held to it, with a wiring issue.

### What each limit limits

A soft cap only warns (`principles.md`). Sizes are in characters unless the row says otherwise.

| Group | Limit | What it limits |
|---|---|---|
| `general` | `always_on_total` | Soft cap on the whole always-on text of one file |
| `general` | `body` | Soft cap on one body that a session loads, where its content-type states none |
| `general` | `body_amended` | Soft cap on such a body with what amendments added to it (*Amended texts*, below) |
| `general` | `description` | Soft cap on one description that a session loads, where its content-type states none |
| `general` | `hard_cap` | The hard cap (above) |
| `general` | `cut_percent` | How far below a cap the warning of a text over it says to cut, as a percentage |
| `general` | `chars_per_token` | How many characters count as one token where tokens are estimated |
| `general` | `shell_output` | The output of one shell command that an agent gets whole. A brand's wiring sets it where its agent has such a setting |
| `general` | `exempt_skills` | The skills, by name, whose bodies no soft cap judges. The hard cap still holds |
| Any content-type | `always_on`, `description`, `body`, `body_amended` | Soft caps on one piece of its always-on text, and on one of its descriptions and bodies. `description` and `body` replace the general ones, and `body_amended` replaces the general one. A group that states `body` takes no general `body_amended` |
| `always_on` | `always_on` | One piece of the always-on text whose module states no content-type, such as those of the stock modules |
| `activities` | `load_when` | The text `load_when` of an activity |
| `activities` | `rule.entry`, `gotcha.entry` | All the text of one rule or gotcha, its name aside |
| `activities` | `rule.when`, `rule.do`, `rule.never`, `rule.except`, `rule.why` | The five texts of a rule |
| `activities` | `gotcha.trap`, `gotcha.cause`, `gotcha.do` | The three texts of a gotcha |
| `flows` | `main`, `step` | The main text of a flow, and one of its steps |
| `flows` | `main_amended`, `step_amended` | The same with what amendments added |
| `flows` | `start`, `end` | The text that a flow opens with, and the one it closes with |
| `glossary` | `meaning` | The meaning of one term |
| `glossary` | `total` | All the terms that the main session gets, and all that a worker gets |
| `amendments` | `part` | One section of an amendment |
| `checks` | `message` | The message of one check to the agent. Of a longer one the agent gets the start, and the path of a file that has the whole |
| `request-reminders` | `text` | The text of one reminder |
| `request-reminders` | `reminders` | The number of reminders that the main session gets |
| `session_report` | `part` | One part of the orientation report. A longer one is cut |
| `session_report` | `total` | The whole orientation report. A longer one says so, and is not cut |
| `script_output` | `mention_lines`, `mention_line_chars` | The mentions that the search for mentions of a name lists, in lines, and the characters of each line |
| `script_output` | `wrap_lines` | The lines of each list that the skill `wrap` is shown |
| `script_output` | `usage_rows` | The rows of a table of the usage report |
| `script_output` | `usage_workers`, `usage_tools`, `usage_rereads` | What the measure of a session lists of its costliest workers, of its tools, and of files read more than once |
| `audits` | `pack` | The text of one review pack of an audit |
| `audits` | `mark` | The stretch of a piece after which a mark follows, to show how far a reader read |
| `audits` | `shown_piece` | The longest piece that is shown again with a question. A longer one is named by its file and line |
| `audits` | `shown_problems` | The problems of a refused reading that are named |
| `audits` | `whole_function` | The longest function that a pack shows whole |
| `audits` | `option_readers`, `option_tests` | The numbers of readers and of tests of an option whose code a pack shows |
| `audits` | `option_document_lines` | The number of document lines that a pack shows for an option or a feature |
| `workers` | `brief` | The brief that a session gives a worker of the engine |
| `workers` | `report` | The report of a worker, as its definition asks for it. Nothing measures it |
| `workers` | `definition` | The text that a worker gets as its definition. It counts toward no `always_on_total` |
| `workers` | `headroom_percent` | How far before the soft token limit and the turn limit the engine acts, as a percentage |
| `workers` | `tiers.<tier>.soft_tokens` | The context tokens of a worker at which it is told to report soon. It is never blocked |
| `workers` | `tiers.<tier>.token_step` | The further tokens after which it is told again |
| `workers` | `tiers.<tier>.turns` | The model calls after which a worker's tool calls are blocked |

### Amended texts

What amendments add to a text does not count toward its author's limit. So a body has two soft caps: `body` holds for its own text, and `body_amended` for the whole. The limits `main` and `step` of the flows work the same way. A limit with no `_amended` beside it holds for the whole text, so amendments get no room of their own there. When `_amended` is the lower of the two, the other holds for the whole as well.

### Raising a limit

Leave the engine's own values as they are for a module that several profiles share, so that it fits each of them. Raise a limit in a profile only where the profile's own content adds to a shared text: the whole always-on text, an activity that several modules add to, the glossary, the orientation report, and the definition of a worker. Profiles that are used side by side stay easiest to compare when they raise the same limits to the same values.

## Envs

An env is a named value of one machine or of one person. Each profile of the chain can have envs in its `.local/env.json`:

```json
{
  "envs": { "SEED_LIBRARY_SITE": "https://seed-library.example" },
  "secrets": { "SEED_LIBRARY_TOKEN": "<the secret value>" }
}
```

A value is a text, a number, `true`, `false`, or `null`. `.local/` belongs to one machine and is never shared, so the file holds paths that are valid there only, and every secret.

An env is used in three places:

- **Scripts** that the engine runs through `engine.py run` get every env as an environment variable, secrets included. Each is text, with `true` and `false` in lowercase, and is used as written: a `~` or a relative path in it is not expanded.
- **A profile's values** can be filled from envs (*Envs in a profile*, below).
- **Texts** that an agent reads, and agent settings documents, can be filled with `{{ENV:<name>}}` (`content.md`).

A module lists in `envs` of its `module.json` each env that its texts name, with a description (`modules.md`). An env that only a profile's value uses needs no listing.

### Not set and empty

An env is **not set** when no file has its name, or its value is `null`. It is **empty** when its value is `""`, which says that the machine lacks the thing.

Either way, the env takes the value of the real environment variable of its name when that has one, as in a cloud session with no local file. Otherwise, a use of an env that is not set is a wiring issue, and a use of an empty one is silent.

A value from the real environment is a text. Where it fills a whole value that replaces a number, `true`, or `false`, and in `enabled` and a feature switch, it is converted to that type. A limit is converted to a number also where one may be stated and none stands beneath it. One that cannot be converted is left out, with a wiring issue.

### Secrets

An env is a secret when any file of the chain names it under `secrets`, or a loaded module declares it `secret` in its `module.json`, wherever its value comes from.

- **Only scripts get a secret.** A launch sets no env into the agent's environment, so a secret never enters it.
- **A secret's value** is withheld from every module's wiring, so it never reaches a wired folder.
- **A secret is never filled** into a profile or a text. In a profile, the value that names it is left out, with a wiring issue.

### Names a script never gets

An env is not set for a script when it would replace a variable of the session, or one of the machine that `MACHINE_VARIABLES` in `baseline/features/launching/variables.py` lists, compared without case. Neither is an env whose name is not letters, digits, and underscores with no digit first, or whose value holds a null character. Standard error has a line for each.

### Envs in a profile

`{{ENV:<name>}}` works in every text value of `profile.json`: `name`, `description`, `extends`, a path, a name in `load_order`, `enabled`, a feature switch, and an option or a limit at any depth. It does not work in a key.

- **A value that is only the placeholder** takes the env's value with its type. Inside a longer text, the value is written as text.
- **An env without a value** leaves that value out, so the inherited one or the default holds. A module whose path has no value is skipped, and so is its place in the order. A `load_order` list keeps its other names. Any other list with such a value is left out whole.
- **`extends`** is filled first, from the envs of the profiles read so far, from the launched one down to the one that states it.
- **`name` and `description`** are filled last, once the secrets of every env file and of every loaded module are known: from the envs of the whole chain, and those of a project's profile with its own envs over them. A `name` whose env has no value is the folder's name.
- **Everything else** is filled from the merged envs of every file. A value that was filled before its env was known to be a secret is a wiring issue.

In a text and in an agent settings document, an env without a value becomes "not on this machine".

## The order of resolution

1. The chain, following each `extends`, then a project's profile (`project-profiles.md`).
2. The merged envs of their `.local/env.json` files, and the secrets that those files name.
3. The names to folders, `load_order`, and `enabled`.
4. The `module.json` of each module that loads, with the envs and secrets it declares.
5. Features, options, and limits.
6. Texts.

The lookup of a profile's brands (`brands.md`) follows the same order, with the environment.

## The order of merging

Configuration, limits, and envs merge from the weakest to the strongest:

1. For configuration, the defaults of each module's `module.json`.
2. Each profile, from the engine's own profile to the launched one: its `configuration`, its `limits`, and for envs its `.local/env.json`.
3. A project's profile laid over the launched one (`project-profiles.md`).

The load order of each profile is laid over the order beneath it in the same sequence.

Configuration, limits, and envs merge by one rule:

- **An object** is merged key by key, to any depth.
- **A list replaces the list beneath it whole,** and an empty list does too.
- **`false` and `0`** are values, and replace.
- **An empty value never replaces anything.** An empty text, an empty object, and `null` leave the value beneath them as it is.

## A new machine

`engine.py setup <process folder>` fills in each env that the profiles in use on this machine name, and writes it to their `.local/env.json`. A value comes from the first of these that has it:

1. The process folder itself, for an env that a module declares with `"filled_with": "process_folder"` (`modules.md`, *Envs*). `--set` does not change it.
2. `--set <NAME>=<value>` for every profile, or `--set <profile name>:<NAME>=<value>` for one. A value for every profile replaces those of single profiles.
3. The machine file (*Machine files*, below).
4. The `.local/env.json` files.
5. The real environment variable of the env's name. Such a value is copied into no file.
6. Your answer to a question, in a terminal.

A secret comes only from the last three, and is written only to `.local/env.json`, under `secrets`. A secret that stands under `envs` there is moved to `secrets`.

- **A question** names the profiles that use the env, and is asked once. When more than one profile lacks a value, `setup` then asks whether the answer holds for all of them, and if not, asks for each.
- **A thing that the machine lacks:** press Enter, or pass `<NAME>=` with no value. The env is then empty (*Not set and empty*, above), and is not asked for again.
- **`~/`** at the start of a value that is given with `--set` or typed as an answer becomes the home folder. A value written in a file is used as written.
- **An env file that differs from the machine file:** `setup` shows both and asks which holds. Without a terminal, it keeps the machine file's and prints the other.
- **A profile that extends another** gets in its own `.local/env.json` only what no file of its chain states, or what the machine file gives under its own name.
- **A value can bring new envs,** such as the path of a module that declares its own, so `setup` reads the profiles again until no new env appears. It first settles the envs that an `extends` or the path of a module uses, since only then every declared secret is known.
- **While a part cannot be read,** such as a module whose `module.json` is broken or whose path is not set, an env that only a profile's value uses can still be a secret. `setup` then does not add its value to the machine file, does not show or change a value of it that differs, and leaves the unread part to correct. A module whose path uses an empty env is one that the machine lacks: the env stays out in the same way, and nothing is left to do for the module.
- **Two profiles with one name:** only the first gets its values filled in, and the other is reported.

`engine.py register` asks nothing and reads no machine file. It adds to each profile's `.local/env.json` every env that the profile's values or its loaded modules name and that no file of the chain states, as `null`, and a declared secret under `secrets`. It never changes a value that is there, and it prints each name that is not set, with its description. A project's profile gets its own names only. A module whose path is not set does not load, so the envs that it declares are not known until the path is filled in and `register` runs again.

### Machine files

A machine file, `machines/<machine name>.json` in the process folder, states the values of one machine. It is shared between machines like the rest of the folder, so that every machine can read what the others have.

```json
{
  "host": "SEED-LAPTOP",
  "description": "The library's laptop.",
  "system_os": "mac",
  "system_os_version": "15",
  "system_processor": "arm64",
  "ssh": "seed-laptop",
  "default_profile": "seed-swap",
  "profiles_used": ["seed-swap", "spring-swap"],
  "envs": { "SEED_LIBRARY_SITE": "https://seed-library.example" },
  "profiles": { "spring-swap": { "SEED_LIBRARY_SITE": "https://spring.seed-library.example" } }
}
```

| Field | What it is |
|---|---|
| `host` | The machine's host name, by which `setup` finds the file, ignoring case and everything after the first dot |
| `description` | What the machine is, shown when `setup` asks which machine this is |
| `system_os` | The operating system: `windows`, `mac`, or `linux` |
| `system_os_version` | The major version of the operating system, on Linux after the name of the distribution |
| `system_processor` | The type of the processor, such as `arm64` or `x64` |
| `ssh` | The name by which other machines reach it over SSH. `setup` does not use it |
| `default_profile` | The profile that an agent uses on this machine when none is named: started with no launcher, or by its desktop app (`profiles.md`, *The default profile*). It is also the one meant for the agent's cloud sessions, where it has no effect yet. `setup` reports a name that no profile in use has |
| `profiles_used` | The names of the profiles that this machine uses. `setup` leaves every other profile alone, and does not undo one that it made ready before. Without the field, the machine uses every profile |
| `envs` | Values that hold for every profile |
| `profiles` | By profile name, values that win over `envs`. They hold also for each profile that extends the named one, the nearest winning |

- **Finding the file:** `--machine <name>` picks or creates a file, and writes this machine's host name into it. Without it, `setup` takes the file with this host name. When none has it, `setup` asks which machine this is, and without a terminal stops and lists the choices. In a process folder with no machine file, it asks for a name, and without a terminal takes it from the host name.
- **What the machine runs on,** the `system_` fields: `setup` finds it out and writes it at each run, for whoever reads the file on another machine. On the machine itself, the engine finds out its system each time and does not read these fields. After an upgrade, they are old until the next `setup`.
- **What `setup` writes:** the values from `--set`, the process folder, the `.local/env.json` files, and your answers, only for names that a profile uses and that cannot be a secret. It removes nothing that you wrote, except that a value for every profile replaces those of single profiles. For a new machine file, it also asks which profile is the default.
- **Never a secret:** one that you write into a machine file is not used, and is reported.
- **An edit takes effect at the next `setup`** on that machine, since a profile is resolved from its `.local/env.json` alone.
- **Sharing:** when the file changed, `setup` says so, for you to share it with your other machines.

## Seeing the result

```
python3 "<engine>/engine.py" load-order [--profile <profile folder>] [--project-profile <folder>]
```

It prints what is in effect for a profile, each part with the file or the module it comes from, and writes nothing. In a session, the profile is the session's unless the call names one. It shows:

- the issues of resolving the profile.
- the chain of profiles, and a project's profile laid over it.
- each module in load order, with its description, its features, and its settings, and the modules that do not load, with the reason.
- every limit on content, with the file that sets it.
- the flow: the session's, when the profile is the session's and one is selected, else the option `starting_flow`.
- what each module's agent settings document enforces or ignores for the session's brand (`lib/forms/forms.md`).
- the envs, with each secret hidden.

## Wiring issues

The part that is wrong is skipped or ignored, the wiring goes on, and the agent still starts. `modules.md` lists the issues that concern a module.

- A part of `profile.json` of the wrong form, such as a `load_order` that is not a list, an `enabled` that is not `true` or `false`, or `options` or `limits` that is not an object.
- A name of the wrong form, a path to a folder with no `module.json`, two names for one folder in one file, or an inherited name that is given another folder.
- A named module that is in no load order.
- In `load_order`: an unknown name, a name listed twice, a further `"..."`, or `engine-baseline`.
- A list without `"..."` that lacks inherited modules that are not turned off: one issue names them all.
- In `configuration`: an unknown name, an unknown field, or anything but `options` for `engine-baseline`.
- A setting that is not an option of the module, also inside a feature's group, or a switch of a feature that it does not have, most often a typing mistake.
- In `limits`: an unknown group or name, a value of the wrong kind or out of range, or a size above the hard cap.
- A use of an env that is not set, a secret named in a profile, or a value of the real environment that cannot be converted.
