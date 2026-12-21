# Glossary

Terms the engine's documents use in one sense each.

- **always-on text**: the text a session always carries, joined from the pieces modules hand.
- **amendment**: a change to a marked part of a text that another module brings. It passes silently when the text is absent.
- **architect**: the person who uses the engine: creates profiles, writes modules, starts launchers.
- **atlas**: a project folder whose profile sets `project` of `project-atlas`, with a map of where each type of record is kept.
- **brand**: a brand of agent, named in lowercase letters, digits, and hyphens. Its code lives only in a module's `wiring/<brand>/`.
- **connector**: a function of a module's connectors file that runs in one phase of a wiring.
- **content-type**: a kind of content that one loaded module handles, by declaring it, for every loaded module.
- **content step**: a function on a text that runs in the amend, fill, or remove-markers stage.
- **contribution**: what the baseline collects from every module for a brand's wiring to write: procedures, the always-on text, and content loaded on demand.
- **engine's own profile**: the profile in `profiles/stock/`, which lists every stock module and on which every chain ends.
- **entry (of content)**: one named result that a validator reads from an item.
- **entry (of a load order)**: one object of `modules` in a `load-order.json`, with a `path`.
- **env**: a named text value of a profile's `envs.json`, given to the scripts that `engine.py run` starts. A secret env's value never reaches a wired folder.
- **handed form**: the neutral shape of a value that one module hands and another reads, defined in `lib/forms/`.
- **item**: one file or folder in a module's folder of a content-type.
- **known profiles**: the profiles this machine has registered, in the engine's `.local/profiles.json`.
- **launch facts**: what a brand's wiring hands so the engine can launch its agent: the program, and the configuration-folder variable.
- **launcher**: the script `<brand>-<profile name>` in the engine's `.local/bin/`.
- **load order**: the ordered list of modules that load, with their options.
- **module key**: the key made from a module's folder path that names its wired files and its data folder. A **project key** is made the same way from a project's folder.
- **option**: a setting that a module declares, with its default, in `module.json`. A **setting** is an option's value in effect once the chain is merged.
- **owner**: the person who maintains the engine, or a copy of it.
- **phase**: one of hand, read, write, and last, the four steps in which connectors run.
- **process folder**: the recommended single folder of an architect's own `profiles/` and `modules/`. The engine never requires it.
- **project's profile**: a `.profile/` in a project's folder, laid over the launched profile.
- **stock module**: a module in the engine's `modules/` that the engine's own profile lists.
- **wired folder**: the folder that one wiring writes for one profile and one brand, and that the agent reads.
- **wiring issue**: one problem that a wiring found. The wrong part is left out, and the agent still starts.
- **`wiring` (of an item's content)**: the routing field of an item's frontmatter or JSON: the lists `agent_roles`, `agent_brands`, and `platforms`, and a group of keys for each brand. It decides which wirings an entry goes to.
