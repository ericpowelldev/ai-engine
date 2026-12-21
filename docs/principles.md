# Principles

The engine turns an architect's content into the files that an agent reads, and launches the agent on them. The architect keeps the content in modules, lists the modules in a profile with their order and their settings, and starts the profile's launcher. The engine then wires the profile: it runs the code of each module for one brand of agent and writes a wired folder that the agent of that brand reads. This document names what the engine is for and the rules of its design.

## What the engine is for

- **A module is one thing with one form.** A module is a folder with a `module.json`, and nothing else makes a folder a module. There are no types of module: a stock module and an architect's own module work the same way. A stock module is only a module in the engine's own folder, which the engine's own profile lists (`modules.md`).
- **A profile organizes modules.** A profile lists the modules that load, their order, and their settings. An architect can have any number of profiles, anywhere on a machine (`profiles.md`).
- **Every profile builds on the engine's own profile.** The engine's own profile lists the stock modules in their tested order. Every profile's chain ends there, so a profile states only what differs, and gets the stock modules of a later engine version by itself.
- **Any brand of agent.** Wherever something needs a brand, it names the brand, and no brand is a default (`brands.md`).

## The rules of its design

- **The engine reads only what it is pointed to.** It reads its own folder, the profiles it is given or has in its list of known profiles, and the modules those profiles list. It requires no other folder and looks for none. The one folder of an architect's own profiles and modules, the process folder, is a recommendation only. The engine manages nothing outside itself, and for whatever it creates outside itself, the architect says where and what.
- **A minimal baseline.** The baseline, the engine's core, reads a profile, orders its modules, collects what they bring, runs their wiring, and launches an agent. It has no feature of its own: every opinion of the engine is a stock module that a profile can leave out.
- **Independent modules.** The engine has no idea of a dependency between modules. A stock module names no other module, and uses only the baseline and the engine's library (`library.md`). Modules meet through neutral forms: a module brings content of a type, or hands a value in a form, and whichever loaded module handles that type or reads that form picks it up. A module's text may name another module's procedure by its own name, and amend a marked part of it, without depending on that module: the amendment applies when a loaded module brings that procedure and a loaded module handles amendments, and is a wiring issue otherwise. A module's text names only its own scripts.
- **Warnings in place of rules.** Compatibility is the architect's to manage. A problem found while wiring is a wiring issue: the engine says what could break or is ignored, and the agent still starts.
- **Agent-agnostic code.** The baseline, the library, the profiles, and every part of a module but its `wiring/<brand>/` folders name no brand of agent. Only a module's `wiring/<brand>/` folders have code or words of one brand.
- **Later wins.** Modules load in the order of the load order, and where two of them bring the same thing, the later one wins. Settings are merged from the weakest file to the strongest (`load-order-and-settings.md`).
- **Each value in one place.** A default is stated once, in the `module.json` of its module, and each name of the engine's files and of a profile's files is stated once in the baseline's code.

## Where rules protect

Everything is allowed by default. A mistake that shows itself is left to show itself, and a rule exists only where its absence would harm an architect's files, a secret, or a live session:

- The wiring writes only inside the wired folder, and never over a file that the wiring did not write.
- The values of secret envs are withheld from everything the wiring writes.
- A module's script is started only from inside that module's folder.
- The names that build paths (a profile's name, a project's profile's name, a brand, and a created module's name) are lowercase letters and digits joined by single hyphens.
- A launcher is not written when its name would shadow a program of the machine.
- Pulling a later engine version refuses a folder with uncommitted changes, and other states it cannot pull into safely.
- Stock modules guard a live session where a session could harm itself, such as a guard that stops a file write until the content that governs the file is loaded, and a guard that stops a worker from starting a worker of its own.

## Code

The engine's code is Python with the standard library only, at the oldest version that `baseline/scripts/python_version.py` states, and Bash for its shell scripts. The baseline and the library keep their tests in a `__tests__/` folder beside each topic, and a module keeps its tests in a `__tests__/` folder at its root.
