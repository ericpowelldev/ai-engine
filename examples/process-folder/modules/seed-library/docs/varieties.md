# Varieties

`varieties` is a content-type of this module. Each document in `content/varieties/` teaches the saving and storing of seed of one variety, and its file name is the variety's name.

A document is markdown with a frontmatter `description`, which says when the document applies, and a body. The module hands each document as a skill that only the agent starts: a session sees the descriptions and loads a body when the work needs it.

The validator `features/varieties/validate.py` refuses a document with no description or no body.

A profile states the soft cap on a description as `description` under `limits.varieties`, and without it the general one of the section applies. The description is judged where the skill is measured as written: one over its cap is a wiring issue, and the document stays.
