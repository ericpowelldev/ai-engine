# Handing instructions

Only the documents of the last loaded module that brings any instructions are handed. Each of its documents' bodies becomes a piece of the always-on text of the content-type `instructions`, at the place that the option `place` sets, in load order. The documents of every earlier module are not handed. An option `place` that is no whole number takes its default, with a wiring issue. The always-on text is read at every start of a session, a compaction included, so no other text is handed for a compaction.

A module that adds to the instructions brings no document of its own: it amends a part that the instructions mark as amendable, with the file `content/amendments/instructions.md`, since a piece of the always-on text is amended by its content-type.
