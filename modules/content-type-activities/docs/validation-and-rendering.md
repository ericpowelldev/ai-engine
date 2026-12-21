# Validation and rendering of an activity

How the validator reads one activity document into entries, what a wiring writes of each entry, and what the script `predict` prints. The fields of an activity and of its entries are in `forms.md`.

## The validator

`utils/activities/validate.py` reads one document of `content/activities/` with the option `limits` of this module, as the profile's settings resolve it, and gives one entry for each valid rule and gotcha. Each problem it finds is a wiring issue of that document.

### What leaves the whole activity out

The activity gives no entry when:

- the file is no readable JSON object;
- `name` is missing, or differs from the file's name without `.json`;
- `always_on` is there and is not true or false;
- `load_when` is missing or empty on an activity that is not always on, or is there and is no text;
- `filetypes` is no list of texts, or a pattern can never match (it holds a brace or starts with `./`);
- `rules` or `gotchas` is there and is no list.

A `load_when` over the limit `load_when_chars` is a wiring issue, and the activity stays.

### What leaves one entry out

One entry is left out, and the other entries of the activity stay, when:

- its `name` is missing, or an earlier rule or gotcha of the same activity has it;
- a required text (`statement`, or `trap`, `cause`, and `do`) is missing or empty;
- `why` is there and is empty or no text;
- `parts` is no list, has more items than `max_parts`, or holds an item without a `label` and a `text`;
- a `prefer` or an `avoid` has no `type`, or its `lines` are no list of texts;
- `wiring` is no object, or one of its lists `agent_roles`, `agent_brands`, and `platforms` is no list of texts;
- `metadata` is no object, or its `confirmed` is no date written as year-month-day, or is earlier than its `date` when that one reads as such a date;
- a text, a part, an example, or the entry as a whole is over its limit.

The validator checks the form of `wiring`. Whether each item of its lists is a known role, brand, or platform is checked when the engine routes the entry, and an entry with an unknown item is left out there.

### What the limits count

Each limit is a whole number, under its group of the option `limits` (`activity`, `rule`, or `gotcha`). A limit that is missing, or no whole number, means none.

The group `activity` takes `load_when_chars`. The group `rule` takes `statement_chars`, `why_chars`, `max_parts`, `part_chars`, `example_lines`, `example_chars`, and `entry_chars`. The group `gotcha` takes `trap_chars`, `cause_chars`, `do_chars`, `example_lines`, `example_chars`, and `entry_chars`.

- `<field>_chars` counts the characters of that text: `statement`, `why`, `trap`, `cause`, `do`, or `load_when`.
- `part_chars` counts the `text` of one part, and `max_parts` the number of parts.
- `example_lines` counts the lines of one `prefer` or `avoid`, and `example_chars` their characters joined by line breaks.
- `entry_chars` counts every text that the entry delivers: its required and optional texts, the label and text of each part, and the lines of its examples, less the length of its name.

### What each entry carries

Each entry carries its own fields, its `kind` (`rule` or `gotcha`), and its activity's fields as `activity`: `name`, `load_when`, `filetypes`, and `always_on`. An entry of an always-on activity whose name is not `global` gains a `wiring` whose `agent_brands` is that name alone, so it goes only to the brand the activity is named for.

## The rendered entry

A wiring renders each entry as markdown, through `wiring/shared/render.py`:

```markdown
## germination-label-trays

Label every tray with the variety and the start date.
- Tray tags: Write on the tag before you sow.
Why: An unlabelled tray cannot be scored.

Prefer: a tag that reads "Bean, Cherokee Trail, 03-14"
```

- The heading is the entry's name.
- A rule gives its `statement`, then each part as `- <label>: <text>`, then its `why` after `Why:`.
- A gotcha gives three lines, `- Trap:`, `- Cause:`, and `- Do:`.
- A `prefer` and an `avoid` follow, each after `Prefer:` or `Avoid:`. An example of the type `text` is written as it stands, on the label's line; any other type is a code block in that type, on the lines after the label.
- `wiring` and `metadata` are never rendered.

The entries of one activity are rendered in name order, one after another.

## The predicted activities

When at least one activity loaded on demand has file patterns, the wiring writes the patterns of each such activity, in name order, into the wired folder at `<module key>/activity-patterns.json`, and hands a part for the orientation report, `predicted activities`, that runs the script `predict` on that file.

`predict` walks the folder it is given, in name order, skipping each folder whose name starts with a dot, up to the bound `MAX_FILES_WALKED` of `utils/activities/file_patterns.py`. It matches each file's path, relative to the folder, against the patterns, and prints the constant `LEAD_LINE` of `predict.py`, then one line per matching activity:

```text
- germination: matches tests/beans.md and 2 more
```

It prints nothing when no activity matches or a file cannot be read, and it always exits 0, so a session's start never fails on it.
