# modules

The stock modules: the modules that come with the engine. Each folder here is one module, a folder with a `module.json`, named after what the module acts on and what it does there. Each has its own `README.md`, which says what it is, with its options, its scripts, and its procedures, and its own `MAINTENANCE.md`. `docs/stock-modules.md` lists them as a set, family by family.

A stock module is an ordinary module, the same in form as an architect's own (`docs/modules.md`). Nothing loads a module because it sits here: a module loads when a profile's load order has an entry with the path of its folder and leaves it on. The engine's own profile, in `profiles/stock/`, has such an entry for every module here, with a path relative to its own `load-order.json`. Every profile builds on that profile, so every profile loads the stock modules that it turns on, until the profile turns one off, moves it, or removes it with one line of its own load order (`docs/load-order-and-settings.md`).

A module of an architect's own sits outside the engine's folder, in the process folder (`docs/profiles.md`), and a profile's load order introduces it by its path (`docs/writing-a-module.md`).
