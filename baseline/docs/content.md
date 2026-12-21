# Content, contributions, and content steps

A wiring run gathers the content of every loaded module by content-type, routes it to the brand and the platform, collects the contributions, and runs the content steps once over every text. `baseline/content/` does the gathering, the routing, and the content steps, and `baseline/contributions/` collects the procedures, the always-on text, and the content loaded on demand. `connectors.md` gives where each of these falls in the phases.

## Content-types

A module declares a content-type in the `content_types` of its `module.json`:

| Field | What it is |
|---|---|
| `name` | The content-type's name |
| `path` | Where a module keeps items of this type, relative to the module's folder, such as `content/<content-type>` |
| `validator` | The Python file, relative to the module's folder, that reads one item |
| `on_demand` | Optional, true or false: whether the entries are content loaded on demand |

`path` and `validator` must stay inside the module's folder, and a name declared twice in one `module.json` is a warning. `handled_content_types` of `baseline/content/gather.py` gives the module that handles each content-type: the one listed last in the load order that declares it. Its declaration counts, and every other module's declaration of that name is set aside.

## Gathering

`gather_content` runs the handler's validator over the items of every loaded module, in load order. A module's items of a type are the entries of the type's `path` in that module, in name order, hidden ones left out; a `path` that names a file is its one item. An entry of a later module replaces an entry of the same name and takes its place at the end.

A folder `content/<name>/` of a module for which no loaded module handles a content-type is passed over silently.

### Validators

A validator file states one function:

```python
def validate(path, limits):
    return entries, problems
```

`path` is one item. `entries` is a list, each entry an object with `name`, a text, and `fields`, an object. `problems` is a list of texts. Each problem is a wiring issue of that item, and an entry without a name and fields is one too. A validator that fails to load or raises is a wiring issue, and that content-type or that item gives no entry. `baseline/content/validator.py` loads and runs validators.

`limits` is a copy of the option `limits` (`LIMITS_OPTION` of `baseline/content/gather.py`) in the resolved settings of the module that handles the content-type, empty when it is missing or no object. So the limits of a content-type are set in a profile's settings of its handling module, and each module's validator reads the keys it knows.

## Routing

Two fields of an entry route it. `baseline/content/route.py` checks them when an entry is gathered, and an entry whose routing fields are wrong is a wiring issue and is left out.

- `wiring`: an object with up to three lists. `agent_brands` holds brands that the loaded modules have wiring for (the names of their `wiring/<brand>/` folders), `agent_roles` holds items of `AGENT_ROLES`, and `platforms` holds items of `PLATFORMS`, both constants of `baseline/content/route.py`. A missing or empty list allows every item.
- `filetypes`: a list of file patterns that the entry's work is recognized by, each relative to the folder the work is in. In a pattern, `**/` stands for any folders or none, `**` for any text, `*` for any text without a slash, and `?` for one character other than a slash. A pattern with a brace or a leading `./` never matches, so write each choice as a pattern of its own.

`routed_entries` keeps, per content-type, the entries that go to the wired brand and the machine's platform. `agent_roles` routes nothing in the baseline: the wiring that writes an entry reads it, to tell whether the main agent, the workers, or both get the entry.

## Procedures

`gather_procedures` of `baseline/contributions/procedures.py` reads every `.md` document of each loaded module's `procedures/` folder, in load order. Any other item there is a warning. The frontmatter states the fields of the form `procedure` of `lib/forms/procedure.py` but the body: `description`, optionally `started_by` (when missing, anyone starts the procedure; `connectors.md` gives its one value), and optionally `input` and a group `brand_keys`. The procedure's name is the file's name without `.md`; a `name` in the frontmatter that differs is a warning. A later module's procedure of the same name replaces the earlier one.

A text names a procedure as `{{PROCEDURE:<name>}}`. Each name that a text states and no loaded module brings is a warning: in the procedures, the handed pieces of the always-on text and loaded on demand, and the routed content.

## The contributions

After the hand phase, the baseline collects what modules handed under three forms of `lib/forms/` (`COLLECTED_FORMS` of `baseline/contributions/collect.py`), together with what it gathered:

| Contribution | Gathered by the baseline | Handed in the form |
|---|---|---|
| Procedures | The documents of `procedures/` | `procedure` |
| Content loaded on demand | The entries of each content-type declared `on_demand`, from the fields `description` and `body`. An entry without a body is a warning | `on_demand_piece` |
| Always-on text | None | `always_on_text` |

`lib/forms/forms.md` gives the shape of each form. A handed value that is not in its form is a wiring issue for that one value. A value handed under one of these forms after the hand phase is not collected, with a warning.

**The module that brought an item.** A handed item is the item of the module that handed it, or of the loaded module whose folder its `module_folder` names, when one module hands it for another. A `module_folder` that is no loaded module's folder is a wiring issue, and the item is left out. The module that brought an item is the module of its content steps, of its measured loads, and of the order below.

**A later module wins.** Procedures are collected by name, and pieces loaded on demand by content-type and name. A handed item replaces an earlier item of the same key and takes the last place, unless the earlier item's module loads later.

**The replaced items.** The baseline keeps each item that a later module replaces, so that a connector can list every definition of a name: the replaced entries of a content-type in `ContentType.replaced`, and the replaced procedures, pieces loaded on demand, and routed content in `replaced_procedures`, `replaced_on_demand`, and `replaced_content` of `Contributions`. A replaced item is wired nowhere.

**The always-on text.** The pieces are ordered by their `place`, a lower place first, pieces of one place in the order handed; each is trimmed, and an empty one is left out. The text is the pieces joined with `ALWAYS_ON_SEPARATOR` of `baseline/contributions/collect.py`.

## Content steps

A content step is a function on a text that a module states, with its stage, in the `CONTENT_STEPS` list of a connectors file (`connectors.md`):

```python
def fill_names(text, facts, issues):
    return text

CONTENT_STEPS = [("fill", fill_names)]
```

`baseline/content/steps.py` states the stages in `STAGES`, which run in a fixed order whatever the load order: amend, then fill, then remove markers (`STAGE_AMEND`, `STAGE_FILL`, `STAGE_REMOVE_MARKERS`). Inside one stage, steps run in load order. A step of an unknown stage is a warning and is left out. Each step works on what the step before it gave. A step that raises, or gives something other than a text, is a wiring issue, and the text goes on as it was.

The steps run once over every text, after the hand phase: each text inside the fields of every routed entry, the description and the body of each procedure and each handed piece loaded on demand, and each piece of the always-on text. Each document in an entry's field `documents` (`DOCUMENTS_FIELD` of `baseline/content/steps.py`), an object of documents by name, is a text of its own, named `<entry>--<document>` (`document_text_name`). The pieces that the baseline gathers for content loaded on demand come from the entries after their steps.

A step receives the facts of its text, a `TextFacts`:

| Field | What it is |
|---|---|
| `source` | How a wiring issue about the text names it |
| `module` | The module key of the module that brought the text |
| `settings` | The resolved settings of the module that brought the text, read-only |
| `text_type` | The content-type of an entry or a piece, `PROCEDURES_TEXT_TYPE` for a procedure, or `ALWAYS_ON_TEXT_TYPE` for a piece of the always-on text (both of `baseline/contributions/collect.py`) |
| `name` | The entry's name, `<entry>--<document>` for a document of an entry, or the procedure's `text_name` when it states one, else its name. For a piece of the always-on text, its content-type, or `ALWAYS_ON_TEXT_TYPE` when it states none |
| `context` | The session's facts of the wiring (`connectors.md`) |

A step reads the settings of the module that brought its text, and of no other module, as `facts.settings`. So a condition on a text follows the settings of that module, also for an item that another module handed for it with `module_folder`.
