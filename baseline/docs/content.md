# Gathering content and running the content steps

A wiring run gathers the content of every loaded module by content-type, routes it, collects the texts of the session, and runs the content steps once over every text (`connectors.md` gives where each falls in the run). `baseline/features/content/` has all of this but the baseline's own steps, which are in `baseline/features/amendments/` and `baseline/features/placeholders/`.

The engine's `docs/` give the forms: a content-type and its validator in `docs/modules.md`, an item, its routing, the placeholders, the markers, and the amendments in `docs/content.md`, and the texts of a session and a content step in `docs/wiring.md`.

## Gathering

`handled_content_types` of `baseline/features/content/gather.py` gives the module that handles each content-type. `gather_content` then runs that module's validator (`baseline/features/content/validator.py`) over the items of every loaded module, in load order, and in one module in name order.

- A validator receives a copy of its content-type's group of the resolved limits (`../../docs/load-order-and-settings.md`, *Limits*), with the cut percentage under `cut_percent`. An entry without a name and fields is a wiring issue.
- **The cut percentage** is `general.cut_percent` of the resolved limits: how far below a cap the warning of a piece over it says to cut. `baseline/features/profiles/limits.py` resolves the limits and checks its range.
- `is_item_on` of `baseline/features/content/item_feature.py` tells whether the feature that an item states is on.
- An entry of a later module replaces an entry of the same name and takes its place at the end.
- An entry of an item that is a folder has that folder as its `folder` (`../../lib/docs/items.md`).
- A folder inside `content/amendments/` only groups its files, each an item of its own.

`baseline/features/content/route.py` checks the routing fields when an entry is gathered, against its constants `AGENT_ROLES` and `PLATFORMS`. `routed_entries` keeps the entries that go to the wired brand and the machine's platform. `agent_roles` routes nothing in the baseline.

## Collecting the texts

After the hand phase, the baseline collects what modules handed under `COLLECTED_FORMS` of `baseline/features/content/collect.py`. `on_demand_skills` gives the skills of the content-types declared `on_demand`, whose entries stay in the routed content too.

- **The module that brought an item** is the one that handed it, or the loaded module whose folder its `module_folder` names. A `module_folder` that is no loaded module's folder is a wiring issue, and the item is left out.
- **The replaced items** are kept: entries in `ContentType.replaced`, and skills and routed content in `replaced_skills` and `replaced_content` of `SessionTexts`. A replaced item is wired nowhere.
- **The always-on text** is its pieces in the order of their `place`, pieces of one place in the order handed. Each is trimmed, an empty one is left out, and they are joined with `ALWAYS_ON_SEPARATOR`.
- **The kind of a skill** is the word that its content-type chose for its body, as handed (`../../lib/forms/forms.md`). The baseline passes it on and gives it no meaning.

## Running the content steps

`baseline/features/content/steps.py` runs the steps by `STAGES`. The baseline's are `amend_text`, `fill_placeholders`, and `remove_markers`.

- **Which texts:** each text inside the fields of every routed entry but the amendments, the description and the body of each skill, and each piece of the always-on text. A skill from an entry on demand takes its texts from the entry, so no text is changed twice.
- **Parts of an entry:** each document under the field `documents` and each skill under `skills` (`DOCUMENTS_FIELD` and `SKILLS_FIELD` of `lib/documents/item.py`) is a text with its own name, `<entry>--<part>`, and a skill's files are looked for in the folder `skills/<name>/` of the item. Each document under `shared_documents` (`SHARED_FIELD`) is named `~shared--<document>`, and its files are looked for in the folder `~shared` beside the item.
- **What amendments added:** `TextAmendments` of `baseline/features/amendments/amendments.py` keeps, by the name of each amended text, how many characters the amendments made it longer, or 0 when they made it no longer. The number is taken before the placeholders are filled. A text that the steps see twice, as part of an entry and as a handed skill, has one number. `added_chars` of `SessionTexts` gives them all, and `added_chars` of a `Skill` gives the one of its text name.
- **Envs:** an env without a value becomes "not on this machine", with a wiring issue when it is not set and none when it is empty. A secret env is never filled. A text that names an env which no loaded module lists in `envs` of its `module.json` is a wiring issue.
- **Names of skills:** `fill_placeholders` of `baseline/features/placeholders/placeholders.py` leaves `{{SKILL:<name>}}` for a content step of the brand, which writes it with `write_skill_names` of the same file, and only reports a name that no skill has.
