# Principles

What the engine is for, and the aims of its design.

## What the engine is for

**Versatile, modular, and simple.** The engine is the most versatile and modular it can be, and as simple as it can be: it does nothing it does not need to do, leaves every responsibility it can to its architects, and gives its basic features out of the box.

- **A module is one thing with one form.** There are no types of module: the baseline, a stock module, and an architect's own module have one shape (`modules.md`).
- **A module is identified only by its path.** Nothing in the engine finds, loads, keys, orders, or builds a folder or file name from a module's `name`, which is a label for reading only. A profile's short name for a module is a label of the profile's own text.
- **A profile organizes modules,** and builds on the engine's own profile, so it states only what differs (`profiles.md`). It is the same on every machine, and `.local/env.json` is the one file that differs.
- **Any brand of agent.** Wherever something needs a brand, it names the brand or takes it from the agent modules that a profile loads, and no brand is a default (`brands.md`).

## The aims of its design

- **Mechanize first.** Wherever a script can replace an agent's reasoning, or produce an output that the agent reasons from, the engine uses a script. Reasoning and description are left only to what cannot be mechanized.
- **Nothing in an agent's context without work to do.**
- **Content arrives in time.** Content reaches the agent before it reasons about the work that the content governs, never after a first attempt. A check that catches a miss is only a backstop.
- **Content states only departures.** Content states only where the architect's way departs from what the agent does by default.
- **An option changes one behavior.** That behavior is what its test proves. No option's behavior cuts across another option.
- **No limit the engine has no need of,** such as one on the number of profiles, modules, flows, projects, or atlases.
- **Missing or empty means all, or the default.** This holds for a field, a list, an option, and a setting.
- **Every feature can be turned off:** by its switch in the profile's configuration, or with its whole module by the load order or the configuration. The features of the baseline are the exception: they are fixed.
- **A cap on content only warns.** Content over a cap stays in, with a wiring issue that names its size, the cap, and the size to cut to, which is below the soft cap by the limit `general.cut_percent`, or below the hard cap where there is no soft one. A cut is always an offer: no agent cuts content before the architect approves the wording.
  - **A soft cap** is a limit of a profile, and says how large the architect wants a text to be.
  - **The hard cap** is the limit `general.hard_cap`, for any body and for the whole always-on text of a file. No profile raises it, since agents may cut off what is longer, and its warning says that the engine may not work as expected.
- **A limit on a worker has a headroom held in a setting.** The engine acts before a worker reaches its limit, by a percentage that is the profile's limit `workers.headroom_percent`.
- **The engine manages nothing outside itself.** Everything connects to the engine, and what connects to it is not the engine's concern. This does not keep the engine from changing the machine it is on: it may make each change that it needs in order to work there, such as putting its launchers on the path. Whatever the engine creates, the architect says where and what: the engine creates nothing without a place and a name from the architect.
- **The engine reads only what it is pointed to:** its own folder, the profiles it is given or has in its list of known profiles, and the modules those profiles list. It requires no other folder and looks for none. Of a project, it reads nothing but its `.profile/`, and it makes no other folder of the project reachable (`project-profiles.md`).
- **A minimal baseline.** The baseline reads a profile, orders its modules, collects what they bring, amends and fills their texts, runs their wiring, reports the changes made from outside, and launches an agent. Every opinion of the engine beyond that is a stock module that a profile can leave out.
- **Independent modules.** A module cares only about what it provides and how, uses only the baseline and the library, and meets other modules through handed forms, never through a dependency (`modules.md`, *How modules meet*). A module's text names only its own scripts.
- **Wiring issues in place of rules.** Compatibility is the architect's to manage. A problem found while wiring is a wiring issue: the engine says what could break or is ignored, and the agent still starts.
- **Agent-agnostic code.** Only a module's `wiring/<brand>/` folders have code or words of one brand (`brands.md`).
- **Later wins.** Where two modules bring the same thing, the one later in the load order wins, and settings are merged from the weakest file to the strongest (`load-order-and-settings.md`).
- **Each value in one place.** A default is stated once, in the `module.json` of its module. The limits are the exception: the engine's own profile states them all in its section `limits` (`load-order-and-settings.md`, *Limits*), and no `module.json` states one. Each default of one brand is in that brand's folder, and each name of the engine's files and of a profile's files is stated once in the baseline's code.

## Where rules protect

**Everything is allowed by default.** A mistake that shows itself is left to show itself, and a rule exists only where its absence would harm an architect's files, a secret, or a live session:

- **The wiring writes only its own files.** The wiring writes only inside the wired folder, and never over a file that the wiring did not write.
- **Secret values are withheld.** The values of secret envs are withheld from everything the wiring writes.
- **Scripts start from inside their module.** A module's script is started only from inside that module's folder.
- **Names that build file names have one form.** The names that build file names (a profile's name in its launcher, a brand) are lowercase letters and digits joined by single hyphens.
- **A launcher shadows no program.** A launcher is not written when its name would shadow a program of the machine.
- **A project's profile waits for the architect.** A project's profile is used only once the architect has added it to the known profiles.
- **A pull refuses an unsafe folder.** Pulling a later engine version refuses a folder with uncommitted changes, and other states it cannot pull into safely.
- **Stock modules guard a live session.** Stock modules guard a live session where a session could harm itself, such as a guard that stops a file write until the content that governs the file is loaded, and a guard that stops a worker from starting a worker of its own.

## Code

**Python with the standard library only.** The engine's code is Python with the standard library only, at the minimum version that `baseline/features/entry/python_version.py` states. `MAINTENANCE.md` says where tests sit.
