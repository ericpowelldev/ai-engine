"""The audit `layout`: what breaks the shape of a module, the baseline's included: its files and folders, its engine version, its features, its items, its scripts, its documents, and the entries of its `audit/` folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import Dict, Iterator, List, Optional, Tuple

from baseline.features.amendments.validate import AMENDMENTS_TYPE
from baseline.features.content.item_feature import stated_fields
from baseline.features.creating.module import TEMPLATE_PARTS
from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import BRAND_PLACEHOLDER, FEATURE_KEY, FEATURES_FOLDER_NAME, FEATURES_KEY, MODULE_FIELDS, read_declaration
from baseline.features.modules.engine_version import parse_version, read_engine_version, same_breaking
from baseline.file_names import BASELINE_FOLDER_NAME, MODULE_FILE_NAME, MODULES_FOLDER_NAME
from lib.documents.fences import fenced_line_indexes
from lib.documents.item import MARKDOWN_SUFFIX, README_FILE, SCRIPTS_FOLDER, SHARED_FOLDER, SKILLS_FIELD, visible_items
from lib.forms.audit_exceptions import AUDIT_EXCEPTIONS_FILE, read_exceptions
from lib.forms.audit_items import AUDIT_ITEMS_FILE, read_audit_items
from lib.forms.audit_planted import AUDIT_PLANTED_FILE, read_planted
from lib.names.names import same_folder

from .audit_context import AuditContext
from .declared import CONTENT_FOLDER, CONTENT_TYPES_FIELD, SCRIPTS_FIELD, declared_object
from .rules.findings import Finding
from .rules.files import CODE_SUFFIXES, DOCS_FOLDER, FIXTURES_FOLDER, MAINTENANCE_FILE, TESTS_FOLDER, list_text_files, read_lines, relative_name
from .rules.missing_tests import is_script, tests_of
from .rules.names_file import NAMES_FILE_LABEL
from .rules.neutral_parts import SETTINGS_PLACE, WIRING_FOLDER
from .rules.python_code import PYTHON_SUFFIX
from .target import AuditTarget

# TYPES ---------------------------------------------------------------- #

# A place in the module, and what is wrong there.
Problem = Tuple[str, str]

# CONSTANTS ---------------------------------------------------------------- #

LAYOUT = "layout"
REQUIRED_FILES = (MODULE_FILE_NAME, README_FILE, MAINTENANCE_FILE)
ROOT_FOLDERS = (AUDIT_ITEMS_FILE.parts[0], CONTENT_FOLDER, DOCS_FOLDER, FEATURES_FOLDER_NAME, FIXTURES_FOLDER, TESTS_FOLDER)

# The files of the `audit/` folder, each with the function that reads its entries and what is wrong with them.
AUDIT_FILES = ((AUDIT_ITEMS_FILE, read_audit_items), (AUDIT_EXCEPTIONS_FILE, read_exceptions), (AUDIT_PLANTED_FILE, read_planted))

# The file of the baseline alone that sits at its root: the names of the engine's files.
BASELINE_NAMES_FILE = Path(NAMES_FILE_LABEL).name

# The folders of `content/` whose folders are no items: they group amendments by what these amend, and hold settings documents.
FOLDERS_WITHOUT_ITEMS = (AMENDMENTS_TYPE, SETTINGS_PLACE[-1])

# The field of a content-type in `module.json` that names the file of its validator.
VALIDATOR_FIELD = "validator"

SECTION_MARK = "## "

# The sentence in quotes that the template's `README.md` gives for a module that has a `docs/` folder.
DOCS_LINE = re.compile(r'"(`docs/`[^"]*)"')

# HELPERS ---------------------------------------------------------------- #


def _entries(folder: Path) -> List[Path]:
    """List the visible files and folders of a folder in name order, or none when there is no such folder."""
    return visible_items(folder) if folder.is_dir() else []


def _folders(folder: Path) -> List[Path]:
    """List the visible folders directly in a folder."""
    return [entry for entry in _entries(folder) if entry.is_dir()]


# CORE - SHAPE ---------------------------------------------------------------- #


def root_problems(folder: Path) -> Iterator[Problem]:
    """Find each file that every module has and this one lacks, and each entry at the root that no module has."""
    for name in REQUIRED_FILES:
        if not (folder / name).is_file():
            yield name, f"the module has no {name}"
    own = (BASELINE_NAMES_FILE,) if folder.name == BASELINE_FOLDER_NAME else ()
    for entry in _entries(folder):
        if entry.name not in (ROOT_FOLDERS if entry.is_dir() else (*REQUIRED_FILES, *own)):
            yield entry.name, "a module has no such file or folder at its root"


def declaration_problems(folder: Path) -> Iterator[Problem]:
    """Find each field of `module.json` that a module never has, and each script it names that is no file of the module."""
    declared = declared_object(folder)
    for field in sorted(set(declared) - set(MODULE_FIELDS)):
        yield MODULE_FILE_NAME, f"a module has no field {field}"
    scripts = declared.get(SCRIPTS_FIELD)
    for name, path in (scripts.items() if isinstance(scripts, dict) else ()):
        if isinstance(path, str) and not any(folder.glob(path.replace(BRAND_PLACEHOLDER, "*"))):
            yield MODULE_FILE_NAME, f"the script {name} names no file of the module"


def reading_problems(folder: Path, engine_root: Path) -> Iterator[Problem]:
    """Find each problem that the engine finds when it reads `module.json`."""
    if not (folder / MODULE_FILE_NAME).is_file():
        return
    issues = Issues()
    try:
        read_declaration(folder, read_engine_version(str(engine_root)), issues)
    except ValueError as error:
        yield MODULE_FILE_NAME, f"the engine's version cannot be read: {error}"
    yield from ((MODULE_FILE_NAME, issue.message) for issue in issues)


def version_problems(folder: Path, engine_root: Path) -> Iterator[Problem]:
    """Find a module of the engine's own `modules/` that does not state the engine's exact version. What `reading_problems` reports is left to it."""
    if not (folder / MODULE_FILE_NAME).is_file() or not same_folder(folder.parent, engine_root / MODULES_FOLDER_NAME):
        return
    declared = declared_object(folder).get("engine_version")
    try:
        current = read_engine_version(str(engine_root))
        stated = None if declared is None else parse_version(declared)
    except ValueError:
        return
    if stated is None or (stated != current and same_breaking(stated, current)):
        yield MODULE_FILE_NAME, f"a module of the engine states the engine's version {current}, and this one states {stated or 'none'}"


def item_features(folder: Path) -> Dict[Path, object]:
    """Give the feature that each item of `content/` states, or None, an amendment sitting one folder deeper than other items."""
    items: List[Path] = []
    for content_type in _folders(folder / CONTENT_FOLDER):
        for entry in _entries(content_type):
            items.extend(_entries(entry) if content_type.name == AMENDMENTS_TYPE and entry.is_dir() else [entry])
    return {item: (stated_fields(item) or {}).get(FEATURE_KEY) for item in items}


def can_state_feature(folder: Path, item: Path) -> bool:
    """Tell whether an entry of `content/` is an item with a place for its feature: no settings document, no folder without its `README.md`, and no JSON file that holds no object."""
    if item.relative_to(folder / CONTENT_FOLDER).parts[0] == SETTINGS_PLACE[-1]:
        return False
    return (item / README_FILE).is_file() if item.is_dir() else item.suffix == MARKDOWN_SUFFIX or stated_fields(item) is not None


def content_type_entries(folder: Path) -> Dict[str, dict]:
    """Give what `module.json` declares of each content-type that the module handles."""
    declared = declared_object(folder).get(CONTENT_TYPES_FIELD)
    return {name: entry for name, entry in declared.items() if isinstance(entry, dict)} if isinstance(declared, dict) else {}


def feature_problems(folder: Path) -> Iterator[Problem]:
    """Find each feature that `module.json` lists and that has no item, script, or code, each folder of `features/` it does not list, each other file there than one Python file, and each file directly in a feature's `wiring/`."""
    features = folder / FEATURES_FOLDER_NAME
    listed = declared_object(folder).get(FEATURES_KEY)
    listed = listed if isinstance(listed, dict) else {}
    stated = list(item_features(folder).values())
    for name in listed:
        if name not in stated and not any(_entries(features / name)):
            yield f"{FEATURES_FOLDER_NAME}/{name}", f"the feature is listed in {MODULE_FILE_NAME} and has no item, script, or code"
    shared = [entry for entry in _entries(features) if entry.is_file()]
    for file in shared:
        if file.suffix != PYTHON_SUFFIX or len(shared) > 1:
            yield relative_name(folder, file), f"{FEATURES_FOLDER_NAME}/ holds the folders of the features, and at most one Python file that they share"
    for feature in _folders(features):
        if feature.name not in listed:
            yield relative_name(folder, feature), f"the feature is not listed in {MODULE_FILE_NAME}"
        for entry in _entries(feature / WIRING_FOLDER):
            if entry.is_file():
                yield relative_name(folder, entry), f"{WIRING_FOLDER}/ holds only folders, the shared one and one for each brand"


def unstated_problems(folder: Path, engine_root: Path) -> Iterator[Problem]:
    """Find each item and each content-type that states no feature where its siblings state theirs. The siblings of an item are the others of its folder, and in the engine's own `modules/`, every item and every content-type of those modules."""
    if not declared_object(folder).get(FEATURES_KEY):
        return
    is_stock = same_folder(folder.parent, engine_root / MODULES_FOLDER_NAME)
    modules = _folders(folder.parent) if is_stock else [folder]
    items = {item: feature for module in modules for item, feature in item_features(module).items()}
    for item in items:
        siblings = (feature for other, feature in items.items() if other != item and (is_stock or other.parent == item.parent))
        if folder in item.parents and not items[item] and can_state_feature(folder, item) and any(siblings):
            yield relative_name(folder, item), f"the item states no {FEATURE_KEY}, and its siblings state theirs"
    states_one = any(entry.get(FEATURE_KEY) for module in modules for entry in content_type_entries(module).values())
    for name, entry in content_type_entries(folder).items():
        if states_one and not entry.get(FEATURE_KEY):
            yield MODULE_FILE_NAME, f"the content-type {name} states no {FEATURE_KEY}, and others state theirs"


def validator_problems(folder: Path) -> Iterator[Problem]:
    """Find each content-type whose validator is in the folder of another feature than the one that the content-type states."""
    for name, entry in content_type_entries(folder).items():
        validator, feature = entry.get(VALIDATOR_FIELD), entry.get(FEATURE_KEY)
        parts = PurePosixPath(validator).parts if isinstance(validator, str) else ()
        if feature and len(parts) > 2 and parts[0] == FEATURES_FOLDER_NAME and parts[1] != feature:
            yield MODULE_FILE_NAME, f"the content-type {name} states the feature {feature}, and its validator is in the folder of the feature {parts[1]}"


def untested_problems(folder: Path) -> Iterator[Problem]:
    """Find each feature that has code outside its `wiring/`, which the audit `missing_tests` judges, and no test."""
    for feature in _folders(folder / FEATURES_FOLDER_NAME):
        if list_text_files(feature, CODE_SUFFIXES, left_out=[feature / WIRING_FOLDER]) and not tests_of(folder, feature):
            yield relative_name(folder, feature), f"the feature has code and no tests in {TESTS_FOLDER}/{relative_name(folder, feature)}"


def item_problems(folder: Path) -> Iterator[Problem]:
    """Find each item of `content/` that is a folder, and each skill inside one, with no `README.md`. The folder of the documents that skills share is no item."""
    for content_type in _folders(folder / CONTENT_FOLDER):
        for item in _folders(content_type) if content_type.name not in FOLDERS_WITHOUT_ITEMS else ():
            if content_type.name == SKILLS_FIELD and item.name == SHARED_FOLDER:
                continue
            for part in (item, *_folders(item / SKILLS_FIELD)):
                if not (part / README_FILE).is_file():
                    yield relative_name(folder, part), f"an item that is a folder starts from its {README_FILE}, and this one has none"


def script_problems(target: AuditTarget) -> Iterator[Problem]:
    """Find each script that is neither in a `scripts/` folder nor in the wiring of a feature."""
    for path in target.files(CODE_SUFFIXES, with_tests=False):
        place = relative_name(target.folder, path)
        if not {SCRIPTS_FOLDER, WIRING_FOLDER} & set(Path(place).parts[:-1]) and is_script(path):
            yield place, f"a script sits in a {SCRIPTS_FOLDER}/ folder"


def audit_file_problems(folder: Path) -> Iterator[Problem]:
    """Find each audit item, exception, and planted pair of the module that is not in its form."""
    for file, read in AUDIT_FILES:
        yield from ((file.as_posix(), problem) for problem in read(folder)[1])


# CORE - DOCUMENTS ---------------------------------------------------------------- #


def _template_text(engine_root: Path, name: str) -> Optional[str]:
    """Read a file of the engine's module template, giving None when it cannot be read."""
    try:
        return engine_root.joinpath(*TEMPLATE_PARTS, name).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None


def _sections(lines: List[str]) -> List[str]:
    """Give the section headings of a document in its order, those inside code fences left out."""
    fenced = fenced_line_indexes(lines)
    return [line.strip() for index, line in enumerate(lines) if index not in fenced and line.startswith(SECTION_MARK)]


def order_problems(readme: Path, template: str) -> Iterator[Problem]:
    """Find a `README.md` whose sections that the template knows are not in the template's order, or follow a section it does not know."""
    order = _sections(template.splitlines())
    written = _sections(read_lines(readme))
    ranked = [order.index(heading) if heading in order else len(order) for heading in written]
    if order and ranked != sorted(ranked):
        yield README_FILE, f"the sections are {', '.join(written)}; the template's come in the order {', '.join(order)}, before any other"


def document_problems(folder: Path, engine_root: Path) -> Iterator[Problem]:
    """Find each heading of the module template's `MAINTENANCE.md` that the module's lacks, sections of its `README.md` out of the template's order, and a `README.md` without the line about `docs/` that the template's gives, when the module has that folder."""
    maintenance, readme = _template_text(engine_root, MAINTENANCE_FILE), _template_text(engine_root, README_FILE)
    if maintenance is None or readme is None:
        yield "", f"the module template cannot be read from {engine_root.joinpath(*TEMPLATE_PARTS)}"
        return
    if (folder / MAINTENANCE_FILE).is_file():
        written = {line.strip() for line in read_lines(folder / MAINTENANCE_FILE)}
        for heading in (line.strip() for line in maintenance.splitlines() if line.startswith(SECTION_MARK)):
            if heading not in written:
                yield MAINTENANCE_FILE, f"the document lacks the heading {heading}"
    yield from order_problems(folder / README_FILE, readme)
    docs_line = DOCS_LINE.search(readme)
    if docs_line and (folder / DOCS_FOLDER).is_dir() and (folder / README_FILE).is_file():
        if docs_line.group(1) not in "\n".join(read_lines(folder / README_FILE)):
            yield README_FILE, f"the module has a {DOCS_FOLDER}/ folder and the document lacks the line {docs_line.group(1)}"


# CORE - LAYOUT ---------------------------------------------------------------- #


def find_layout(context: AuditContext) -> List[Finding]:
    """Report what breaks the shape of a module."""
    folder = context.target.folder
    problems = [
        *root_problems(folder),
        *declaration_problems(folder),
        *reading_problems(folder, context.engine_root),
        *version_problems(folder, context.engine_root),
        *feature_problems(folder),
        *unstated_problems(folder, context.engine_root),
        *validator_problems(folder),
        *untested_problems(folder),
        *item_problems(folder),
        *script_problems(context.target),
        *document_problems(folder, context.engine_root),
        *audit_file_problems(folder),
    ]
    return [Finding(LAYOUT, place, 0, message) for place, message in problems]
