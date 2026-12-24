"""The collectors of evidence: for each pack, by its name, the function that gathers from a target every piece that the pack's questions are about."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from baseline.features.content.gather import handled_content_types
from baseline.features.modules.declaration import FEATURE_KEY, FEATURES_FOLDER_NAME, FEATURES_KEY
from baseline.features.profiles.brands import agent_brands
from baseline.file_names import BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, MODULE_FILE_NAME, SCRIPTS_PACKAGE, TEMPLATES_FOLDER_NAME
from lib.documents.item import MARKDOWN_SUFFIX, README_FILE, visible_items
from lib.forms.settings_document import DOCUMENT_PATH
from lib.forms.skill import BRAND_KEYS_FIELD
from lib.names.names import same_folder

from .declared import CONTENT_FOLDER, CONTENT_TYPES_FIELD, OPTIONS_FIELD, SCRIPTS_FIELD, declared_object, option_names
from .evidence.code_searches import assertion_nodes, constants_worth, failure_nodes, issue_units, older_form_places, switch_nodes, test_places, units_naming
from .evidence.code_units import CodeFile, CodeIndex, CodeUnit, FoundNodes
from .evidence.document_searches import Document, Likeness, NamedCode, claim_groups, code_outline, code_users, document_groups, document_outline, document_users
from .evidence.event_reads import event_reading_units
from .evidence.excerpts import excerpt, outline, signature
from .evidence.handed_texts import handed_text_units
from .evidence.line_ranges import split_into_line_ranges
from .evidence.pieces import Piece, Place
from .evidence.project_searches import project_reading_units
from .evidence.write_searches import state_path_nodes, write_deciders, writing_units
from .rules.files import CODE_SUFFIXES, DOCS_FOLDER, FIXTURES_FOLDER, TESTS_FOLDER, list_audited_files, list_text_files, read_audited_files, relative_name
from .rules.neutral_parts import SHARED_WIRING_FOLDER, WIRING_FOLDER
from .rules.python_code import FILE_LOADERS, PYTHON_SUFFIX, last_name, named_constants, names_used
from .runner_settings import AuditLimits
from .session import AuditSession
from .target import AuditTarget
from .verdict_store import VerdictStore

# TYPES ---------------------------------------------------------------- #

# The places of one piece, in the order that a reader sees them.
Places = Tuple[Place, ...]


@dataclass
class Evidence:
    """What the collectors gather from: the target, the engine's root, the folders of the known modules, the session or None, what is kept of the target, and the sizes of the audits. Each file is read once."""

    target: AuditTarget
    engine_root: Path
    modules: Sequence[Path]
    session: Optional[AuditSession]
    store: VerdictStore
    limits: AuditLimits

    @cached_property
    def index(self) -> CodeIndex:
        """The code of the target with its tests, and the baseline and the library that it calls."""
        files = {path: self.label(path) for path in self.target.files((PYTHON_SUFFIX,))}
        shared = [path for name in (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME) for path in _code_of(self.engine_root / name)]
        return CodeIndex({**{path: self.label(path) for path in shared}, **files}, [self.engine_root])

    @cached_property
    def wide_index(self) -> CodeIndex:
        """The code outside the tests of the target, the engine, and every known module, to tell what uses what."""
        folders = [self.target.folder, self.engine_root / BASELINE_FOLDER_NAME, self.engine_root / LIB_FOLDER_NAME, *self.modules]
        found = list(dict.fromkeys(path.resolve() for folder in folders for path in _code_of(folder)))
        return CodeIndex({path: self.label(path) for path in found}, [self.engine_root])

    @cached_property
    def units(self) -> List[CodeUnit]:
        """The units of the target's code outside its tests."""
        return self.own(self.index.units)

    @cached_property
    def documents(self) -> List[Document]:
        """The markdown documents of the target outside its tests."""
        return _documents(self.target.folder, self.target.files((MARKDOWN_SUFFIX,), with_tests=False))

    @cached_property
    def roots(self) -> List[str]:
        """The folders that a path which a reader sees may start from, in the order of `label`."""
        return list(dict.fromkeys(str(folder) for folder in (self.target.folder.resolve(), self.engine_root.resolve(), *(module.resolve().parent for module in self.modules))))

    def label(self, path: Path) -> str:
        """Give the path that a reader sees: from the target's folder, else from the engine's root, else from the folder that holds a module."""
        place = Path(path).resolve()
        for folder in map(Path, self.roots):
            if folder in place.parents:
                return relative_name(folder, place)
        return str(place)

    def is_own(self, file: CodeFile) -> bool:
        """Tell whether a file belongs to the target."""
        return self.target.folder.resolve() in file.path.parents and not any(folder.resolve() in file.path.parents for folder in self.target.left_out)

    def own(self, units: Iterable[CodeUnit]) -> List[CodeUnit]:
        """Give the units that belong to the target."""
        return [unit for unit in units if self.is_own(unit.file)]

    def excerpts(self, found: FoundNodes, with_bindings: bool = True) -> List[Places]:
        """Give each unit found that belongs to the target as a piece of its own, by its excerpt."""
        return [(excerpt(unit, found[unit], with_bindings, whole_chars=self.limits.whole_function),) for unit in self.own(found)]


# CONSTANTS ---------------------------------------------------------------- #

PATH_FIELD = "path"
FORMS_FOLDER = Path(LIB_FOLDER_NAME, "forms")
FORMS_DOCUMENT = FORMS_FOLDER / "forms.md"
HAND_METHOD = "hand"
BRAND_WORD = "brand"
# A function that uses an option also speaks of options, or of what holds them.
OPTION_WORDS = ("cap", "default", "declared", "feature", "limit", "option", "setting")
# A line with fewer words than this beside its keys states nothing of what they do, as a row of names and defaults does.
LEAST_DOCUMENT_WORDS = 3
# The document and the folder of documents that tell what a module does.
EVERYTHING = "everything"
CONTENT = "content"

# HELPERS ---------------------------------------------------------------- #


def _code_of(folder: Path) -> List[Path]:
    """List the Python files of a folder outside its tests and its fixtures."""
    return list_text_files(folder, (PYTHON_SUFFIX,), with_tests=False)


def _documents(folder: Path, paths: Iterable[Path]) -> List[Document]:
    """Read some files as the documents of a folder."""
    chosen = list(paths)
    return [Document(path, label, text) for path, (label, text) in zip(chosen, read_audited_files(folder, chosen))]


def _whole(evidence: Evidence, path: Path) -> Place:
    """Give a whole file of the target as a place."""
    text = read_audited_files(evidence.target.folder, [path])[0][1]
    return Place(evidence.label(path), 1, len(text.splitlines()), text)


def _single(units: Iterable[CodeUnit]) -> List[Places]:
    """Give each unit as a piece of its own."""
    return [(unit.place,) for unit in units]


# CORE - CODE ---------------------------------------------------------------- #


def issue_pieces(evidence: Evidence) -> List[Places]:
    """Gather each function that adds a wiring issue, that states the text of a problem, that holds a text or a list to a size, or that sets or reads which modules, features, and options are on."""
    found = issue_units(evidence.index)
    switching = {unit: nodes for unit in evidence.units if unit not in found for nodes in [switch_nodes(unit)] if nodes}
    return evidence.excerpts({**found, **switching}, with_bindings=False)


def project_pieces(evidence: Evidence) -> List[Places]:
    """Gather each function that builds a path from a project's folder."""
    return evidence.excerpts(project_reading_units(evidence.index))


def write_pieces(evidence: Evidence) -> List[Places]:
    """Gather each function that writes, moves, or removes a file, or that says where one that does so writes, each that answers one of these about a place, and each that builds a path of a module's state or of the wiring from a name."""
    writing = writing_units(evidence.index)
    asked = write_deciders(evidence.index, writing)
    reading = {unit: nodes for unit in evidence.units if unit not in writing and unit not in asked for nodes in [state_path_nodes(unit)] if nodes}
    return [*evidence.excerpts(writing), *_single(evidence.own(asked)), *evidence.excerpts(reading)]


def failure_pieces(evidence: Evidence) -> List[Places]:
    """Gather each function that catches or raises an error, or that limits a number of things."""
    return evidence.excerpts({unit: nodes for unit in evidence.units for nodes in [failure_nodes(unit)] if nodes}, with_bindings=False)


def alias_pieces(evidence: Evidence) -> List[Places]:
    """Gather each second name of a thing, each function that only passes a call on, and each comment that speaks of an older form."""
    return [places for file in evidence.index.files.values() if evidence.is_own(file) and not file.is_test for places in older_form_places(file)]


def changed_code_pieces(evidence: Evidence) -> List[Places]:
    """Gather each function changed since the state recorded, or each function before any state is, and each that has a verdict already."""
    known, is_first = evidence.store.known_pieces, evidence.store.files is None
    pieces = [(unit, (unit.place,)) for unit in evidence.units if unit.is_function]
    return [places for unit, places in pieces if is_first or evidence.store.is_changed(unit.file.label, unit.hash) or Piece("", places).hash in known]


def test_pieces(evidence: Evidence) -> List[Places]:
    """Gather each test that only makes a weak assertion, each changed test, and each that has a verdict already."""
    known = evidence.store.known_pieces
    found = [(unit, is_weak, places) for unit, is_weak, places in test_places(evidence.index, evidence.limits.whole_function) if evidence.is_own(unit.file)]
    return [places for unit, is_weak, places in found if is_weak or evidence.store.is_changed(unit.file.label, unit.hash) or Piece("", places).hash in known]


# CORE - BRANDS ---------------------------------------------------------------- #


def is_brand_wiring(path: Path) -> bool:
    """Tell whether a file sits in the wiring of one brand, `wiring/<brand>/`."""
    parts = Path(path).parts
    return any(part == WIRING_FOLDER and after != SHARED_WIRING_FOLDER for part, after in zip(parts, parts[1:-1]))


def _handed_names(index: CodeIndex) -> Set[str]:
    """Give the names under which the wiring of a module hands a value, as texts."""
    texts: Dict[str, str] = {name: value for file in index.files.values() for name, value in named_constants(file.tree).items() if isinstance(value, str)}
    handed = [call.args[0] for file in index.files.values() for call in ast.walk(file.tree) if isinstance(call, ast.Call) and last_name(call.func) == HAND_METHOD and call.args]
    return {name for argument in handed for name in [argument.value if isinstance(argument, ast.Constant) else texts.get(last_name(argument), "")] if name}


def _loads_by_brand(unit: CodeUnit) -> bool:
    """Tell whether a function loads code of a brand's wiring by a path that names the brand."""
    used = set(names_used(unit.node))
    return bool(used & {*FILE_LOADERS, WIRING_FOLDER.upper() + "_FOLDER_NAME"}) and any(BRAND_WORD in name.lower() for name in used)


def brand_shape_pieces(evidence: Evidence) -> List[Places]:
    """Gather each handed form of the library with its section of the document of the forms, and each neutral function that hands a value or reads a handed one, that loads the code of a brand, or that reads a field of an agent's event or file by a key that it types."""
    index = evidence.wide_index
    pieces = _form_pieces(evidence)
    handed = _handed_names(index)
    neutral = [unit for unit in evidence.own(index.units) if not is_brand_wiring(unit.file.path) and FORMS_FOLDER != Path(unit.file.label).parent]
    values = [*sorted(handed), BRAND_KEYS_FIELD]
    names = {value: constants_worth(index, value) for value in values}
    reading: Set[CodeUnit] = {unit for value in values for unit in units_naming(neutral, value, names[value]) if unit.is_function}
    stating = {file.path for file in index.files.values() for value in handed if names[value] & set(file.assigned)}
    reading.update(unit for unit in neutral if unit.is_function and (unit.file.path in stating or _loads_by_brand(unit)))
    reading.update(event_reading_units(index))
    return [*pieces, *_single(unit for unit in neutral if unit in reading)]


def _form_pieces(evidence: Evidence) -> List[Places]:
    """Give each form that the target itself states, with the sections of the document of the forms that name it."""
    folder = evidence.target.folder / FORMS_FOLDER
    document = next((document for document in evidence.documents if document.label == FORMS_DOCUMENT.as_posix()), None)
    lines = document.text.splitlines(keepends=True) if document else []
    starts = [number for number, line in enumerate(lines) if line.startswith("## ")]
    sections = [Place(document.label, first + 1, last, "".join(lines[first:last])) for first, last in zip(starts, [*starts[1:], len(lines)])] if document else []
    found: List[Places] = []
    for path in _code_of(folder) if folder.is_dir() else []:
        found.append((outline(evidence.index.files[path.resolve()]), *(section for section in sections if f"`{path.stem}`" in section.text or f"`{path.name}`" in section.text)))
    return found


# CORE - OPTIONS ---------------------------------------------------------------- #


def _module_files(evidence: Evidence) -> List[Path]:
    """List each `module.json` of the target that declares a module of its own, no template."""
    return [path for path in evidence.target.files((MODULE_FILE_NAME,), with_tests=False) if path.name == MODULE_FILE_NAME and TEMPLATES_FOLDER_NAME not in path.relative_to(evidence.target.folder).parts]


def _declaration(evidence: Evidence, path: Path, field: str, dotted: str, value: object) -> Place:
    """Give the declaration of an option or a feature: its dotted name and its default, at the line of its key in the `module.json`."""
    lines = read_audited_files(evidence.target.folder, [path])[0][1].splitlines()
    key = f'"{dotted.rpartition(".")[2]}"'
    start = next((number for number, line in enumerate(lines, start=1) if line.lstrip().startswith(f'"{field}"')), 1)
    number = next((number for number, line in enumerate(lines, start=1) if number >= start and key in line), start)
    return Place(evidence.label(path), number, number, f"{field}.{dotted}: {json.dumps(value, ensure_ascii=False)}")


def _readers_and_tests(evidence: Evidence, folder: Path, units: Sequence[CodeUnit], name: str) -> List[Place]:
    """Give the units that name an option or a feature: those of the module, or, when it has none, those of the engine that read the name for every module. First come the ones that speak of options, then those that name it as a key of what they hand on, then the tests of the module that name it. Only so many readers and tests are shown by an excerpt, the others by their signature."""
    constants = constants_worth(evidence.index, name)
    readers = units_naming(units, name, constants) or units_naming(evidence.index.units, name, constants)
    speaking = {unit for unit in readers if any(word in used.lower() for used in names_used(unit.node) for word in OPTION_WORDS)}
    tests = [unit for file in evidence.index.files.values() if file.is_test and evidence.is_own(file) and folder.resolve() in file.path.parents for unit in file.functions]
    ordered = sorted(readers, key=lambda unit: unit not in speaking)
    limits = evidence.limits
    shown = [excerpt(unit, readers[unit], whole_chars=limits.whole_function) for unit in ordered[: limits.option_readers]] + [signature(unit) for unit in ordered[limits.option_readers :]]
    naming = list(units_naming(tests, name, constants))
    return [*shown, *(excerpt(unit, assertion_nodes(unit), with_bindings=False, whole_chars=limits.whole_function) for unit in naming[: limits.option_tests]), *map(signature, naming[limits.option_tests :])]


def _gated_items(evidence: Evidence, folder: Path, feature: str) -> List[Place]:
    """Give the line by which each content item of a module states that it belongs to a feature."""
    line = f"{FEATURE_KEY}: {feature}"
    found: List[Place] = []
    for document in evidence.documents:
        if folder.resolve() in document.path.resolve().parents:
            found.extend(Place(document.label, number, number, text) for number, text in enumerate(document.text.splitlines(), start=1) if text.strip() == line)
    return found


def _module_documents(evidence: Evidence, folder: Path) -> List[Document]:
    """Give the documents of a module: its README and its `docs/`, and for the baseline those of the engine."""
    holders = [folder.resolve()]
    if folder.name == BASELINE_FOLDER_NAME:
        holders.append(evidence.target.folder.resolve())
    places = [(holder, document.path.resolve()) for holder in holders for document in evidence.documents]
    chosen = {path for holder, path in places if path == holder / README_FILE or holder / DOCS_FOLDER in path.parents}
    return [document for document in evidence.documents if document.path.resolve() in chosen]


def _document_lines(documents: Sequence[Document], dotted: str, most: int) -> List[Place]:
    """Give the first lines of some documents, at most so many, that name an option or a feature as a key, by its dotted name or its own."""
    name = dotted.rpartition(".")[2]
    named = re.compile(rf"`(?:[\w-]+\.)*{re.escape(name)}`")
    found = [Place(document.label, number, number, text.strip()) for document in documents for number, text in enumerate(document.text.splitlines(), start=1) if named.search(text) and len(re.findall(r"[A-Za-z]{2,}", re.sub(r"`[^`]*`", "", text))) >= LEAST_DOCUMENT_WORDS]
    return sorted(found, key=lambda place: f".{dotted}`" not in place.text)[:most]


def option_pieces(evidence: Evidence) -> List[Places]:
    """Gather each option and each feature with its default, the lines of the documents that name it, the code that reads it, and the tests that name it. A feature comes with the items that belong to it and the names of its files."""
    pieces: List[Places] = []
    for path in _module_files(evidence):
        folder, declared = path.parent, declared_object(path.parent)
        units = evidence.units if folder.resolve() in (evidence.target.folder.resolve(), (evidence.target.folder / BASELINE_FOLDER_NAME).resolve()) else [unit for unit in evidence.units if folder.resolve() in unit.file.path.parents]
        options = declared.get(OPTIONS_FIELD)
        documents = _module_documents(evidence, folder)
        for dotted, name in option_names(declared):
            group, _dot, own = dotted.rpartition(".")
            value = options[group][own] if group else options[dotted]
            pieces.append((_declaration(evidence, path, OPTIONS_FIELD, dotted, value), *_document_lines(documents, dotted, evidence.limits.option_document_lines), *_readers_and_tests(evidence, folder, units, name)))
        for feature, is_on in _object(declared.get(FEATURES_KEY)).items():
            own_folder = folder / FEATURES_FOLDER_NAME / feature
            files = [evidence.label(file) for file in list_text_files(own_folder, with_tests=False)] if own_folder.is_dir() else []
            listing = [Place(evidence.label(own_folder), 1, 1, "\n".join(files))] if files else []
            pieces.append((_declaration(evidence, path, FEATURES_KEY, feature, is_on), *_document_lines(documents, feature, evidence.limits.option_document_lines), *listing, *_gated_items(evidence, folder, feature), *_readers_and_tests(evidence, folder, units, feature)))
    return pieces


def _object(value: object) -> dict:
    """Give a value that is an object, or an empty one."""
    return value if isinstance(value, dict) else {}


# CORE - DOCUMENTS ---------------------------------------------------------------- #


def document_pieces(evidence: Evidence) -> List[Places]:
    """Gather the documents of the target as one piece, or as two when they are over the size of a pack."""
    return document_groups(evidence.documents, evidence.limits.pack)


def _script_files(evidence: Evidence) -> Dict[str, List[Path]]:
    """Give the files that each name of a script stands for: those that a `module.json` names, and the words of the entry script."""
    found: Dict[str, List[Path]] = {}
    for folder in (evidence.target.folder, evidence.engine_root / BASELINE_FOLDER_NAME, *(path.parent for path in _module_files(evidence))):
        for name, path in _object(declared_object(folder).get(SCRIPTS_FIELD)).items():
            found.setdefault(name, []).append(folder / str(path))
    for path in _code_of(evidence.engine_root.joinpath(*SCRIPTS_PACKAGE.split("."))):
        found.setdefault(path.stem.replace("_", "-"), []).append(path)
    return found


def claim_pieces(evidence: Evidence) -> List[Places]:
    """Gather the sections of each document that name a part of the code, with that part."""
    return claim_groups(evidence.documents, NamedCode(evidence.index, [evidence.target.folder, evidence.engine_root], _script_files(evidence), evidence.limits.whole_function))


def placement_pieces(evidence: Evidence) -> List[Places]:
    """Gather the outline of each file of code and of each document of the target, with what uses it."""
    index = evidence.wide_index
    users = {path: list(names) for path, names in code_users(index).items()}
    for folder in (evidence.target.folder, evidence.engine_root / BASELINE_FOLDER_NAME, *evidence.modules):
        for name, path in _object(declared_object(folder).get(SCRIPTS_FIELD)).items():
            users.setdefault((folder / str(path)).resolve(), []).append(f"{evidence.label(folder / MODULE_FILE_NAME)} as the script {name}")
    likeness = Likeness(unit for unit in index.units if unit.is_function)
    outlines = [code_outline(file, users.get(file.path, []), likeness) for file in index.files.values() if evidence.is_own(file)]
    texts = [*evidence.documents, *_documents(evidence.target.folder, evidence.target.files(CODE_SUFFIXES, with_tests=False))]
    pointed = document_users(evidence.documents, texts, [evidence.target.folder, evidence.engine_root])
    outlines.extend(document_outline(document, pointed.get(document.label, [])) for document in evidence.documents)
    return [(outline,) for outline in outlines]


# CORE - CONTENT ---------------------------------------------------------------- #


def text_pieces(evidence: Evidence) -> List[Places]:
    """Gather each text of the `content/` folder of the target and of each module inside it, and each function and constant whose text is handed to an agent."""
    folders = {path.parent / CONTENT_FOLDER for path in _module_files(evidence)}
    files = [path for path in list_audited_files(evidence.target.folder, skip_tests=True, left_out=evidence.target.left_out) if path.suffix not in CODE_SUFFIXES]
    return [*((_whole(evidence, path),) for path in files if folders & set(path.parents)), *_code_texts(evidence)]


def _code_texts(evidence: Evidence) -> List[Places]:
    """Give each function by the lines of its handed texts, and each constant that holds one. The code of every known module is searched, since the wiring that hands a text of the baseline is in the module of a brand."""
    found = handed_text_units(evidence.wide_index,lambda unit: Path(unit.file.label).parent == FORMS_FOLDER, lambda unit: is_brand_wiring(unit.file.path))
    return [(excerpt(unit, found[unit], with_bindings=False, whole_chars=evidence.limits.whole_function) if unit.is_function else unit.place,) for unit in evidence.own(found) if Path(unit.file.label).parent != FORMS_FOLDER]


def handled_paths(session: Optional[AuditSession], module: Path) -> List[Tuple[str, str]]:
    """Give each content-type that a module handles, with its path in a module: as the session has it, else as the module declares it."""
    declared = _object(declared_object(module).get(CONTENT_TYPES_FIELD))
    if session is not None and any(same_folder(folder, module) for _key, folder in session.module_folders):
        return [(name, kind.path) for name, kind in handled_content_types(session.resolved.modules).items() if same_folder(kind.handler_folder, module)]
    return [(name, str(_object(stated).get(PATH_FIELD) or f"{CONTENT_FOLDER}/{name}")) for name, stated in declared.items()]


def settings_places(module: Path, target: Path) -> List[Path]:
    """List the agent settings documents of a target that a module's items judge: that of the brand of an agent module."""
    return [path for brand in agent_brands([str(module)]) for path in [target / DOCUMENT_PATH.format(brand=brand)] if path.is_file()]


def _item_piece(evidence: Evidence, item: Path) -> Places:
    """Give a content item whole: its file, or each text of its folder, with a list of every file of the folder and of its tests and fixtures."""
    if item.is_file():
        return (_whole(evidence, item),)
    relative = item.relative_to(evidence.target.folder)
    mirrors = [evidence.target.folder / name / relative for name in (TESTS_FOLDER, FIXTURES_FOLDER)]
    names = [evidence.label(path) for folder in (item, *mirrors) if folder.is_dir() for path in list_audited_files(folder, suffixes=None)]
    names += [evidence.label(path) for path in sorted(mirrors[1].rglob("*")) if path.is_file()] if mirrors[1].is_dir() else []
    listing = Place(evidence.label(item), 1, 1, "\n".join(["Files:", *dict.fromkeys(names)]))
    return (*(_whole(evidence, path) for path in list_audited_files(item, skip_tests=True)), listing)


def content_pieces(evidence: Evidence, module: Path) -> List[Places]:
    """Gather what the items of a module judge in a target: the target's items of the content-types that the module handles, and the agent settings document of an agent module's brand. The items of a module that has neither judge the module's own content and settings."""
    target = evidence.target.folder
    kinds = handled_paths(evidence.session, module)
    places = [target / path for _name, path in kinds]
    if not kinds and same_folder(module, target):
        places = [place for place in visible_items(target / CONTENT_FOLDER)] if (target / CONTENT_FOLDER).is_dir() else []
    items = [item for place in places if place.exists() for item in (visible_items(place) if place.is_dir() else [place])]
    settings = [path for path in settings_places(module, target) if path not in items]
    return [_item_piece(evidence, item) for item in (*items, *settings)]


# CORE - EVERYTHING ---------------------------------------------------------------- #


def everything_pieces(evidence: Evidence) -> List[Places]:
    """Gather every line of the target's documents, code, and JSON files, tests included and fixtures left out, a file whole or split where it is over the size of a pack."""
    folder = evidence.target.folder
    files = read_audited_files(folder, list_audited_files(folder, left_out=evidence.target.left_out))
    lines = {path: text.splitlines(keepends=True) for path, text in files}
    ranges = [(path, first, last) for path, _text in files for first, last in split_into_line_ranges(lines[path], evidence.limits.pack)]
    return [(Place(path, first, last, "".join(lines[path][first - 1 : last])),) for path, first, last in ranges]


# CORE - TABLE ---------------------------------------------------------------- #

# Each pack with its collector. The pack of the content is gathered for each module whose items judge it, by `content_pieces`.
collectors: Mapping[str, Callable[[Evidence], List[Places]]] = {
    "aliases": alias_pieces,
    "brand_shapes": brand_shape_pieces,
    "changed_code": changed_code_pieces,
    "claims": claim_pieces,
    "documents": document_pieces,
    EVERYTHING: everything_pieces,
    "failures": failure_pieces,
    "issues": issue_pieces,
    "options": option_pieces,
    "placement": placement_pieces,
    "project_reads": project_pieces,
    "tests": test_pieces,
    "texts": text_pieces,
    "writes": write_pieces,
}
PACK_NAMES = (*collectors, CONTENT)


def gather(evidence: Evidence, pack: str, sources: Mapping[str, Path]) -> List[Piece]:
    """Gather the pieces of a pack. A piece of the content names the module whose items judge it."""
    if pack == CONTENT:
        return [Piece(pack, places, key) for key, folder in sources.items() for places in content_pieces(evidence, folder)]
    return [Piece(pack, places) for places in collectors[pack](evidence)]
