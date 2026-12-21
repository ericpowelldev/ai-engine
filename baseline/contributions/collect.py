"""Collect the procedures, the always-on text, and the content loaded on demand in their neutral forms, the ones that modules hand with the ones the baseline gathers, and run the content steps on each text once."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Collection, Dict, Hashable, Iterable, List, Mapping, Optional, Sequence, Tuple, TypeVar

from baseline.content.entry import Entry, entry_source
from baseline.content.gather import ContentType
from baseline.content.steps import ContentStep, ModuleSettings, run_steps, text_facts
from baseline.contributions.procedures import Procedure, read_handed_procedure
from baseline.issues.issues import Issues
from lib.forms.always_on_text import ALWAYS_ON_TEXT, always_on_text_problem
from lib.forms.handed import MODULE_FOLDER_FIELD, text_of
from lib.forms.on_demand_piece import ON_DEMAND_PIECE, on_demand_piece_problem
from lib.forms.procedure import BRAND_KEYS_FIELD, INPUT_FIELD, PROCEDURE
from lib.names.names import path_key

# TYPES ---------------------------------------------------------------- #

# A value handed under a name, with the module key of the module that handed it.
HandedValue = Tuple[Any, str]


@dataclass(frozen=True)
class AlwaysOnPiece:
    """One piece of the always-on text that a module hands: the module key of the module, the text, its place, a lower place coming first, and its content-type or None."""

    module: str
    text: str
    place: int
    content_type: Optional[str] = None


@dataclass(frozen=True)
class OnDemandPiece:
    """One piece of content loaded on demand: its name, its content-type, the module that brings it, its description, its body, the file patterns that its work is recognized by, its input or None, and its groups of keys per brand, each read only by that brand's wiring."""

    name: str
    content_type: str
    module: str
    description: str
    body: str
    filetypes: Tuple[str, ...]
    input: Optional[str] = None
    brand_keys: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)


# An item that one module brings: a procedure or a piece loaded on demand.
Brought = TypeVar("Brought", Procedure, OnDemandPiece)


@dataclass(frozen=True)
class HandedContributions:
    """What the modules handed in the hand phase, each value in its form: the procedures, the pieces loaded on demand, and the pieces of the always-on text, in the order handed."""

    procedures: Tuple[Procedure, ...]
    on_demand: Tuple[OnDemandPiece, ...]
    always_on: Tuple[AlwaysOnPiece, ...]


# CONSTANTS ---------------------------------------------------------------- #

ALWAYS_ON_TEXT_TYPE = "always_on"
ALWAYS_ON_SEPARATOR = "\n\n"
ALWAYS_ON_SOURCE = "always-on text"
PROCEDURES_TEXT_TYPE = "procedures"

# The names of the handed forms that the baseline collects after the hand phase.
COLLECTED_FORMS = (PROCEDURE, ON_DEMAND_PIECE, ALWAYS_ON_TEXT)

# HELPERS ---------------------------------------------------------------- #


def _on_demand_piece(content_type: str, entry: Entry, issues: Issues) -> Optional[OnDemandPiece]:
    """Build the neutral form of one entry of a content-type loaded on demand, or report an entry without a body."""
    body = text_of(entry.fields, "body")
    if not body.strip():
        issues.add(entry_source(issues.module_source(entry.module), content_type, entry.name), "has no body, so it is not loaded on demand")
        return None
    return OnDemandPiece(entry.name, content_type, entry.module, text_of(entry.fields, "description"), body, tuple(entry.filetypes))


def always_on_source(module_source: str) -> str:
    """Name a module's piece of the always-on text in an issue, after the source that names the module."""
    return f"{module_source} {ALWAYS_ON_SOURCE}"


def later_module_wins(
    brought: Iterable[Brought],
    handed: Iterable[Brought],
    key: Callable[[Brought], Hashable],
    load_order: Sequence[str],
    replaced: Optional[List[Brought]] = None,
) -> List[Brought]:
    """Add the handed items to the brought ones, in the order handed: one with the key of an earlier item replaces it and takes the last place, unless the earlier item's module loads later. Each item that loses is added to `replaced` when one is given."""
    position = {module: index for index, module in enumerate(load_order)}
    kept: Dict[Hashable, Brought] = {key(item): item for item in brought}
    lost: List[Brought] = [] if replaced is None else replaced
    for item in handed:
        earlier = kept.get(key(item))
        if earlier is not None and position.get(earlier.module, -1) > position.get(item.module, -1):
            lost.append(item)
            continue
        if earlier is not None:
            lost.append(earlier)
        kept.pop(key(item), None)
        kept[key(item)] = item
    return list(kept.values())


# CORE - HANDED FORMS ---------------------------------------------------------------- #


def read_always_on_piece(module: str, handed: Any, issues: Issues) -> Optional[AlwaysOnPiece]:
    """Read one value handed under `always_on_text` into a piece of the always-on text, or report what is wrong with it."""
    problem = always_on_text_problem(handed)
    if problem:
        issues.add(issues.module_source(module), f"a handed piece of the always-on text is not used: {problem}")
        return None
    return AlwaysOnPiece(module, handed["text"], handed["place"], handed.get("content_type"))


def read_handed_piece(module: str, handed: Any, issues: Issues) -> Optional[OnDemandPiece]:
    """Read one value handed under `on_demand_piece` into a piece of the module that handed it, with a copy of its groups of keys per brand, or report what is wrong with it."""
    problem = on_demand_piece_problem(handed)
    if problem:
        issues.add(issues.module_source(module), f"a handed {ON_DEMAND_PIECE} is not used: {problem}")
        return None
    return OnDemandPiece(
        handed["name"],
        handed["content_type"],
        module,
        handed.get("description", ""),
        handed["body"],
        tuple(handed.get("filetypes", ())),
        handed.get(INPUT_FIELD),
        copy.deepcopy(handed.get(BRAND_KEYS_FIELD, {})),
    )


def read_handed_contributions(handed: Mapping[str, Sequence[HandedValue]], loaded: Collection[str], issues: Issues) -> HandedContributions:
    """Read the values handed under each collected form's name, each the item of the module that brought it: the loaded module whose folder its `module_folder` gives, else the module that handed it. Each wrong value, and each `module_folder` that is the folder of no loaded module, is an issue of its own that is left out."""

    def read(name: str, reader: Callable[[str, Any, Issues], Any]) -> tuple:
        items = []
        for value, module in handed.get(name, ()):
            item = reader(module, value, issues)
            if item is None:
                continue
            folder = value.get(MODULE_FOLDER_FIELD)
            bringer = path_key(folder) if folder is not None else module
            if bringer not in loaded:
                issues.add(issues.module_source(module), f"a handed {name} is not used: its {MODULE_FOLDER_FIELD} {folder} is the folder of no loaded module")
                continue
            items.append(replace(item, module=bringer))
        return tuple(items)

    return HandedContributions(
        procedures=read(PROCEDURE, read_handed_procedure),
        on_demand=read(ON_DEMAND_PIECE, read_handed_piece),
        always_on=read(ALWAYS_ON_TEXT, read_always_on_piece),
    )


# CORE - PROCEDURES ---------------------------------------------------------------- #


def collect_procedures(gathered: Mapping[str, Procedure], handed: Iterable[Procedure], load_order: Sequence[str], replaced: Optional[List[Procedure]] = None) -> Dict[str, Procedure]:
    """Give the gathered procedures with the handed ones, by name, a later module winning. Each procedure that loses is added to `replaced` when one is given."""
    collected = later_module_wins(gathered.values(), handed, lambda procedure: procedure.name, load_order, replaced)
    return {procedure.name: procedure for procedure in collected}


def prepare_procedures(procedures: Mapping[str, Procedure], steps: List[ContentStep], context: Any, settings: ModuleSettings, issues: Issues) -> Dict[str, Procedure]:
    """Give the procedures with the ordered content steps run on the description and the body of each, named by the procedure's text name when it states one, else by its name."""
    prepared: Dict[str, Procedure] = {}
    for name, procedure in procedures.items():
        facts = text_facts(f"{issues.module_source(procedure.module)} {PROCEDURES_TEXT_TYPE}/{name}", procedure.module, PROCEDURES_TEXT_TYPE, procedure.text_name or name, context, settings)
        prepared[name] = replace(
            procedure,
            description=run_steps(steps, procedure.description, facts, issues),
            body=run_steps(steps, procedure.body, facts, issues),
        )
    return prepared


# CORE - ALWAYS-ON TEXT ---------------------------------------------------------------- #


def ordered_always_on(pieces: Iterable[AlwaysOnPiece]) -> List[AlwaysOnPiece]:
    """Give the pieces in the order of the always-on text: by place, pieces of one place in load order, each trimmed, an empty one left out."""
    ordered = sorted(pieces, key=lambda piece: piece.place)
    return [replace(piece, text=piece.text.strip()) for piece in ordered if piece.text.strip()]


def join_always_on(pieces: Iterable[AlwaysOnPiece]) -> str:
    """Join the pieces into the always-on text, in its order, with an empty line between."""
    return ALWAYS_ON_SEPARATOR.join(piece.text for piece in ordered_always_on(pieces))


def prepare_always_on(pieces: Iterable[AlwaysOnPiece], steps: List[ContentStep], context: Any, settings: ModuleSettings, issues: Issues) -> List[AlwaysOnPiece]:
    """Give the pieces with the ordered content steps run on the text of each. A step sees the piece's content-type as its name, or `always_on` when it states none."""
    prepared: List[AlwaysOnPiece] = []
    for piece in pieces:
        facts = text_facts(always_on_source(issues.module_source(piece.module)), piece.module, ALWAYS_ON_TEXT_TYPE, piece.content_type or ALWAYS_ON_TEXT_TYPE, context, settings)
        prepared.append(replace(piece, text=run_steps(steps, piece.text, facts, issues)))
    return prepared


# CORE - CONTENT LOADED ON DEMAND ---------------------------------------------------------------- #


def on_demand_pieces(content_types: Mapping[str, ContentType], content: Mapping[str, Iterable[Entry]], issues: Issues) -> List[OnDemandPiece]:
    """List a piece for each entry of the given content whose content-type's handler declares `on_demand`, type by type in load order."""
    pieces: List[OnDemandPiece] = []
    for name, entries in content.items():
        handled = content_types.get(name)
        if handled is None or not handled.on_demand:
            continue
        for entry in entries:
            piece = _on_demand_piece(name, entry, issues)
            if piece is not None:
                pieces.append(piece)
    return pieces


def prepare_on_demand_pieces(pieces: Iterable[OnDemandPiece], steps: List[ContentStep], context: Any, settings: ModuleSettings, issues: Issues) -> List[OnDemandPiece]:
    """Give handed pieces with the ordered content steps run on the description and the body of each."""
    prepared: List[OnDemandPiece] = []
    for piece in pieces:
        facts = text_facts(entry_source(issues.module_source(piece.module), piece.content_type, piece.name), piece.module, piece.content_type, piece.name, context, settings)
        prepared.append(replace(piece, description=run_steps(steps, piece.description, facts, issues), body=run_steps(steps, piece.body, facts, issues)))
    return prepared


def collect_on_demand(gathered: Iterable[OnDemandPiece], handed: Iterable[OnDemandPiece], load_order: Sequence[str], replaced: Optional[List[OnDemandPiece]] = None) -> List[OnDemandPiece]:
    """Give the gathered pieces with the handed ones, by content-type and name, a later module winning. Each piece that loses is added to `replaced` when one is given."""
    return later_module_wins(gathered, handed, lambda piece: (piece.content_type, piece.name), load_order, replaced)
