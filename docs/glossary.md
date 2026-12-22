# Glossary

Terms the engine's documents use in one sense each.

- **always-on text**: the text a session always has, joined from the pieces modules hand.
- **amendment**: a change to a marked part of a text that another module brings.
- **architect**: the person who uses the engine: creates profiles, writes modules, starts launchers.
- **atlas**: a project folder with a map of where each type of the project's records is kept.
- **background document**: a document beside an item's `README.md`, which the item's texts point to.
- **brand**: a brand of agent.
- **configuration**: the `configuration` of a `profile.json`: by name, whether each module loads, and its feature switches and options.
- **connector**: a function of a feature's connectors file that runs in one phase of a wiring.
- **content-type**: a kind of content that one loaded module handles for every loaded module.
- **content step**: a function that a wiring runs once over every text.
- **engine's own profile**: the profile in `profiles/stock/`, which lists every stock module and on which every chain ends.
- **entry (of content)**: one named result that a validator reads from an item.
- **entry (of a load order)**: one name in a `load_order`, or `"..."`, which stands for the inherited modules that the list does not name.
- **env**: a named value of a machine, from a `.local/env.json` or the real environment, given to scripts and usable in a profile and in texts.
- **feature**: one thing that a module does, with its code in `features/<feature>/` and a switch that a profile sets.
- **handed form**: the shape of a value that one module hands and another reads, so that neither names the other.
- **item**: one file or folder in a module's folder of a content-type.
- **known profiles**: the profiles this machine has registered.
- **launch facts**: what a brand's wiring hands so the engine can launch its agent.
- **launcher**: the script `<brand>-<profile name>` that starts an agent on a profile.
- **load**: a text that the agent carries, whose size is measured where it is written.
- **load order**: the ordered list of modules that load, stated by name in `load_order` and laid over what a profile inherits.
- **module key**: the key made from the path of a module's folder. A **project key** is made the same way from a project's folder.
- **module name**: a module's name in a wired folder, taken from the module's folder and not from the `name` of its `module.json`: the word part of its key, or the whole key when that part is empty or another loaded module has it.
- **module's short name**: the name that `modules` of a `profile.json` gives a module's folder, used in that profile's load order and configuration. It is only a label.
- **option**: a value that a module declares, with its default, in `module.json`, under its feature's name where the module has several. A **setting** is an option's value in effect once the chain is merged.
- **phase**: one of hand, read, write, and last, the four steps in which connectors run.
- **process folder**: the recommended single folder of an architect's own `profiles/` and `modules/`.
- **project's profile**: a `.profile/` in a project's folder, laid over the launched profile.
- **script**: a Python file of a module that `engine.py run` starts.
- **secret**: an env whose value only scripts get, because a `.local/env.json` names it under `secrets` or a loaded module declares it so.
- **skill**: a text that an agent loads by its name.
- **stock module**: a module in the engine's `modules/` that the engine's own profile lists.
- **wired folder**: the folder that one wiring writes for one profile and one brand, and that the agent reads.
- **wiring**: one run that turns a profile into a wired folder. The `wiring` of an item is the group that decides which wirings it goes to.
- **wiring issue**: one problem that a wiring found. The wrong part is left out, and the agent still starts.
