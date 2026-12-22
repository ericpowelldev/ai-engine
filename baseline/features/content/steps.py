"""The content steps: functions on a text, run once over every text of a wiring. They run in three stages, amend, fill, and remove markers: in each, the baseline's own step comes first, and the steps that modules state for it follow in load order."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
import os
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence

from baseline.features.amendments.validate import AMENDMENTS_TYPE
from baseline.features.content.entry import Entry, entry_source
from baseline.features.issues.issues import Issues
from baseline.features.placeholders.markers import remove_markers
from baseline.features.placeholders.placeholders import fill_placeholders
from baseline.file_names import BASELINE_FOLDER_NAME
from lib.documents.item import DOCUMENTS_FIELD, SHARED_FIELD, SHARED_FOLDER, SKILLS_FIELD, part_name, shared_folder_of
from lib.documents.markers import map_texts

# CONSTANTS ---------------------------------------------------------------- #

# The stages in the order they run.
STAGE_AMEND = "amend"
STAGE_FILL = "fill"
STAGE_REMOVE_MARKERS = "remove_markers"
STAGES = (STAGE_AMEND, STAGE_FILL, STAGE_REMOVE_MARKERS)

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class TextFacts:
    """What a step knows of the text it works on: the source that names the text in an issue, the module key of the module that brings it, its content-type, its name, the absolute folder of its item or None, every skill of the wiring by name, the wiring's context, and a copy of the resolved settings of the module that brings the text, the only settings a step sees."""

    source: str
    module: str
    text_type: str
    name: str
    folder: Optional[str] = None
    skills: Mapping[str, Any] = field(default_factory=dict)
    context: Any = None
    settings: Dict[str, Any] = field(default_factory=dict)


# The function of a step, from a text, its facts, and the issues of the wiring to the new text.
StepFunction = Callable[[str, TextFacts, Issues], str]


@dataclass(frozen=True)
class ContentStep:
    """One step: the module key of the module that states it, its name, its function `(text, facts, issues) -> text`, and its stage, which is to fill when the module states none."""

    module: str
    name: str
    function: StepFunction
    stage: str = STAGE_FILL


@dataclass(frozen=True)
class StepRun:
    """The run of the steps in one wiring: the steps in order, where its issues go, and what the facts of its texts share, with the resolved settings of each loaded module by its module key."""

    steps: Sequence[ContentStep]
    issues: Issues
    settings: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    skills: Mapping[str, Any] = field(default_factory=dict)
    context: Any = None

    def facts(self, module: str, text_type: str, name: str, folder: Optional[str] = None) -> TextFacts:
        """Give the facts of one text, with settings of its own, so that a step that changes them changes no other text's."""
        source = entry_source(self.issues.module_source(module), text_type, name)
        return TextFacts(source, module, text_type, name, folder, self.skills, self.context, copy.deepcopy(dict(self.settings.get(module, {}))))

    def on_text(self, text: str, facts: TextFacts) -> str:
        """Run the steps on one text, each on what the one before gave."""
        for step in self.steps:
            text = self._run_one(step, text, facts)
        return text

    def on_fields(self, fields: Mapping[str, Any], facts: TextFacts) -> dict:
        """Run the steps on each text of an item's fields under the item's name, but on each of its documents and of its skills under that part's own name, a skill's files sitting in a folder of its own, and on each document that it shares under the name of the folder of these."""
        stepped = {}
        for key, value in fields.items():
            if key == DOCUMENTS_FIELD and isinstance(value, dict):
                stepped[key] = {name: self.on_text(text, self._part_facts(facts, name, facts.folder)) for name, text in value.items()}
            elif key == SHARED_FIELD and isinstance(value, dict):
                shared_folder = shared_folder_of(facts.folder) if facts.folder else None
                stepped[key] = {name: self.on_text(text, self.facts(facts.module, facts.text_type, part_name(SHARED_FOLDER, name), shared_folder)) for name, text in value.items()}
            elif key == SKILLS_FIELD and isinstance(value, dict):
                stepped[key] = {name: self._on_skill(skill, name, facts) for name, skill in value.items()}
            else:
                stepped[key] = map_texts(value, lambda text: self.on_text(text, facts))
        return stepped

    def _on_skill(self, skill: Any, name: str, facts: TextFacts) -> Any:
        """Run the steps on a skill of an item: on its fields under its own name, or on the item's when it is no object."""
        if not isinstance(skill, dict):
            return map_texts(skill, lambda text: self.on_text(text, facts))
        return self.on_fields(skill, self._part_facts(facts, name, self._skill_folder(facts, name)))

    def on_content(self, content: Mapping[str, Iterable[Entry]]) -> Dict[str, List[Entry]]:
        """Give gathered content, as entries by content-type, with the steps run on every text of every entry but the amendments, whose texts pass the steps in the texts they change."""
        return {name: list(entries) if name == AMENDMENTS_TYPE else [self._on_entry(name, entry) for entry in entries] for name, entries in content.items()}

    def _on_entry(self, content_type: str, entry: Entry) -> Entry:
        """Give an entry with the steps run on every text of its fields."""
        facts = self.facts(entry.module, content_type, entry.name, entry.folder)
        return Entry(entry.name, entry.module, self.on_fields(entry.fields, facts), entry.folder)

    def _part_facts(self, facts: TextFacts, part: str, folder: Optional[str]) -> TextFacts:
        """Give the facts of a document or a skill of an item."""
        return self.facts(facts.module, facts.text_type, part_name(facts.name, part), folder)

    def _skill_folder(self, facts: TextFacts, name: str) -> Optional[str]:
        """Give the folder of a skill inside an item, or None when the item has no folder."""
        return os.path.join(facts.folder, SKILLS_FIELD, name) if facts.folder else None

    def _run_one(self, step: ContentStep, text: str, facts: TextFacts) -> str:
        """Run one step. One that fails or gives no text is an issue, and the text stays as it was."""
        label = f"{self.issues.module_source(step.module)} content step {step.name}"
        try:
            result = step.function(text, facts, self.issues)
        except (Exception, SystemExit) as error:  # a step is a module's code, and any failure is reported
            self.issues.add(facts.source, f"{label} failed: {error!r}")
            return text
        if not isinstance(result, str):
            self.issues.add(facts.source, f"{label} gave no text, so the text stays as it was")
            return text
        return result


# CORE - CONTENT STEPS ---------------------------------------------------------------- #


def ordered_steps(amend_text: StepFunction, stated: Iterable[ContentStep]) -> List[ContentStep]:
    """Give every step of a wiring in its order: by stage, in each the baseline's own step and then the ones that modules state, as given."""
    own = {STAGE_AMEND: amend_text, STAGE_FILL: fill_placeholders, STAGE_REMOVE_MARKERS: remove_markers}
    steps = [*(ContentStep(BASELINE_FOLDER_NAME, function.__name__, function, stage) for stage, function in own.items()), *stated]
    return sorted(steps, key=lambda step: STAGES.index(step.stage))
