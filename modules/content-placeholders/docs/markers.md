# Markers

The content step that removes markers runs after the amendments and acts on two kinds of marker:

- A `when` stretch, from `<!-- when: <option>=<value> -->` to `<!-- /when -->`, is kept when that option of the text's own module, as the profile's settings resolve it over the module's defaults, has that value, and dropped with its markers otherwise. An option given as anything but a text is compared in its JSON form. The text's own module is the module that brought the text (for a handed piece, the module named by its `brought_by`, else the module that handed it), so a condition never reads the options of another module.
- An `amendable` part, from `<!-- amendable: <name> -->` to `<!-- /amendable -->`, loses its markers and keeps its text. Amendments change these parts in the stage before.

A `when` stretch may hold an `amendable` part, and no other marker sits inside another.

A marker inside a code fence is literal text. A text whose markers are broken stays as written, with a wiring issue that names the text.
