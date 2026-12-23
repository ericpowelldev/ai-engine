"""The audit `engine_words`: a word in a document, a comment, or a docstring that stands in place of the engine's own word for a concept, a word that tells the history of a thing or what is planned for it, and words of an older form that something still serves, in a name of the code too."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Dict, Iterator, List, NamedTuple, Sequence, Tuple

from baseline.file_names import CHANGELOG_FILE_NAME

from .document_text import lines_outside_fences
from .findings import Finding, excerpt
from .files import CODE_SUFFIXES, read_lines, relative_name
from .neutral_parts import SHARED_WIRING_FOLDER, WIRING_FOLDER
from .python_code import PYTHON_SUFFIX, SEPARATOR_MARK, docstring_nodes, nodes_of, parse_python, python_texts

# TYPES ---------------------------------------------------------------- #


class OtherWord(NamedTuple):
    """One way to name a concept with another word than the engine's: its pattern, the engine's word, and whether it is a word of a brand's product, which the parts of a brand may use."""

    pattern: str
    engine_word: str
    is_of_a_product: bool = False

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "engine_words"

# The words used in place of a term of the engine, each with that term. A pattern is matched as whole words, whatever the case.
OTHER_WORDS = (
    # Left out: an account of a machine, the prompts of a session, and a part of the code that uses another.
    OtherWord(r"(?<!variable of )(?:the|an?|each|every|any|for|by|lets?|our) users?(?:'s)?(?! (?:account|entry|environment|folder|names?|of|prompts?|running|variables?)\b)(?!'s (?:account|entry|names?|prompts?)\b)|end[- ]users?", "architect"),
    OtherWord(r"(?:the|an?|each|every) (?:administrator|admin|developer|profile author|module author)s?(?! (?:accounts?|credentials?|keys?|passwords?|secrets?|tokens?)\b)", "architect"),
    OtherWord(r"(?:AI )?assistants?|chat-?bots?|LLMs?|language models?", "agent", is_of_a_product=True),
    OtherWord(r"(?:re-?)?compil(?:e|es|ed|ing|ation) (?:of )?(?:the |a |an |each |every |its |all )?(?:modules?|profiles?|plug-?ins?|content|texts?|sessions?|folders?|brands?)", "wire"),
    OtherWord(r"(?:re-?)?(?:build|builds|built|building|deploys?|deployed|deploying) (?:of )?(?:the |a |an |each |every |its )?(?:profiles?|wired folders?)", "wire"),
    OtherWord(r"(?:build|built|compiled|deployed|deployment|generated|output) (?:folder|directory)", "wired folder"),
    OtherWord(r"plug-?ins?", "module", is_of_a_product=True),
    OtherWord(r"(?:built-?in|bundled|core|default|shipped|standard) modules?", "stock module"),
    OtherWord(r"(?:built-?in|default|root|standard) profiles?(?! names?\b)", "engine's own profile"),
    OtherWord(r"profile regist(?:ry|er)|regist(?:ry|er) of (?:the )?profiles|registered profiles?", "known profiles"),
    OtherWord(r"(?:profile|module) presets?|presets? of (?:options|settings)", "profile"),
    OtherWord(r"content (?:types?|kinds?|categor(?:y|ies))|types? of content", "content-type"),
    OtherWord(r"feature (?:flags?|toggles?)|toggles?", "feature, with its switch"),
    OtherWord(r"env vars?|environment files?", "env"),
    OtherWord(r"(?:loading|module) (?:order|sequence)|load sequence", "load order"),
    OtherWord(r"(?:payloads?|contracts?) (?:between|of) (?:the )?modules|(?:module|hand-?over|hand-?off) (?:contracts?|payloads?|schemas?)", "handed form"),
    OtherWord(r"hand-overs?|handovers?|hand-offs?", "handoff"),
    OtherWord(r"(?:build|compile|compilation|wiring) (?:errors?|failures?|problems?|warnings?)", "wiring issue"),
    OtherWord(r"character limits?|(?:hard|soft) limits? (?:of|on) (?:the |a |an |each )?(?:characters?|content|texts?)", "soft cap or hard cap"),
    OtherWord(r"(?:wiring|phase) (?:callbacks?|functions?)", "connector"),
    OtherWord(r"(?:text|content|skill) (?:overrides?|patch(?:es)?)", "amendment"),
    OtherWord(r"slash[- ]commands?", "skill", is_of_a_product=True),
    OtherWord(r"work-?flows?", "flow", is_of_a_product=True),
    OtherWord(r"process (?:directory|repo(?:sitory)?)|(?:profiles|modules) (?:repo(?:sitory)?|workspace)", "process folder"),
)

# The words that tell what a thing was or will be. What a session, a file, or a watcher no longer does is how it works, so "no longer" is none of them.
HISTORY_WORDS = (
    r"previously|formerly|originally|historically",
    r"used to (?:be|call|come|have|hold|live|mean|return|run|sit|take|work)",
    r"(?:was|were|been) (?:renamed|moved here|introduced|superseded)|(?:was|were) (?:once|called|named) (?:called|named|before|earlier)|(?:has|have) been (?:replaced|moved to|added in)|renamed from",
    r"(?:in|since|until|before|from) (?:an?|the) (?:earlier|future|later|older|previous|next|coming) (?:release|version)|as of version|since version",
    r"for now|for the time being|in the past|in the future|until recently|from now on|not yet (?:built|done|implemented|supported|written)",
    r"(?:will|shall) (?:later |soon |then )?be (?:added|changed|dropped|extended|implemented|moved|removed|renamed|replaced|supported)|to be (?:added|implemented|supported) later|coming soon|work in progress",
)

CODE_SPAN = re.compile(r"`[^`\n]*`")

# Stands in a judged line for a character of a code span, which names a thing and is no word of the text.
CODE_CHARACTER = "\u00b7"

# What a thing of the engine is written in, and what it is named by. An older form of the thing differs in one of the two.
WRITTEN_FORM = r"(?:api|convention|form|format|layout|notation|schema|shape|signature|spelling|style|syntax|way|wording)s?"
NAMED_FORM = r"(?:alias|command|field|key|name|option|setting|switch|synonym|word)(?:es|s)?"
FORM = rf"(?:{WRITTEN_FORM}|{NAMED_FORM})"

# Who relies on an older form.
SETUPS = r"(?:brand|caller|config(?:uration)?|content|install(?:ation(?! of\b)|s)?|module|process folder|profile|project|setup)s?"
OLDER_USERS = rf"(?:{SETUPS}|(?:file|folder|item|machine|script|text|version)s)"
OLDER = r"(?:old|older|former|outdated|pre-?existing)"
BEFORE = r"(?:earlier|previous|prior)"
MADE = r"(?:built|created|made|saved|set up|stored|wired|written)"
CHANGED = r"(?:converted|migrated|moved over|renamed)"

# The words of an older form of something and of what still serves it. Something old alone is none of them, such as an old text, an old Python, or the previous log.
OLDER_FORM_WORDS = (
    r"legacy|deprecat(?:ed?|es|ion)|obsolete|old-(?:style|fashioned)|grandfathered|phased out|pre-v?\d[\w.]*",
    r"back-?wards?[- ]compat(?:ib(?:le|ility))?|back-?compat|compat|for (?:\w+ )?compatibility|compatib(?:le|ility) with (?:the |an? )?(?:old|older|earlier|former|previous|prior|existing) \w+|(?:keeps?|kept|stays?|remains?) compatible",
    r"compat(?:ibility)? (?:alias|branch|code|layer|mode|name|path|shim)(?:es|s)?|(?<!no )shims?",
    rf"{OLDER}(?: \w+)? {FORM}|{BEFORE} {WRITTEN_FORM}|(?:its|their) {BEFORE} {NAMED_FORM}|original (?:{WRITTEN_FORM}|key|name|option)|{OLDER} and (?:the )?new(?:er)? {FORM}",
    rf"support for (?:the |an? )?(?:first|initial|other|second) {FORM}|(?:accept|allow|handle|know|read|support|take|understand)s? both (?:the )?(?:\w+ )?{FORM}|both (?:the )?(?:forms|formats|layouts|notations|shapes|spellings|styles|syntaxes) (?:are|count|still|stay|work)",
    rf"(?:accept|allow|for|handle|help|honou?r|keep|let|read|serve|so|support|that|understand|with)(?:s|ed|ing)? (?:the |any |all |an? )?(?:{OLDER} (?:\w+ )?|{BEFORE} (?:engine )?(?=versions?\b)){OLDER_USERS}|(?:older|former|outdated) (?:\w+ )?{OLDER_USERS}|old {SETUPS}(?! folders?\b)",
    rf"existing (?:\w+ )?{OLDER_USERS} (?:\w+ )?(?:continues?|do(?:es)? not|goe?s?|keeps?|needs? no|still|works?)",
    rf"{SETUPS} (?:(?:that|which) (?:is |are |was |were )?)?{MADE} before (?!(?:\w+ )?(?:launch|run|session|start|wiring)\b)|{MADE} (?:with|by|for|under|before) version \d|{MADE} (?:last|past) (?:month|release|year)|(?:{MADE}|{FORM}) (?:against|before|by|for|in|of|under|with) (?:an? |any |the (?!old version\b))?(?:{OLDER}|{BEFORE}) (?:engine|release|version|{WRITTEN_FORM})s?",
    rf"{OLDER_USERS} (?:(?:that|which|may|might|can|could) )?(?:still (?:has|have|holds?|says?|states?|uses?|writes?)|predates?)|predates? (?:the|this|version)|from before (?:the|this|version)|(?:last|past) (?:month|release|version|year)(?:'s)? (?:\w+ )?{OLDER_USERS}",
    rf"until (?:\w+ ){{1,3}}(?:is|are|has|have)(?: been)? (?:{CHANGED}|updated)|(?:has|have|is|are) (?:not )?(?:been )?{CHANGED}(?: \w+)? yet|not yet {CHANGED}|(?:was|were) (?:called|known as|named|spelled|written) [^.,;]{{1,40}} (?:before|earlier)",
    r"still (?:accept(?:s|ed)?|honou?r(?:s|ed)?|recogni[sz](?:es|ed)|support(?:s|ed)?|understands?|understood)|(?:remains?|stays?) (?:accepted|supported|understood)",
    rf"(?:{FORM}|{CODE_CHARACTER})[^.;]{{0,30}} (?:still (?:allowed|counts?|valid|works?)|(?:remains?|stays?) valid)",
    rf"(?:renamed|retired|superseded) {NAMED_FORM}|(?:v\d|version (?:\d+|one|two)) (?:{WRITTEN_FORM}|profiles?|modules?)",
)

# What stands before the words of an older form in a statement that nothing serves one.
DENIAL = re.compile(r"\b(?:no|nor|not|nothing|never|without)\b[^.;:]*$", re.IGNORECASE)

# The code and the documents of the audits, which look for an older form, and what they call it.
AUDITS_PLACE = "audits"
AUDITED_FORM = "older form"

# The words of a name in code: at each underscore and before each capital that a small letter leads to.
NAME_BREAK = re.compile(r"_+|(?<=[a-z0-9])(?=[A-Z])")

# A document that records history by design.
HISTORY_DOCUMENTS = (CHANGELOG_FILE_NAME,)

# What a line says where it speaks of a brand's module, whose product has words of its own.
AGENT_MODULE = "agent module"

# The modules of the brands, which may use the words of their products anywhere.
BRAND_MODULE_PREFIX = "agent-"

COMMENT_START = "#"

# HELPERS ---------------------------------------------------------------- #


def as_words(pattern: str) -> "re.Pattern[str]":
    """Compile a pattern so that it matches whole words, whatever the case."""
    return re.compile(rf"(?<![\w-])(?:{pattern})(?![\w-])", re.IGNORECASE)


WORDS = tuple((as_words(word.pattern), word) for word in OTHER_WORDS)
HISTORY_PATTERN = as_words("|".join(HISTORY_WORDS))
OLDER_FORM_PATTERN = as_words("|".join(OLDER_FORM_WORDS))


def without_code(line: str) -> str:
    """Blank each code span of a line, so that every other word stays at its place."""
    return CODE_SPAN.sub(lambda span: CODE_CHARACTER * len(span.group(0)), line)


def named_in_code(tree: ast.AST) -> Iterator[Tuple[int, str]]:
    """Give the line and the name of each thing that a Python file names: a function, a class, a parameter, and what a value is kept under."""
    for node in nodes_of(tree):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node.lineno, node.name
        elif isinstance(node, ast.arg):
            yield node.lineno, node.arg
        elif isinstance(node, (ast.Attribute, ast.Name)) and isinstance(node.ctx, ast.Store):
            yield node.lineno, node.attr if isinstance(node, ast.Attribute) else node.id


def said_in_code(tree: ast.AST) -> List[Tuple[int, str]]:
    """List the line and the text of each string of several words in a Python file, docstrings left out, which is what the code says to someone."""
    skipped = docstring_nodes(tree)
    return [(node.lineno, node.value) for node in nodes_of(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and " " in node.value.strip() and id(node) not in skipped]


def shell_texts(lines: Sequence[str]) -> List[Tuple[int, str]]:
    """List the comment lines of a shell script."""
    return [(number, line) for number, line in enumerate(lines, start=1) if line.lstrip().startswith(COMMENT_START) and SEPARATOR_MARK not in line]


def texts_of(path: Path, lines: Sequence[str]) -> List[Tuple[int, str]]:
    """List the number and the text of each line of a file that a person reads as prose."""
    if path.suffix not in CODE_SUFFIXES:
        return lines_outside_fences(lines)
    return python_texts(path, lines) if path.suffix == PYTHON_SUFFIX else shell_texts(lines)


def is_of_a_brand(folder: Path, path: Path) -> bool:
    """Tell whether a file belongs to a brand: to its agent module, or to a feature's wiring for it."""
    parts = path.relative_to(folder).parts
    wirings = [parts[place + 1] for place, part in enumerate(parts[:-1]) if part == WIRING_FOLDER]
    return any(part.startswith(BRAND_MODULE_PREFIX) for part in (folder.name, *parts[:-1])) or any(name != SHARED_WIRING_FOLDER for name in wirings if "." not in name)

# CORE - ENGINE WORDS ---------------------------------------------------------------- #


def word_problems(line: str, may_use_product_words: bool, may_name_the_form: bool = False) -> List[Tuple[int, str]]:
    """List where a line uses a word in place of the engine's, a word of history, or words of an older form, with what is wrong."""
    text = without_code(line)
    found = [
        (match.start(), f"says \"{match.group(0)}\" in place of the engine's own word, {word.engine_word}")
        for pattern, word in WORDS
        if not (word.is_of_a_product and (may_use_product_words or AGENT_MODULE in line))
        for match in pattern.finditer(text)
    ]
    found.extend(older_form_problems(text, may_name_the_form))
    found.extend((match.start(), f"tells what was or will be, with \"{match.group(0)}\"") for match in HISTORY_PATTERN.finditer(text))
    return sorted(found)


def said_problems(path: Path) -> List[Tuple[int, str, str]]:
    """List the line and the text of each string in a Python file that speaks of an older form, with what is wrong."""
    texts = [(number, " ".join(without_code(text).split())) for number, text in said_in_code(parse_python(path))]
    return [(number, excerpt(text, start), problem) for number, text in texts for start, problem in older_form_problems(text, False)]


def is_of_the_audits(folder: Path, path: Path) -> bool:
    """Tell whether a file is a part of the audits or of their documents, by its name or by a folder it sits in."""
    return AUDITS_PLACE in path.relative_to(folder).with_suffix("").parts


def older_form_problems(text: str, may_name_the_form: bool) -> List[Tuple[int, str]]:
    """List where a text speaks of an older form of something, with what is wrong, but not where it says that nothing serves one, or where it only names what the audits look for and may."""
    matches = [match for match in OLDER_FORM_PATTERN.finditer(text) if not DENIAL.search(text[: match.start()])]
    return [(match.start(), f"speaks of an older form, with \"{match.group(0)}\"") for match in matches if not (may_name_the_form and AUDITED_FORM in match.group(0).lower())]


def name_findings(path: Path, label: str, may_name_the_form: bool) -> List[Finding]:
    """Report each name in the code of a Python file that speaks of an older form, once for each name."""
    first_lines: Dict[str, int] = {}
    for number, name in named_in_code(parse_python(path)):
        first_lines.setdefault(name, number)
    return [
        Finding(AUDIT_NAME, label, number, f"the name `{name}` {problem}")
        for name, number in sorted(first_lines.items(), key=lambda item: item[1])
        for _start, problem in older_form_problems(NAME_BREAK.sub(" ", name), may_name_the_form)
    ]


def engine_word_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each word in the documents, the comments, and the docstrings of the files that stands for a word of the engine, that tells history or a plan, or that speaks of an older form, the last also in the names and the texts of the code, with each path relative to the folder. A document that records history by design is left out."""
    findings: List[Finding] = []
    for path in map(Path, files):
        if path.name in HISTORY_DOCUMENTS:
            continue
        label, lines, of_a_brand, of_the_audits = relative_name(folder, path), read_lines(path), is_of_a_brand(folder, path), is_of_the_audits(folder, path)
        findings.extend(
            Finding(AUDIT_NAME, label, number, f"the line {problem}: \"{excerpt(text, start)}\"")
            for number, text in texts_of(path, lines)
            for start, problem in word_problems(text, of_a_brand, of_the_audits)
        )
        if path.suffix == PYTHON_SUFFIX:
            findings.extend(name_findings(path, label, of_the_audits))
            findings.extend(Finding(AUDIT_NAME, label, number, f"the text in the code {problem}: \"{shown}\"") for number, shown, problem in (() if of_the_audits else said_problems(path)))
    return findings
