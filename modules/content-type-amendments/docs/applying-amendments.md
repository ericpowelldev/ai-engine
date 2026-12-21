# Applying amendments

Every amendment of a target applies, in load order, to each text of that name. For each part, the final text is the text of the last `replaces`, or the part's own text when there is none, followed by the text of every `adds`, and it is empty when the last `removes` comes after every `adds`. The part's own text is the text of its first marked stretch, and the final text is written into every stretch of that name.

Each of these is a wiring issue, once per amending module:

- a target that no loaded module brings a text of that name for;
- a part that no text of the target marks.
