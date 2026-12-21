# content-type-amendments

The module of the content-type `amendments`: markdown files that change the marked parts of a text that another module brings, without copying that text. It applies them as a content step of the amend stage, for every brand. For a brand that keeps a compaction text, its wiring hands that text as a piece of the always-on text that amendments may change too.

- `module.json` declares the module, its content-type, and its options.
- `utils/` holds the code of the module's validator.
- `wiring/shared/` holds the wiring for every brand: the content step and its connectors.
- `wiring/<brand>/`, for each brand that has one, holds that brand's wiring: its compaction text. Its `README.md` documents that wiring for the brand.
- `docs/` explains how amendments are applied, one document per topic.
- `audit/` holds the questions that an audit asks of every module with amendments.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

| Option | What it sets |
|---|---|
| `limits` | A group with one limit, `part_chars`: the most characters the text of one section may have. The validator checks it, and a section over it is a wiring issue and is not applied, the other sections of its file staying. Without a whole number, there is no limit |
| `compaction_place` | The place of the compaction text in the always-on text, a whole number, a lower place coming first |

## Forms handed and read

### A marked part

A text marks a part that a later text may change with `<!-- amendable: <part> -->` and `<!-- /amendable -->`, each alone on its line. A marker inside a code fence is literal text. The markers stay in the text until a content step of the stage that removes markers takes them out.

### Where an amendment sits

The content-type sits at `content/amendments/` of any module. Each markdown file there amends one target, the name of a text as the content steps see it:

| Text | Its name |
|---|---|
| A procedure | The procedure's name |
| A piece of content loaded on demand, or an entry of a content-type | Its name |
| A piece of the always-on text | Its content-type |

`content/amendments/<target>.md` amends the text named `<target>`. A folder `content/amendments/<group>/` holds files that each amend the text named `<group>:<file>`, for texts that a module names in a group that way.

### The file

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

### The compaction text

The compaction text says what an agent keeps when it compacts a session. A brand's wiring of this module hands it as a piece of the always-on text of the content-type `compaction`, under the heading that brand reads it by. The text is the amendable part `Compaction`, so the file `content/amendments/compaction.md` of any module changes it with sections of `## Compaction (<action>)`.
