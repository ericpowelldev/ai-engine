# Forms

## A guide

The content-type sits at `content/guides/` of any module. Each item there is a guide file `<guide>.md`, or a guide folder `<folder>/`. A guide is named by its file's name without `.md`, and a guide of a later module replaces the guide of the same name of an earlier one.

A guide opens with a frontmatter between two lines of `---`, then its body:

```markdown
---
description: Print the labels for a batch of packets. Use by name before a swap.
input: the batch name
trigger: by_name
---

# Seed label print

Count the packets first, then print one label for each.
```

A guide has the guide form (`lib/docs/guide-form.md`), with one more key:

| Key | Required | Meaning |
|---|---|---|
| `filetypes` | No | A list of file patterns that the guide's work is recognized by |

## A guide folder

In a guide folder, a markdown document with a frontmatter is a guide, and one without is a background document that every guide of the folder carries. A guide points to a background document by its file's name, in backticks or as a link target. Any other item of the folder is a wiring issue and is left out, and a folder with no guide is a wiring issue.

## What a wiring makes of a guide

Only a guide that goes to the main session is used: one whose `agent_roles` is empty or names `main`.

What each trigger hands is in `lib/docs/guide-form.md`. Here, a guide with the trigger `auto` is a piece of the content-type `guides`, and it carries the guide's file patterns too.

Each procedure and piece is handed as brought by the module of the guide, so a later module wins by that module's place in the load order, and its measured loads count to that module.

Each background document is written into the wired folder at `documents/<module key>/<folder>/<file>`, where `<module key>` is the key of the module that brings the guide folder. Each pointer to a background document, in a guide or in another background document of the folder, becomes the absolute path of that copy, and the anchor of a link stays. The documents are written after the content steps, so their placeholders and amendable parts are handled like those of the guides.
