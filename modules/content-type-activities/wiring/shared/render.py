"""Renders an entry of an activity as markdown: a heading with its name, then what it says, then its examples."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List, Sequence

from baseline.content.entry import Entry

# CONSTANTS ---------------------------------------------------------------- #

ENTRY_HEADING = "##"
TEXT_EXAMPLE_TYPE = "text"
KIND_RULE = "rule"

# The examples of an entry, by field, with the label each is shown under.
EXAMPLE_LABELS = (("prefer", "Prefer"), ("avoid", "Avoid"))

# HELPERS ---------------------------------------------------------------- #


def _example(label: str, example: dict) -> str:
    """Render a `prefer` or an `avoid`: a `text` example as plain text exactly as written, any other type as a fenced code block in that type."""
    lines = "\n".join(example["lines"])
    if example["type"] == TEXT_EXAMPLE_TYPE:
        return f"{label}: {lines}"
    return f"{label}:\n```{example['type']}\n{lines}\n```"


def _rule_lines(fields: dict) -> List[str]:
    """Render what a rule says: its statement, its parts, and its why."""
    lines = [fields["statement"]]
    lines += [f"- {part['label']}: {part['text']}" for part in fields.get("parts", [])]
    if "why" in fields:
        lines.append(f"Why: {fields['why']}")
    return lines


def _gotcha_lines(fields: dict) -> List[str]:
    """Render what a gotcha says: its trap, its cause, and what to do."""
    return [f"- Trap: {fields['trap']}", f"- Cause: {fields['cause']}", f"- Do: {fields['do']}"]


def _says(fields: dict) -> str:
    """Render the part of an entry that says what it says, by its kind."""
    return "\n".join(_rule_lines(fields) if fields["kind"] == KIND_RULE else _gotcha_lines(fields))


# CORE - RENDERING ---------------------------------------------------------------- #


def render_entry(entry: Entry) -> str:
    """Render one entry: its heading, what it says, then its `prefer` and `avoid`. Its `wiring` and `metadata` are never rendered."""
    fields = entry.fields
    blocks = [f"{ENTRY_HEADING} {entry.name}", _says(fields)]
    blocks += [_example(label, fields[key]) for key, label in EXAMPLE_LABELS if key in fields]
    return "\n\n".join(blocks)


def render_entries(entries: Sequence[Entry]) -> str:
    """Render entries one after another, in the order given."""
    return "\n\n".join(render_entry(entry) for entry in entries)
