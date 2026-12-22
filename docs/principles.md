# Principles

This document names what the engine is for and the aims of its design.

## What the engine is for

The engine is the most versatile and modular it can be, and as simple as it can be: it does nothing it does not need to do, leaves every responsibility it can to its architects, and gives its basic features out of the box.

- **A module is one thing with one form.** A module is a folder with a `module.json`, and nothing else makes a folder a module. There are no types of module: a stock module and an architect's own module work the same way. A stock module is only a module in the engine's own folder, which the engine's own profile lists (`modules.md`).
- **A module is identified only by its path.** Nothing in the engine finds, loads, keys, orders, or builds a folder or file name from a module's `name`. The `name` in a module's `module.json` is a label, shown beside the module's folder for reading only (`modules.md`).
- **A profile organizes modules.** A profile lists the modules that load, their order, and their settings. An architect can have any number of profiles, anywhere on a machine (`profiles.md`).
- **Every profile builds on the engine's own profile.** The engine's own profile lists the stock modules in their tested order. Every profile's chain ends there, so a profile states only what differs, and gets the stock modules of a later engine version by itself.
- **Any brand of agent.** Wherever something needs a brand, it names the brand or takes it from the agent modules that a profile loads, and no brand is a default (`brands.md`).

## The aims of its design

- **Mechanize first.** Wherever a script can replace an agent's reasoning, or produce an output that the agent reasons from, the engine uses a script. Reasoning and description are left only to what cannot be mechanized.
- **Nothing in an agent's context without work to do.** Nothing loads into an agent's context that does no work for it.
- **An option changes one behavior.** Each option changes one behavior, and that behavior is what its test proves. No option's behavior cuts across another option.
- **No limit the engine has no need of.** The engine bounds nothing it does not need to bound, such as the number of profiles, modules, flows, projects, or atlases.
- **Missing or empty means all, or the default.** An absent or empty field, list, option, or setting means all, or the default.
- **Every feature can be turned off.** Every feature can be turned off, by leaving its module out of the load order, by turning its module off with `enabled`, or by an option of its module.
- **Every limit has a headroom held in a setting.** Wherever the engine works to a limit or a budget, it stays below it by a headroom, and the headroom is an option of the module that works to that limit.
- **The engine manages nothing outside itself.** Everything connects to the engine. Whatever the engine creates, the architect says where and what: the engine creates nothing without a place and a name from the architect.
- **The engine knows nothing of a project beyond the `.profile/` that points the engine to it.** It holds no list of a project's folders, makes no other folder of a project reachable, and reads nothing of a project but its `.profile/` (`project-profiles.md`).
- **The engine reads only what it is pointed to.** It reads its own folder, the profiles it is given or has in its list of known profiles, and the modules those profiles list. It requires no other folder and looks for none.
- **A minimal baseline.** The baseline, the engine's core, reads a profile, orders its modules, collects what they bring, runs their wiring, and launches an agent. It has no feature of its own: every opinion of the engine is a stock module that a profile can leave out.
- **Independent modules.** A module cares only about what it provides and how, uses only the baseline and the library, and meets other modules through neutral forms, never through a dependency (`modules.md`, *How modules meet*; `../lib/docs/imports.md`). An amendment of a text that no loaded module brings passes silently. A module's text names only its own scripts.
- **Wiring issues in place of rules.** Compatibility is the architect's to manage. A problem found while wiring is a wiring issue: the engine says what could break or is ignored, and the agent still starts.
- **Agent-agnostic code.** The baseline, the library, the profiles, and every part of a module but its `wiring/<brand>/` folders name no brand of agent. Only a module's `wiring/<brand>/` folders have code or words of one brand.
- **Later wins.** Modules load in the order of the load order, and where two of them bring the same thing, the later one wins. Settings are merged from the weakest file to the strongest (`load-order-and-settings.md`).
- **Each value in one place.** A default is stated once, in the `module.json` of its module, and each name of the engine's files and of a profile's files is stated once in the baseline's code.

## Where rules protect

Everything is allowed by default. A mistake that shows itself is left to show itself, and a rule exists only where its absence would harm an architect's files, a secret, or a live session:

- The wiring writes only inside the wired folder, and never over a file that the wiring did not write.
- The values of secret envs are withheld from everything the wiring writes.
- A module's script is started only from inside that module's folder.
- The names that build file names (a profile's name in its launcher, a brand) are lowercase letters and digits joined by single hyphens.
- A launcher is not written when its name would shadow a program of the machine.
- Pulling a later engine version refuses a folder with uncommitted changes, and other states it cannot pull into safely.
- Stock modules guard a live session where a session could harm itself, such as a guard that stops a file write until the content that governs the file is loaded, and a guard that stops a worker from starting a worker of its own.

## Code

The engine's code is Python with the standard library only, at the minimum version that `baseline/scripts/python_version.py` states. `MAINTENANCE.md` says where tests sit.
