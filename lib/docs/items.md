# An item that is a folder

The engine's `docs/content.md` gives the form of an item that is a folder and the fields of a skill. `read_item(folder, apart)` of `lib/documents/item.py` reads such an item. A markdown file in a deeper folder, or another file outside `scripts/`, is a problem and is left out. The folders named in `apart` are left for the content-type's validator to read, such as `skills/` for an item with skills of its own.

## Shared documents

`read_shared(folder)` reads the documents of a folder `~shared` beside the items of a content-type. The engine's `docs/content.md`, *Documents that skills share*, gives its form. A content-type whose items share documents does three things:

- Its validator gives the texts in the field `shared_documents` (`SHARED_FIELD` of `lib/documents/item.py`) of each entry, and no entry for the folder itself.
- Its content step calls `point_to_copies`, and its write connector calls `write_copies` (below).

The content steps then run on each shared document under the name `~shared--<document>`, and `{{FILE:~shared/<document>.md}}` finds it.

## A skill

`skill_fields(item)` of `lib/documents/skill_item.py` reads the frontmatter of a skill. `read_skill(folder)` reads a skill's folder whole, and `handed_skill(name, fields, module_folder, folder, content_type)` builds the handed skill from its fields, with an optional `text_name` and `kind` (`../forms/forms.md`, *A skill*). Both serve a skill of its own and a skill inside another item.

## The copies of background documents

A wiring writes each background document, after the content steps, to `engine/documents/<module name>/<content-type>/<item>/<document>.md` of the wired folder, and that of a skill inside an item to `skills/<skill>/<document>.md` below the item. A shared document goes to `engine/documents/<module name>/<content-type>/~shared/<document>.md`, once, and only when a text of the session points to it, or another shared document that is written. `lib/documents/copies.py` does it for a content-type:

- `write_copies(context, content_type, load_of)`, in a write connector, writes the copies. `load_of` receives each copy as a `DocumentCopy`, whose `added_chars` is how many characters the amendments added to its text.
- `point_to_copies(text, folder, context, content_type)`, in a content step, turns each pointer to a document into the path of its copy.

| In a text | Becomes the path of the copy |
|---|---|
| A document's name in backticks, or as a link target, whose anchor stays | In a text of the document's own item. In a skill inside an item, a document of the skill comes before one of the item. In a shared document, the name of another one |
| The path of the source, as `{{FILE:<document>.md}}` and `{{FILE:~shared/<document>.md}}` give it | In every text |

The step runs after the amendments and the placeholders, so a pointer in an amendment is rewritten too.
