"""The audit `references`: each placeholder of a module's content that names nothing. Every text of `content/` is read, whatever the profile loads, and each placeholder is judged by the baseline's own step that fills it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any, FrozenSet, List, Optional

from baseline.features.amendments.validate import AMENDMENTS_TYPE
from baseline.features.content.steps import TextFacts
from baseline.features.issues.issues import Issues
from baseline.features.placeholders.placeholders import ENV_PATTERN, SKILL_PATTERN, fill_placeholders
from baseline.features.wiring.session_context import ModuleFacts, SessionEnvs
from lib.audits.findings import Finding
from lib.audits.inventory import DOCUMENT_SUFFIXES
from lib.documents.item import SKILLS_FIELD

from .audit_context import AuditContext
from .content_links import FORM_ENV, FORM_SKILL, Placeholder, placeholders_of
from .content_names import hand_phase_facts, skill_names
from .declared import SCRIPTS_FIELD, declared_object
from .target import AuditTarget
from .wired_copy import copy_profile, every_feature_entry, resolve_copy, session_brands

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Known:
    """What the placeholders are judged by: the facts of a wiring as the baseline's step reads them, the names of the skills, and why the skills and the envs are not judged, or an empty text."""

    facts: Any
    skills: FrozenSet[str]
    unchecked: str = ""


# CONSTANTS ---------------------------------------------------------------- #

REFERENCES = "references"
FORMS_OF_THE_PROFILE = (FORM_ENV, FORM_SKILL)

# HELPERS ---------------------------------------------------------------- #


def item_folder(target: AuditTarget, relative: str) -> Optional[str]:
    """Give the folder in which the placeholders of a text look first: the one of its item, or of the item's skill that holds it, or None for a text that is no part of a folder."""
    parts = Path(relative).parts
    if len(parts) < 4:
        return None
    depth = 5 if len(parts) > 5 and parts[3] == SKILLS_FIELD else 3
    return str(target.folder.joinpath(*parts[:depth]))


def without_profile(target: AuditTarget, engine_root: Path, reason: str) -> Known:
    """Give what is known of a module that no profile loads: its files and its scripts. Every skill and env that a document of it names counts as known."""
    texts = "\n".join(path.read_text(encoding="utf-8", errors="replace") for path in target.files((".json", *DOCUMENT_SUFFIXES)))
    scripts = declared_object(target.folder).get(SCRIPTS_FIELD)
    module = ModuleFacts(target.key, str(target.folder), scripts=scripts if isinstance(scripts, dict) else {})
    envs = SessionEnvs(dict.fromkeys(ENV_PATTERN.findall(texts), ""), frozenset())
    facts = SimpleNamespace(modules=(module,), envs=envs, places=SimpleNamespace(engine_root=str(engine_root)), wired_folder="")
    return Known(facts, frozenset(SKILL_PATTERN.findall(texts)), reason)


def known_of(context: AuditContext) -> Known:
    """Give what the placeholders of the module are judged by, from the session's profile with the module loaded and every feature of it on."""
    target, session = context.target, context.session
    if session is None:
        return without_profile(target, context.engine_root, f"the session's profile cannot be read: {context.session_problem}")
    with copy_profile(session, every_feature_entry(target)) as folder:
        resolved = resolve_copy(folder, session, context.engine_root, session.places.project_profile_folder)
        if target.key not in {module.key for module in resolved.modules}:
            return without_profile(target, context.engine_root, "the profile cannot load the module")
        facts = hand_phase_facts(resolved, context.engine_root, next(iter(session_brands(session)), ""))
        return Known(facts, frozenset(skill_names(resolved, facts)))


def problems_of(placeholder: Placeholder, target: AuditTarget, known: Known) -> List[str]:
    """Give what keeps a placeholder, or one inside the section that it includes, from being filled."""
    issues = Issues()
    facts = TextFacts("", target.key, "", "", item_folder(target, placeholder.path), dict.fromkeys(known.skills), known.facts)
    fill_placeholders(placeholder.match.group(0), facts, issues)
    return [issue.message for issue in issues]


def is_judged_here(placeholder: Placeholder) -> bool:
    """Tell whether a placeholder is filled in the module's own text. The files and scripts that an amendment names are those of the text it changes, which the wiring judges."""
    return placeholder.form in FORMS_OF_THE_PROFILE or Path(placeholder.path).parts[1] != AMENDMENTS_TYPE


# CORE - REFERENCES ---------------------------------------------------------------- #


def find_references(context: AuditContext) -> List[Finding]:
    """Report each placeholder of the module's content that names nothing, and say once when the skills and the envs could not be judged."""
    placeholders = [placeholder for placeholder in placeholders_of(context.target.folder) if is_judged_here(placeholder)]
    if not placeholders:
        return []
    known = known_of(context)
    found = [Finding(REFERENCES, placeholder.path, placeholder.line, problem) for placeholder in placeholders for problem in problems_of(placeholder, context.target, known)]
    if known.unchecked and any(placeholder.form in FORMS_OF_THE_PROFILE for placeholder in placeholders):
        found.append(Finding(REFERENCES, "", 0, f"the skills and the envs were not checked: {known.unchecked}"))
    return found
