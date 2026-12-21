"""Content steps: functions on a text, each stated by a module with its stage. The stages run in the fixed order amend, fill, remove markers, and inside a stage in the order the steps are given, which is the load order. A text of an entry is named by the entry, and a text of the entry's field `documents` by the entry and the document."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Dict, Iterable, List, Mapping, Tuple

from baseline.content.entry import Entry, entry_source
from baseline.issues.issues import Issues
from lib.documents.markers import map_texts

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class TextFacts:
    """What a step knows of the text it works on: the source that names the text in an issue, the module key of the module that brings it, its text type (a content-type or a contribution), its name, the wiring's context, which the baseline passes on as it is, and a copy of the resolved settings of the module that brings the text, the only settings a step sees."""

    source: str
    module: str
    text_type: str
    name: str
    context: Any = None
    settings: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ContentStep:
    """One step with a known stage: the module key of the module that states it, its stage, and its function `(text, facts, issues) -> text`."""

    module: str
    stage: str
    function: Callable[[str, TextFacts, Issues], str]


# The resolved settings of each loaded module by its module key, from which each text's facts take the settings of its own module.
ModuleSettings = Mapping[str, Mapping[str, Any]]


# CONSTANTS ---------------------------------------------------------------- #

STAGE_AMEND = "amend"
STAGE_FILL = "fill"
STAGE_REMOVE_MARKERS = "remove_markers"

STAGES = (STAGE_AMEND, STAGE_FILL, STAGE_REMOVE_MARKERS)

# The field of an entry that holds its documents: an object from a document's name to its text. The content steps name each of those texts by the entry's name and the document's, so that one document can be amended alone.
DOCUMENTS_FIELD = "documents"

# Joins an entry's name and a document's name into the name of the document's text, and a flow's name and a guide's into the guide's name.
DOCUMENT_NAME_SEPARATOR = "--"
DOCUMENT_TEXT_NAME = "{entry}" + DOCUMENT_NAME_SEPARATOR + "{document}"

# HELPERS ---------------------------------------------------------------- #


def _step_name(step: ContentStep, issues: Issues) -> str:
    """Name a step in an issue by its module, its stage, and its function."""
    return f"{issues.module_source(step.module)} content step {getattr(step.function, '__name__', 'step')} ({step.stage})"


def _run_one(step: ContentStep, text: str, facts: TextFacts, issues: Issues) -> str:
    """Run one step, keeping the text as it was when the step fails or gives something other than a text."""
    try:
        result = step.function(text, facts, issues)
    except Exception as error:  # a step is a module's code, and any failure is reported
        issues.add(facts.source, f"{_step_name(step, issues)} failed: {error!r}")
        return text
    if not isinstance(result, str):
        issues.add(facts.source, f"{_step_name(step, issues)} gave no text, so the text stays as it was")
        return text
    return result


def document_text_name(entry: str, document: str) -> str:
    """Give the name that the content steps know a document of an entry by: the entry's name and the document's, joined by two hyphens."""
    return DOCUMENT_TEXT_NAME.format(entry=entry, document=document)


def settings_by_module(modules: Iterable[Any]) -> Dict[str, Mapping[str, Any]]:
    """Give the resolved settings of each loaded module by its module key."""
    return {module.key: module.settings for module in modules}


def text_facts(source: str, module: str, text_type: str, name: str, context: Any, settings: ModuleSettings) -> TextFacts:
    """Give the facts of one text with a copy of the resolved settings of the module that brings it, so that a step that changes them changes no other text's."""
    return TextFacts(source, module, text_type, name, context, copy.deepcopy(dict(settings.get(module, {}))))


# CORE - CONTENT STEPS ---------------------------------------------------------------- #


def order_steps(stated: Iterable[Tuple[str, str, Callable]], issues: Issues) -> List[ContentStep]:
    """Order the steps stated as (module key, stage, function) in load order: by stage, then as given. A step of an unknown stage is an issue and is left out."""
    known: List[ContentStep] = []
    for module, stage, function in stated:
        if stage not in STAGES:
            issues.add(issues.module_source(module), f"content step {getattr(function, '__name__', 'step')} has the unknown stage {stage}")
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


def run_steps_on_entry_fields(steps: List[ContentStep], fields: Any, facts: TextFacts, issues: Issues) -> Any:
    """Run the ordered steps on each text of an entry's fields under the entry's name, and on each text of a document of its field `documents` under the document's text name."""
    documents = fields.get(DOCUMENTS_FIELD) if isinstance(fields, dict) else None
    if not isinstance(documents, dict):
        return run_steps_on_fields(steps, fields, facts, issues)
    others = {key: value for key, value in fields.items() if key != DOCUMENTS_FIELD}
    stepped = run_steps_on_fields(steps, others, facts, issues)
    stepped[DOCUMENTS_FIELD] = {
        document: run_steps_on_fields(steps, text, replace(facts, name=document_text_name(facts.name, document)), issues)
        for document, text in documents.items()
    }
    return stepped


def run_steps_on_content(steps: List[ContentStep], content: Mapping[str, Iterable[Entry]], context: Any, settings: ModuleSettings, issues: Issues) -> dict:
    """Give gathered content, as entries per content-type, with the ordered steps run on every text of every entry's fields, each text seeing the settings of its own module, a text of the field `documents` named by its document."""
    prepared = {}
    for content_type, entries in content.items():
        prepared[content_type] = [
            Entry(
                entry.name,
                entry.module,
                run_steps_on_entry_fields(
                    steps,
                    entry.fields,
                    text_facts(entry_source(issues.module_source(entry.module), content_type, entry.name), entry.module, content_type, entry.name, context, settings),
                    issues,
                ),
            )
            for entry in entries
        ]
    return prepared
