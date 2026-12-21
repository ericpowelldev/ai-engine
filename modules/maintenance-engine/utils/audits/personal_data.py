"""The audit `personal_data`: each line of the engine's text files, fixtures included, that names a person, an address of mail, or an account."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional

from lib.audits.findings import Finding
from lib.audits.inventory import read_lines
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files
relative_name = engine_files.relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "personal_data"

# The domains reserved for examples and tests, where a made-up address names nobody.
RESERVED_DOMAINS = frozenset({"example.com", "example.net", "example.org"})
RESERVED_TOP_LEVELS = frozenset({"example", "invalid", "localhost", "test"})

# The user name that a remote address of git uses for every account.
SHARED_REMOTE_USER = "git"

EMAIL_PATTERN = re.compile(r"(?<![\w.%+-])([A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")
REMOTE_USER_PATTERN = re.compile(r"\b[A-Za-z][A-Za-z0-9+.-]*://([^/\s@:'\"]+)(?::[^/\s@'\"]*)?@[^\s/'\"]+")
HOSTED_ACCOUNT_PATTERN = re.compile(r"(?:github\.com|gitlab\.com|bitbucket\.org)[/:]([A-Za-z0-9_.-]+)/")
NAME_LABEL_PATTERN = re.compile(r"\b(?:Author|Authored by|Co-authored-by|Signed-off-by|Maintainer|Copyright(?: \(c\))?(?: \d{4})?)\b:?\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)+)")
NAME_KEY_PATTERN = re.compile(r"\"(?:author|maintainer|owner|contributors?)\"\s*:\s*\"[^\"]+\"")

# HELPERS ---------------------------------------------------------------- #


def is_reserved_domain(domain: str) -> bool:
    """Tell whether a domain is reserved for examples: one of the reserved domains, under one, or under a reserved top level."""
    lowered = domain.lower()
    return lowered.rsplit(".", 1)[-1] in RESERVED_TOP_LEVELS or any(lowered == name or lowered.endswith(f".{name}") for name in RESERVED_DOMAINS)


def mail_finding(line: str) -> Optional[str]:
    """Give the message for an address of mail on the line that is neither at a reserved domain nor the shared remote user, or None."""
    for address in EMAIL_PATTERN.findall(line):
        user, domain = address.split("@", 1)
        if not is_reserved_domain(domain) and user != SHARED_REMOTE_USER:
            return "an address of mail"
    return None


def remote_finding(line: str) -> Optional[str]:
    """Give the message for a user name in a remote address on the line, or None."""
    users = [user for user in REMOTE_USER_PATTERN.findall(line) if user != SHARED_REMOTE_USER]
    if users:
        return "a user name in a remote address"
    if HOSTED_ACCOUNT_PATTERN.search(line):
        return "an account name in the address of a hosted repository"
    return None


def name_finding(line: str) -> Optional[str]:
    """Give the message for a person's name after an author label, or in an author key, on the line, or None."""
    if NAME_LABEL_PATTERN.search(line) or NAME_KEY_PATTERN.search(line):
        return "a person's name"
    return None


def messages_of(line: str) -> List[str]:
    """Give what the line names of a person: each kind once."""
    stripped = REMOTE_USER_PATTERN.sub(" ", line)
    found = (remote_finding(line), mail_finding(stripped), name_finding(line))
    return [message for message in found if message]


# CORE - PERSONAL DATA ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each line of the engine's text files, fixtures included, that names a person, an address of mail, or an account."""
    findings: List[Finding] = []
    for path in list_engine_files(context.root, with_fixtures=True, limits=context.limits):
        for number, line in enumerate(read_lines(path), start=1):
            findings.extend(Finding(AUDIT_NAME, relative_name(context.root, path), number, message) for message in messages_of(line))
    return findings
