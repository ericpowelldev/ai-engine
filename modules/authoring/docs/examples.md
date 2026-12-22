# Examples

An example item shows the form of a content-type, and is marked with `example: true` so that it can be found and removed: in the frontmatter of a markdown document or of an item's `README.md`, or in a JSON object, which is a whole document or an entry in a list directly in the object of a document.

The script `examples` of the skill `create-profile` searches the folders given with `--module`, else the loaded modules that the places file of the session's wired folder names, leaving out each module inside the engine's root. A module is shown by its module key.

`list` prints `Example: <module>: <file>` for a whole document, and `Example: <module>: <file>: <entry>` for an entry of a list, where the entry is its `name`, else its `term`, else its position. `remove` deletes each example document, with its whole item folder when the mark is in the item's `README.md`, and writes a JSON document with example entries whole again without them. It prints `Removed:` with the same labels, and a second `remove` changes nothing. With no example, both print `No examples.` A JSON document that does not parse is left alone.
