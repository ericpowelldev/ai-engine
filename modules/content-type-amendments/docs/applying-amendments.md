# Applying amendments

Amendments apply at wiring time, in the amend stage of the content steps, so the agent reads one finished text. Every amendment of a target applies, in load order, to each text of that name. For each part, the actions apply in load order, starting from the part's own text: `replaces` sets the text, `removes` empties it, and `adds` appends to it. The part's own text is the text of its first marked stretch, and the final text is written into every stretch of that name.

An amendment whose target no loaded module brings is passed over silently. When no loaded module handles the content-type `amendments`, no amendment is gathered and nothing is reported. So a module that brings amendments never needs another module to load.

The amend step reports a part that a target does not mark as a wiring issue, once per amending module, and nothing is applied to it. A text that has no marker at all is not judged, because another text of the same name, such as a procedure's description beside its body, may carry them.
