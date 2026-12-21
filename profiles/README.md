# profiles

The profiles that come with the engine. A profile is a folder with a `profile.json` that lists which modules load, in which order, and with which settings (`docs/profiles.md`).

- `stock/` is the engine's own profile. It lists every stock module by its path in its tested order, with the options that the stock modules need in their entries, and lists no brand, so it gets no launcher. Every profile builds on it: a profile without `extends` builds on it directly, and every chain of `extends` ends at it. `docs/stock-modules.md` describes its files and what it turns on.

An architect's own profiles sit outside the engine's folder, such as in `profiles/` of the recommended process folder, one folder per profile (`docs/profiles.md`, section *The process folder*). `engine.py create-profile` creates one there from `templates/profile/` (`docs/getting-started.md`).
