"""The feature that an item of content belongs to, as the item states it, and whether that feature of its module is on."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Optional

from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import FEATURE_KEY, FEATURES_KEY
from baseline.file_names import MODULE_FILE_NAME
from lib.documents.documents import read_document
from lib.documents.item import README_FILE
from lib.files.files import read_json_object_or_problem

# HELPERS ---------------------------------------------------------------- #


def stated_fields(item: Path) -> Optional[Mapping[str, Any]]:
    """Read the fields that an item states: the frontmatter of a document or of a folder's `README.md`, or the object of a JSON file. An item that cannot be read has none, since its validator reports it."""
    document = item / README_FILE if item.is_dir() else item
    if not document.is_file():
        return None
    if document.suffix == ".json":
        return read_json_object_or_problem(document)[0]
    return read_document(document)[0] if document.suffix == ".md" else None


# CORE - ITEM FEATURE ---------------------------------------------------------------- #


def is_item_on(item: Path, features: Mapping[str, bool], source: str, issues: Issues) -> bool:
    """Tell whether an item is used, by the features of its own module: one that states no `feature` always is, and one that states a feature the module does not list is an issue and is left out."""
    feature = (stated_fields(Path(item)) or {}).get(FEATURE_KEY)
    if feature is None:
        return True
    if feature not in tuple(features):
        issues.add(source, f"{FEATURE_KEY} {feature!r} is not listed in {FEATURES_KEY} of the module's {MODULE_FILE_NAME}, so the item is left out")
        return False
    return features[feature]
