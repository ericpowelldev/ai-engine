"""The reader of Claude's session transcripts into the neutral model of `lib/transcripts/model.py`.

A session's transcript is `<config folder>/projects/<project>/<session id>.jsonl`, and the transcripts of its subagents are `<session id>/subagents/*.jsonl` beside it, each with a `.meta.json` file. Each line is one JSON entry.
The format is not documented, so every read is defensive: a line that does not parse is skipped, and a field that is missing counts as nothing.
A script loads this file through `lib/transcripts/readers.load_reader` from the place of a transcript reader that this module hands, so it imports nothing beside it by a relative import.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Tuple

from baseline.launching.launch_facts import CONFIG_FOLDER_VARIABLE_KEY
from lib.files.python_file import load_python_file
from lib.transcripts.model import (
    Call,
    Command,
    Cursor,
    FileRead,
    PendingUse,
    ProcedureUse,
    Prompt,
    Session,
    Thread,
    TokenWeights,
    ToolResult,
    WorkerLaunch,
    WrittenFile,
)

# TYPES ---------------------------------------------------------------- #


@dataclass
class Reading:
    """The state of one read: the thread it fills, the calls by message id, and what it carries from the cursor."""

    thread: Thread
    prompts: int
    pending: Dict[str, PendingUse]
    calls: Dict[str, Call] = field(default_factory=dict)
    last_key: str = ""
    first_call_message_id: Optional[str] = None


# CONSTANTS ---------------------------------------------------------------- #

LAUNCH_FACTS_FILE = Path(__file__).resolve().with_name("launch_facts.py")
PROJECTS_FOLDER = "projects"
SUBAGENTS_FOLDER = "subagents"
TRANSCRIPT_SUFFIX = ".jsonl"
META_SUFFIX = ".meta.json"
AGENT_PREFIX = "agent-"
SKILL_TOOL = "Skill"
READ_TOOL = "Read"
WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
COMMAND_TOOLS = ("Bash", "PowerShell")
LAUNCH_TOOLS = ("Agent", "Task")
UNKNOWN_TOOL = "(unknown)"
# The kind of a user entry's origin when the architect typed it. A task notification and another session's message have kinds of their own.
HUMAN_ORIGIN = "human"
# A command that the architect types is written into the prompt's text in this form.
COMMAND_NAME = re.compile(r"<command-name>/?([^<\s]+)</command-name>")
# The weights of the four kinds of tokens in the weighted figure: Claude's list-price ratios, with an input token as 1.
TOKEN_WEIGHTS = TokenWeights(input=1, cache_write=1.25, cache_read=0.1, output=5)

# HELPERS ---------------------------------------------------------------- #


def config_folder_variable() -> str:
    """Give the variable that names Claude's config folder, from the launch facts this module hands."""
    return load_python_file(LAUNCH_FACTS_FILE, "claude_launch_facts_of_reader").launch_facts()[CONFIG_FOLDER_VARIABLE_KEY]


def count_of(value: object) -> int:
    """Give a token count from a field that may be missing or malformed."""
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def seconds_of(timestamp: object) -> Optional[float]:
    """Give the seconds since the epoch of an entry's timestamp text, or None when it is no time."""
    if not isinstance(timestamp, str):
        return None
    try:
        return datetime.fromisoformat(timestamp.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def parse_line(line: bytes) -> Optional[dict]:
    """Give the JSON object a line holds, or None when it does not parse to an object."""
    try:
        entry = json.loads(line.decode("utf-8", errors="replace"))
    except ValueError:
        return None
    return entry if isinstance(entry, dict) else None


def entries_from(path: Path, offset: int) -> Tuple[List[Tuple[int, dict]], int]:
    """Give the parsed entries after a byte offset, each with the byte position of its line, and the new offset."""
    with path.open("rb") as handle:
        handle.seek(offset)
        data = handle.read()
    # A tail with no closing newline is a line still being written, so it is left for the next read.
    complete = data[: data.rfind(b"\n") + 1]
    entries: List[Tuple[int, dict]] = []
    position = offset
    for line in complete.split(b"\n")[:-1]:
        entry = parse_line(line)
        if entry is not None:
            entries.append((position, entry))
        position += len(line) + 1
    return entries, offset + len(complete)


def blocks_of(entry: dict) -> List[dict]:
    """Give the content blocks of an entry's message, or none when the content is not a list of blocks."""
    message = entry.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    return [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []


def result_chars(content: object) -> int:
    """Give the characters of a tool result's content, which is a text or a list of blocks."""
    if isinstance(content, str):
        return len(content)
    if isinstance(content, list):
        return sum(len(block["text"]) for block in content if isinstance(block, dict) and isinstance(block.get("text"), str))
    return 0


def call_of(message: dict, prompt: int = 0, timestamp: float = 0.0) -> Optional[Call]:
    """Give the call that an assistant message's usage describes, or None when it has no usage."""
    usage = message.get("usage")
    if not isinstance(usage, dict):
        return None
    return Call(
        model=message["model"] if isinstance(message.get("model"), str) else "",
        input_tokens=count_of(usage.get("input_tokens")),
        cache_write_tokens=count_of(usage.get("cache_creation_input_tokens")),
        cache_read_tokens=count_of(usage.get("cache_read_input_tokens")),
        output_tokens=count_of(usage.get("output_tokens")),
        prompt=prompt,
        message_id=message["id"] if isinstance(message.get("id"), str) else "",
        timestamp=timestamp,
    )


def is_from_human(entry: dict) -> bool:
    """Say whether an entry's origin is the human's, which is false for a kind such as a task notification or another session's message."""
    origin = entry.get("origin")
    kind = origin.get("kind") if isinstance(origin, dict) else None
    return not isinstance(kind, str) or kind == HUMAN_ORIGIN


def prompt_text(entry: dict) -> Optional[str]:
    """Give the text of a user prompt, or None when the entry is not one: meta, a compact summary, a sidechain entry, a turn that no human started, or a tool result."""
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isCompactSummary") or entry.get("isSidechain"):
        return None
    if not is_from_human(entry):
        return None
    message = entry.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return content
    if not isinstance(content, list) or any(isinstance(block, dict) and block.get("type") == "tool_result" for block in content):
        return None
    texts = [block["text"] for block in content if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)]
    return "\n".join(texts)


def input_text(inputs: dict, *keys: str) -> str:
    """Give the first of some input fields that holds a text, or an empty text."""
    return next((inputs[key] for key in keys if isinstance(inputs.get(key), str)), "")


def project_name(folder: Path) -> str:
    """Give the name of a working directory's project folder: each character that is no letter or digit becomes a dash."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(folder))


def newest(paths: List[Path]) -> Optional[Path]:
    """Give the most recently modified of some files, or None when there are none."""
    return max(paths, key=lambda path: path.stat().st_mtime) if paths else None


# CORE - FINDING TRANSCRIPTS ---------------------------------------------------------------- #


def projects_folder(environ: Mapping[str, str]) -> Path:
    """Give the folder that holds a project folder per working directory, from the config folder."""
    variable = config_folder_variable()
    config = environ.get(variable)
    if not config:
        raise ValueError(f"{variable} is not set. Set it to the config folder, or name the transcript.")
    return Path(config) / PROJECTS_FOLDER


def find_current_transcript(cwd: Path, environ: Optional[Mapping[str, str]] = None) -> Path:
    """Give the current session's transcript: the newest of the working directory's project folder, else the newest of all."""
    projects = projects_folder(os.environ if environ is None else environ)
    found = newest(list((projects / project_name(cwd)).glob(f"*{TRANSCRIPT_SUFFIX}")))
    found = found or newest(list(projects.glob(f"*/*{TRANSCRIPT_SUFFIX}")))
    if found is None:
        raise ValueError(f"No transcript is in {projects}. Name one.")
    return found


def find_session_transcript(config_folder: Path, session_id: str) -> Optional[Path]:
    """Give the transcript of a session by its id, searched in every project folder of a config folder, or None when there is none."""
    if not session_id or "/" in session_id or "\\" in session_id:
        return None
    return newest(list((Path(config_folder) / PROJECTS_FOLDER).glob(f"*/{session_id}{TRANSCRIPT_SUFFIX}")))


def worker_transcripts(path: Path) -> List[Path]:
    """Give the transcripts of a session's subagents, which sit in a folder named for the session."""
    return sorted((Path(path).with_suffix("") / SUBAGENTS_FOLDER).glob(f"*{TRANSCRIPT_SUFFIX}"))


def worker_transcript(path: Path, worker_id: str) -> Path:
    """Give the transcript of one subagent of a session, by the subagent's id."""
    return Path(path).with_suffix("") / SUBAGENTS_FOLDER / f"{AGENT_PREFIX}{worker_id}{TRANSCRIPT_SUFFIX}"


def session_id_of(path: Path) -> str:
    """Give the id of a session, which is its transcript file's stem."""
    return Path(path).stem


def session_start(path: Path) -> Optional[float]:
    """Give the start of a session as seconds since the epoch: the time of the first entry that carries one, or None when none does."""
    entries, _ = entries_from(Path(path), 0)
    return next((seconds for seconds in (seconds_of(entry.get("timestamp")) for _, entry in entries) if seconds is not None), None)


# CORE - READING TRANSCRIPTS ---------------------------------------------------------------- #


def add_prompt(reading: Reading, entry: dict, text: str, seconds: float) -> None:
    """Record a user prompt and make it the current one. A command the user typed is a start of a procedure."""
    reading.prompts += 1
    time = entry["timestamp"] if isinstance(entry.get("timestamp"), str) else ""
    reading.thread.prompts.append(Prompt(number=reading.prompts, text=text, time=time))
    command = COMMAND_NAME.search(text)
    if command:
        reading.thread.procedures.append(ProcedureUse(command.group(1), reading.prompts, seconds))


def add_tool_use(reading: Reading, block: dict, seconds: float) -> None:
    """Record a tool call: the item its tool makes, and the pending use that waits for the result."""
    use_id, name = block.get("id"), str(block.get("name"))
    inputs = block["input"] if isinstance(block.get("input"), dict) else {}
    thread, prompt = reading.thread, reading.prompts
    path = input_text(inputs, "file_path") if name == READ_TOOL else ""
    skill = input_text(inputs, "skill")
    written = input_text(inputs, "file_path", "notebook_path")
    background = inputs.get("run_in_background") is True
    if name == SKILL_TOOL and skill:
        thread.procedures.append(ProcedureUse(skill, prompt, seconds))
    elif name == READ_TOOL and path:
        thread.file_reads.append(FileRead(path, prompt, seconds))
    elif name in WRITE_TOOLS and written:
        thread.written_files.append(WrittenFile(written, name, prompt, seconds))
    elif name in COMMAND_TOOLS and isinstance(inputs.get("command"), str):
        thread.commands.append(Command(inputs["command"], name, prompt, seconds, background))
    elif name in LAUNCH_TOOLS and isinstance(use_id, str):
        thread.launches.append(WorkerLaunch(use_id, prompt, seconds))
    if isinstance(use_id, str):
        reading.pending[use_id] = PendingUse(name, path, prompt, seconds, background)


def add_assistant(reading: Reading, entry: dict, position: int, seconds: float) -> None:
    """Record an assistant entry: its call, which replaces an earlier one of the same message id, and its tool calls."""
    message = entry["message"] if isinstance(entry.get("message"), dict) else {}
    call = call_of(message, reading.prompts, seconds)
    if call is not None:
        key = call.message_id or f"position-{position}"
        reading.calls[key] = call
        reading.last_key = key
        if reading.first_call_message_id is None:
            reading.first_call_message_id = call.message_id
    for block in blocks_of(entry):
        if block.get("type") == "tool_use":
            add_tool_use(reading, block, seconds)


def add_tool_results(reading: Reading, entry: dict, seconds: float) -> None:
    """Record each tool result of a user entry, and settle the pending call it answers."""
    for block in blocks_of(entry):
        if block.get("type") == "tool_result" and isinstance(block.get("tool_use_id"), str):
            use = reading.pending.pop(block["tool_use_id"], None) or PendingUse(UNKNOWN_TOOL, "", reading.prompts)
            reading.thread.tool_results.append(ToolResult(use.tool, result_chars(block.get("content")), use.prompt, use.path, seconds))


def add_entry(reading: Reading, position: int, entry: dict) -> None:
    """Record one entry of a transcript."""
    kind = entry.get("type")
    seconds = seconds_of(entry.get("timestamp")) or 0.0
    reading.thread.last_timestamp = max(reading.thread.last_timestamp, seconds)
    if kind == "assistant":
        add_assistant(reading, entry, position, seconds)
    elif kind == "user":
        text = prompt_text(entry)
        if text is not None:
            add_prompt(reading, entry, text, seconds)
        add_tool_results(reading, entry, seconds)
    elif kind == "system" and "compact" in str(entry.get("subtype")):
        reading.thread.compactions += 1


def finish_reading(reading: Reading, cursor: Cursor, offset: int) -> Tuple[Thread, Cursor]:
    """Close a read: set the calls and the replaced call on the thread, and build the new cursor."""
    thread = reading.thread
    thread.calls = list(reading.calls.values())
    last_call, last_message_id = cursor.last_call, cursor.last_message_id
    if thread.calls:
        first = reading.first_call_message_id
        if first and first == cursor.last_message_id:
            thread.replaces_call = cursor.last_call
        last_call = reading.calls[reading.last_key]
        last_message_id = last_call.message_id
    return thread, Cursor(offset, reading.prompts, last_message_id, last_call, reading.pending)


def read_increment(path: Path, cursor: Cursor) -> Tuple[Thread, Cursor]:
    """Read a transcript from a cursor. The thread holds only what this read added. A file shorter than the cursor's offset is read again from the start."""
    path = Path(path)
    if cursor.offset > path.stat().st_size:
        cursor = Cursor()
    entries, offset = entries_from(path, cursor.offset)
    reading = Reading(Thread(name=path.stem), cursor.prompts, dict(cursor.pending))
    for position, entry in entries:
        add_entry(reading, position, entry)
    return finish_reading(reading, cursor, offset)


def read_thread(path: Path) -> Thread:
    """Read one whole transcript. Entries that share a message id are one call, and the last one's usage counts."""
    return read_increment(path, Cursor())[0]


def read_worker_meta(path: Path) -> dict:
    """Read the metadata of a subagent's transcript from the `.meta.json` file beside it, or give an empty dict when it is missing or not an object."""
    path = Path(path)
    meta_path = path.with_name(path.stem + META_SUFFIX)
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return {}
    return meta if isinstance(meta, dict) else {}


def read_worker(path: Path) -> Thread:
    """Read a subagent's transcript, and set its agent type and launch id from its metadata."""
    thread = read_thread(path)
    meta = read_worker_meta(path)
    thread.agent_type = meta["agentType"] if isinstance(meta.get("agentType"), str) else ""
    thread.launch_id = meta["toolUseId"] if isinstance(meta.get("toolUseId"), str) else ""
    return thread


def read_session(path: Path) -> Session:
    """Read a session's transcript and its subagents' transcripts. Raises ValueError when the session made no model call."""
    main = read_thread(path)
    if not main.calls:
        raise ValueError(f"{path} holds no assistant entry with usage, so there is nothing to measure.")
    workers = [thread for thread in map(read_worker, worker_transcripts(path)) if thread.calls]
    return Session(main=main, workers=workers)
