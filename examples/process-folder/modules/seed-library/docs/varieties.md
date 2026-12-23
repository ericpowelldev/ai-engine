# Varieties

`varieties` is a content-type of this module. Each document in `content/varieties/` teaches the saving and storing of seed of one variety, and its file name is the variety's name.

A document is markdown with a frontmatter `description`, which says when the document applies, and a body. The module hands each document as a skill that only the agent starts: a session sees the descriptions and loads a body when the work needs it.

The validator `features/varieties/validate.py` refuses a document with no description or no body. A description over the soft cap `description_chars` under `limits.varieties` is a wiring issue, and the document stays. A cap that is set to anything but a whole number is a wiring issue too, and no description is measured against it.
