# Forms

## A marked part

A text marks a part that a later text may change with `<!-- amendable: <part> -->` and `<!-- /amendable -->`, each alone on its line. A marker inside a code fence is literal text. The markers stay in the text until a content step of the stage that removes markers takes them out.

## Where an amendment sits

The content-type sits at `content/amendments/` of any module. Each markdown file there amends one target, the name of a text as the content steps see it:

| Text | Its name |
|---|---|
| A procedure | The procedure's `text_name` when it states one, else the procedure's name |
| A piece of content loaded on demand, or an entry of a content-type | Its name |
| A document of an entry, a text in the entry's field `documents` | `<entry>--<document>` |
| A piece of the always-on text | Its content-type |

`content/amendments/<target>.md` amends the text named `<target>`. A folder `content/amendments/<group>/` holds files that each amend the text named `<group>--<file>`, the file's name without `.md`. For example, `content/amendments/swap-day/start.md` amends the text named `swap-day--start`, the document `start.md` of the flow `swap-day`.

## The file

A file is a title, if any, then one section for each part it changes. Each section opens with the heading `## <part> (<action>)`, and its text runs to the next such heading:

```markdown
# Amendments to seed-label-print

## Checks (adds)

Then make the table sign for the swap.
```

The action is one of:

- `adds`: the section's text follows the part's text.
- `removes`: the part becomes empty. The section has no text.
- `replaces`: the section's text stands in place of the part's text.

A line that starts with `## ` always opens a section, so a heading inside a section's text starts with `###` or more. Each file is one entry named by its absolute path, so the amendments of different modules never replace one another.

The validator reports, and leaves out, a file that is not markdown or cannot be read, text before the first section that is not a title line, a heading that does not read `## <part> (adds|removes|replaces)`, a file with no section, a section of `adds` or `replaces` with no text, and a section of `removes` with text. In a folder, an item that is not a markdown file is a wiring issue, and the other files stay.
