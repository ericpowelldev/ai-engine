# Skills

The content-type sits at `content/skills/` of any module, and each skill is a folder there, named for the skill. A skill of a later module replaces the skill of the same name of an earlier one. The engine's `docs/content.md` gives the form of a skill, who may start it, and the documents that skills share.

A description over the limit `skills.description`, or `general.description` where that is not stated, is a wiring issue, and the skill stays.

## What a wiring makes of it

- Each skill that goes to the main session (its `agent_roles` empty or naming `main`), the brand, and the platform is handed in the form `skill`, with its folder, as brought by its own module.
- Its background documents and the shared ones are written into the wired folder, and each pointer to one leads to that copy (the engine's `lib/docs/items.md`, section *The copies of background documents*).
- An amendment named `<skill>` changes the skill, and one named `<skill>--<document>` changes a background document.
