"""Collect the texts of a session, the skills and the pieces of the always-on text, from what the modules hand and from the entries loaded on demand, and run the content steps on each once."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Any, Callable, Collection, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from baseline.features.content.entry import Entry, entry_source
from baseline.features.content.steps import StepRun
from baseline.features.issues.issues import Issues
from lib.documents.routing import FILETYPES_KEY
from lib.forms.always_on_text import ALWAYS_ON_TEXT, always_on_text_problem
from lib.forms.handed import FOLDER_FIELD, MODULE_FOLDER_FIELD
from lib.forms.skill import BRAND_KEYS_FIELD, CONTENT_TYPE_FIELD, DEFAULT_CONTENT_TYPE, INPUT_FIELD, KIND_FIELD, SKILL, TEXT_NAME_FIELD, TRIGGERED_BY_ANY, TRIGGERED_BY_FIELD, skill_problem
from lib.names.names import is_valid_path_name, path_key

# TYPES ---------------------------------------------------------------- #

# A value handed under a name, with the module key of the module that handed it.
HandedValue = Tuple[Any, str]


@dataclass(frozen=True)
class AlwaysOnPiece:
    """One piece of the always-on text: the module key of the module that brings it, the text, its place, a lower place coming first, and its content-type or None."""

    module: str
    text: str
    place: int
    content_type: Optional[str] = None


@dataclass(frozen=True)
class Skill:
    """One skill, a text that an agent loads by its name: the module key of the module that brings it, its content-type, who starts it, its input or None, the file patterns that its work is recognized by, its groups of keys per brand, each read only by that brand's wiring, the name its content steps know its texts by or None for its own, the absolute folder of its item or None, the kind of its body that its content-type chose, empty when it states none, and how many characters the amendments added to its text."""

    name: str
    module: str
    description: str
    body: str
    triggered_by: str = TRIGGERED_BY_ANY
    content_type: str = DEFAULT_CONTENT_TYPE
    input: Optional[str] = None
    filetypes: Tuple[str, ...] = ()
    brand_keys: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    text_name: Optional[str] = None
    folder: Optional[str] = None
    kind: str = ""
    added_chars: int = 0


@dataclass(frozen=True)
class SessionTexts:
    """What the write phase receives, each text after the content steps: the skills by name, the pieces of the always-on text in its order, the routed content by content-type, and how many characters the amendments added to each text that they changed, by the name that the content steps know it by. The skills and the content that a later module replaced come as they were before the steps, for a connector that lists every definition of a name."""

    skills: Mapping[str, Skill]
    always_on_pieces: Tuple[AlwaysOnPiece, ...]
    content: Mapping[str, Tuple[Entry, ...]]
    replaced_skills: Tuple[Skill, ...] = ()
    replaced_content: Mapping[str, Tuple[Entry, ...]] = field(default_factory=lambda: MappingProxyType({}))
    added_chars: Mapping[str, int] = field(default_factory=lambda: MappingProxyType({}))

    @property
    def always_on(self) -> str:
        """Give the always-on text: its pieces with an empty line between."""
        return ALWAYS_ON_SEPARATOR.join(piece.text for piece in self.always_on_pieces)


# CONSTANTS ---------------------------------------------------------------- #

ALWAYS_ON_TEXT_TYPE = "always_on"
ALWAYS_ON_SEPARATOR = "\n\n"

# The names of the handed forms that the baseline collects after the hand phase.
COLLECTED_FORMS = (SKILL, ALWAYS_ON_TEXT)

# HELPERS ---------------------------------------------------------------- #


def _always_on_piece_of(value: dict, module: str) -> AlwaysOnPiece:
    """Build a piece of the always-on text of a module from a value in its form."""
    return AlwaysOnPiece(module, value["text"], value["place"], value.get(CONTENT_TYPE_FIELD))


def _skill_of(value: dict, module: str) -> Skill:
    """Build a skill of a module from a value in its form, with a copy of its groups of keys per brand."""
    return Skill(
        name=value["name"],
        module=module,
        description=value["description"],
        body=value["body"],
        triggered_by=value.get(TRIGGERED_BY_FIELD, TRIGGERED_BY_ANY),
        content_type=value.get(CONTENT_TYPE_FIELD, DEFAULT_CONTENT_TYPE),
        input=value.get(INPUT_FIELD),
        filetypes=tuple(value.get(FILETYPES_KEY, ())),
        brand_keys=copy.deepcopy(value.get(BRAND_KEYS_FIELD, {})),
        text_name=value.get(TEXT_NAME_FIELD),
        folder=value.get(FOLDER_FIELD),
        kind=value.get(KIND_FIELD, ""),
    )


def _text_of(entry: Entry, field_name: str) -> str:
    """Give the text of a field of an entry, empty when it holds none."""
    value = entry.fields.get(field_name)
    return value if isinstance(value, str) else ""


def _read_handed(name: str, handed: Iterable[HandedValue], problem_of: Callable[[Any], Optional[str]], build: Callable[[dict, str], Any], loaded: Collection[str], issues: Issues) -> list:
    """Build an item from each value handed under one form's name, for the module that brought it: the loaded module whose folder its `module_folder` gives, else the module that handed it. A wrong value, or a `module_folder` of no loaded module, is an issue and is left out."""
    items = []
    for value, module in handed:
        problem = problem_of(value)
        bringer = module
        if problem is None and MODULE_FOLDER_FIELD in value:
            bringer = path_key(value[MODULE_FOLDER_FIELD])
            if bringer not in loaded:
                problem = f"its {MODULE_FOLDER_FIELD} {value[MODULE_FOLDER_FIELD]} is the folder of no loaded module"
        if problem is None:
            items.append(build(value, bringer))
        else:
            issues.add(issues.module_source(module), f"a handed {name} is not used: {problem}")
    return items


# CORE - ENTRIES ON DEMAND ---------------------------------------------------------------- #


def on_demand_skills(on_demand_types: Iterable[str], content: Mapping[str, Sequence[Entry]], issues: Issues) -> List[Tuple[Skill, int]]:
    """Give a skill for each routed entry of the content-types loaded on demand, type by type in load order, each with the position of its entry among those of its type. An entry whose name no skill can have, or without a body, is an issue and gives none."""
    found: List[Tuple[Skill, int]] = []
    for content_type in on_demand_types:
        for position, entry in enumerate(content.get(content_type, ())):
            body = entry.fields.get("body")
            problem = None
            if not is_valid_path_name(entry.name):
                problem = "has a name that no skill can have"
            elif not isinstance(body, str) or not body.strip():
                problem = "has no body"
            if problem:
                issues.add(entry_source(issues.module_source(entry.module), content_type, entry.name), f"{problem}, so it is not loaded on demand")
                continue
            skill = Skill(entry.name, entry.module, _text_of(entry, "description"), body, content_type=content_type, filetypes=tuple(entry.filetypes), folder=entry.folder)
            found.append((skill, position))
    return found


# CORE - COLLECTING ---------------------------------------------------------------- #


def read_skills(handed: Iterable[HandedValue], loaded: Collection[str], issues: Issues) -> List[Skill]:
    """Read the values handed as skills, in the order handed."""
    return _read_handed(SKILL, handed, skill_problem, _skill_of, loaded, issues)


def read_always_on_pieces(handed: Iterable[HandedValue], loaded: Collection[str], issues: Issues) -> List[AlwaysOnPiece]:
    """Read the values handed as pieces of the always-on text, in the order handed."""
    return _read_handed(ALWAYS_ON_TEXT, handed, always_on_text_problem, _always_on_piece_of, loaded, issues)


def _text_name_of(skill: Skill) -> str:
    """Give the name that the content steps know a skill's texts by."""
    return skill.text_name or skill.name


def collect_skills(skills: Iterable[Skill], load_order: Sequence[str], issues: Issues) -> Tuple[Dict[str, Skill], List[Skill]]:
    """Give one skill per name, whatever its content-type, the one of the later module winning, and of one module the last handed, with the skills replaced. Two skills of one name from one module, of two content-types, or with two text names are an issue too, since neither is meant to replace the other."""
    position = {module: index for index, module in enumerate(load_order)}
    kept: Dict[str, Skill] = {}
    replaced: List[Skill] = []
    for skill in skills:
        earlier = kept.get(skill.name)
        if earlier is None:
            kept[skill.name] = skill
            continue
        lost, won = (skill, earlier) if position[earlier.module] > position[skill.module] else (earlier, skill)
        kept[skill.name] = won
        replaced.append(lost)
        if lost.module == won.module or lost.content_type != won.content_type or _text_name_of(lost) != _text_name_of(won):
            winner = entry_source(issues.module_source(won.module), won.content_type, won.name)
            issues.add(entry_source(issues.module_source(lost.module), lost.content_type, lost.name), f"has the name of the skill of {winner}, which is used in its place")
    return kept, replaced


def ordered_always_on(pieces: Iterable[AlwaysOnPiece]) -> List[AlwaysOnPiece]:
    """Give the pieces in the order of the always-on text: by place, pieces of one place in the order given, each trimmed, an empty one left out."""
    ordered = sorted(pieces, key=lambda piece: piece.place)
    return [replace(piece, text=piece.text.strip()) for piece in ordered if piece.text.strip()]


# CORE - PREPARING ---------------------------------------------------------------- #


def prepare_skill(skill: Skill, run: StepRun) -> Skill:
    """Give a skill with the content steps run on its description and its body, named by its text name when it states one, else by its name."""
    facts = run.facts(skill.module, skill.content_type, _text_name_of(skill), skill.folder)
    return replace(skill, description=run.on_text(skill.description, facts), body=run.on_text(skill.body, facts))


def with_entry_texts(skill: Skill, entry: Entry) -> Skill:
    """Give the skill of an entry with the texts of that entry, the content steps already run on them."""
    return replace(skill, description=_text_of(entry, "description"), body=_text_of(entry, "body"))


def with_added_chars(skill: Skill, added_chars: Mapping[str, int]) -> Skill:
    """Give a skill with how many characters the amendments added to its text, from the numbers by text name."""
    return replace(skill, added_chars=added_chars.get(_text_name_of(skill), 0))


def prepare_always_on(piece: AlwaysOnPiece, run: StepRun) -> AlwaysOnPiece:
    """Give a piece of the always-on text with the content steps run on it, named by its content-type, or `always_on` when it states none."""
    facts = run.facts(piece.module, ALWAYS_ON_TEXT_TYPE, piece.content_type or ALWAYS_ON_TEXT_TYPE)
    return replace(piece, text=run.on_text(piece.text, facts))
