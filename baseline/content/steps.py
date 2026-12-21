"""Content steps: functions on a text, each stated by a module with its stage. The stages run in the fixed order amend, fill, remove markers, and inside a stage in the order the steps are given, which is the load order."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable, List, Mapping, Tuple

from baseline.content.entry import Entry, entry_source
from baseline.issues.issues import Issues

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class TextFacts:
    """What a step knows of the text it works on: the source that names the text in an issue, the module that brings it, its text type (a content-type or a contribution), its name, and the wiring's context, which the baseline passes on as it is. In a wiring, the context is the session's facts, so a step reads the resolved settings of the text's module with `facts.context.settings_of(facts.module)`."""

    source: str
    module: str
    text_type: str
    name: str
    context: Any = None


@dataclass(frozen=True)
class ContentStep:
    """One step with a known stage: the entry name of the module that states it, its stage, and its function `(text, facts, issues) -> text`."""

    module: str
    stage: str
    function: Callable[[str, TextFacts, Issues], str]


# CONSTANTS ---------------------------------------------------------------- #

STAGE_AMEND = "amend"
STAGE_FILL = "fill"
STAGE_REMOVE_MARKERS = "remove_markers"

STAGES = (STAGE_AMEND, STAGE_FILL, STAGE_REMOVE_MARKERS)

# HELPERS ---------------------------------------------------------------- #


def _step_name(step: ContentStep) -> str:
    """Name a step in an issue by its module, its stage, and its function."""
    return f"module {step.module} content step {getattr(step.function, '__name__', 'step')} ({step.stage})"


def _run_one(step: ContentStep, text: str, facts: TextFacts, issues: Issues) -> str:
    """Run one step, keeping the text as it was when the step fails or gives something other than a text."""
    try:
        result = step.function(text, facts, issues)
    except Exception as error:  # a step is a module's code, and any failure is reported
        issues.add(facts.source, f"{_step_name(step)} failed: {error!r}")
        return text
    if not isinstance(result, str):
        issues.add(facts.source, f"{_step_name(step)} gave no text, so the text stays as it was")
        return text
    return result


def map_texts(value: Any, change: Callable[[str], str]) -> Any:
    """Give a value with each text inside it, at any depth of lists and objects, replaced by what `change` gives."""
    if isinstance(value, str):
        return change(value)
    if isinstance(value, list):
        return [map_texts(item, change) for item in value]
    if isinstance(value, dict):
        return {key: map_texts(item, change) for key, item in value.items()}
    return value


# CORE - CONTENT STEPS ---------------------------------------------------------------- #


def order_steps(stated: Iterable[Tuple[str, str, Callable]], issues: Issues) -> List[ContentStep]:
    """Order the steps stated as (entry name, stage, function) in load order: by stage, then as given. A step of an unknown stage is an issue and is left out."""
    known: List[ContentStep] = []
    for module, stage, function in stated:
        if stage not in STAGES:
            issues.add(f"module {module}", f"content step {getattr(function, '__name__', 'step')} has the unknown stage {stage}")
            continue
        known.append(ContentStep(module, stage, function))
    return sorted(known, key=lambda step: STAGES.index(step.stage))


def run_steps(steps: Iterable[ContentStep], text: str, facts: TextFacts, issues: Issues) -> str:
    """Run the ordered steps on one text, each on what the one before gave, and give the final text."""
    for step in steps:
        text = _run_one(step, text, facts, issues)
    return text


def run_steps_on_fields(steps: List[ContentStep], fields: Any, facts: TextFacts, issues: Issues) -> Any:
    """Run the ordered steps on each text inside an entry's fields, and give the fields with the final texts."""
    return map_texts(fields, lambda text: run_steps(steps, text, facts, issues))


def run_steps_on_content(steps: List[ContentStep], content: Mapping[str, Iterable[Entry]], context: Any, issues: Issues) -> dict:
    """Give gathered content, as entries per content-type, with the ordered steps run on every text of every entry's fields."""
    prepared = {}
    for content_type, entries in content.items():
        prepared[content_type] = [
            Entry(
                entry.name,
                entry.module,
                run_steps_on_fields(
                    steps,
                    entry.fields,
                    TextFacts(entry_source(entry.module, content_type, entry.name), entry.module, content_type, entry.name, context),
                    issues,
                ),
            )
            for entry in entries
        ]
    return prepared
