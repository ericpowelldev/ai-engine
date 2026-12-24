# Brands

A brand is a brand of agent: one maker's agent, with its own program and its own form of the files it reads. The engine wires a profile for one brand at a time, and writes one wired folder and one launcher per brand. In this document, `<brand>` stands for the name of a brand.

## A brand in the engine

- **Its name** is lowercase letters and digits joined by single hyphens, since it builds paths. `shared` is never a brand.
- **A brand's module** is a module in a folder named `agent-<brand>`, with a feature that wires for the brand. The engine has one in `modules/` for each brand it wires for.
- **A profile's brands** are those of the brand's modules that load: in its load order and not turned off, resolved as everything else of the profile is, envs included. Each gets a wired folder and a launcher. A profile that should not run a brand turns that brand's module off.
- **The brands that an item may name** in its routing (`content.md`) are the names of the `wiring/<brand>/` folders of the loaded modules' features that are on.

Each feature of a brand's module with something of the brand to know has a `README.md` in its `features/<feature>/wiring/<brand>/`. The one of `launching` has the exact `create-profile` call and the launcher's name. The others have the files the wiring writes and the names of the brand's own handoffs.

## Where the code of a brand lives

The code and the words of one brand live only in a folder `features/<feature>/wiring/<brand>/` of a module, and in the folders of that name in its `__tests__/` and `__fixtures__/`. Any module may have one for each brand it wires. Everything else is free of every brand, the engine's documents included, with two exceptions:

- the name of a brand's module, `agent-<brand>`, which may appear anywhere.
- the file name of an agent settings document, `content/settings/<brand>.json`, whose content is in the words of that brand.

A brand's words are its name, the prefix of its configuration variables, the name of its instruction file, and the words and the names of its product, such as the names of its tools and events, which its module lists in `product-words.json` (`lib/forms/forms.md`). The audit `brand_words` finds them (`modules/maintenance/docs/audits.md`), and `__tests__/test_principles.py` runs it on the engine and on every module. `__tests__/test_engine_is_neutral.py` covers the fixtures folders below the engine's root, which the audit's search for product words leaves out.

The brand-free parts of a module reach a brand's code by a script path that holds `{brand}` (`modules.md`), an item's group of keys per brand (`content.md`), and the handed forms, which the wiring of every brand reads the same way (`wiring.md`).

## The wiring of a brand

A module `agent-<brand>` has what every session of its brand needs from the engine. In a wiring for its brand, it:

- **hands the launch facts** (below).
- **writes the texts of the session in that agent's form** in the write phase, and states their loads (`wiring.md`). The agent's files are written outside the folder `engine/` of the wired folder, whose files are the same for every brand.
- **writes the name of a skill** in each text, where it says `{{SKILL:<name>}}`, with a content step.
- **states its own handoffs:** the values handed only among the wiring code of that brand, such as an entry of the agent's settings, each under a name of that brand. A `README.md` in its `wiring/<brand>/` folders names them.
- **may hand a transcript reader,** in the form `transcript_reader`: the file that reads that brand's transcripts into the neutral model of `lib/transcripts/`, for the scripts that read a session's transcript.
- **may hand a wake adapter,** as one of its own handoffs: it runs a watcher, a neutral file that `lib/docs/watchers.md` describes, and wakes an idle session with the watcher's message.

### The launch facts

What launching needs to know of a brand, handed under the name `launch_facts`:

```json
{"program": "<program>", "config_folder_variable": "<VARIABLE>", "desktop": {"variable": "<VARIABLE>", "app_label": "<label>", "mac_app": "<app>", "windows_program": "<program>"}}
```

| Key | What it is |
|---|---|
| `program` | The program that starts the brand's agent, found on the path. `setup` writes a shell function of this name, or an alias in PowerShell, for the default profile, but none when the name cannot be a function's, such as a path |
| `config_folder_variable` | The variable that names the agent's configuration folder. A launch sets it to the wired folder |
| `desktop` | Optional: `variable`, the variable that points the brand's desktop app at a configuration folder, `app_label`, the app's name in a line that says to open it again, `mac_app`, the app's name that macOS opens it by, and `windows_program`, the program that starts it on Windows, found on the path. Each is optional. Starting the app (`launch --desktop`) needs `variable` and the fact of the platform |

A variable is letters, digits, and underscores, not starting with a digit, and none of `REFUSED_VARIABLES` of `baseline/features/launching/launch_facts.py`: the machine's own and the session's. A brand without launch facts gets no launcher.

## Adding wiring for a brand to a module

A module adds wiring for a brand to a feature with a folder `features/<feature>/wiring/<brand>/`. Its `connectors.py` writes files of its own into the wired folder, or hands what it needs in that agent's form, such as an action that an agent's event starts, to the brand's module as one of the brand's own handoffs. The folder also has the files of the feature's scripts whose path holds `{brand}`. A `README.md` there says what the feature's wiring writes for the brand, and each of the brand's own handoffs that it hands or reads.

Beside its features, a module may have an agent settings document of the brand, in that agent's own words and in the form that the brand's module describes. A feature with no folder for a brand runs only its `wiring/shared/` connectors in that brand's wiring. An env placeholder in a settings document is filled as in a text (`content.md`).

## Wiring another brand

A brand that the engine has no module for needs a module named `agent-<brand>`, whose features do what *The wiring of a brand* lists. It is a module of the architect's own, named in a profile's `modules` and listed in its load order, and each profile that loads it gets the brand's launcher.

Each other module of the profile whose feature needs that brand's form then gets its own `wiring/<brand>/`. The `README.md` files of a brand's module in the engine show each handoff and file that a module of a brand states.
