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
from typing import Dict, Iterator, List, Optional, Tuple

from lib.names.system_paths import one_spelling
from lib.transcripts.model import (
    BackgroundTask,
    Call,
    Command,
    Cursor,
    FileRead,
    PendingUse,
    Prompt,
    Session,
    SkillUse,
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


@dataclass
class SkillListing:
    """The skills that the agent of a session sees: the characters of each one's entry by its name, and the working folders that the listings name."""

    sizes: Dict[str, int] = field(default_factory=dict)
    folders: List[str] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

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
# The fields of a call's result that name the background task it started and the file of the task's output.
TASK_ID_FIELD = "backgroundTaskId"
TASK_OUTPUT_FIELD = "backgroundOutputPath"
# The kind of a user entry's origin when the architect typed it. A task notification and another session's message have kinds of their own.
HUMAN_ORIGIN = "human"
# A command that the architect types is written into the prompt's text in this form.
COMMAND_NAME = re.compile(r"<command-name>/?([^<\s]+)</command-name>")
COMMAND_ARGS = re.compile(r"<command-args>(.*)</command-args>", re.DOTALL)
COMMAND_START = "<command-"
# A line without these bytes cannot hold an entry whose origin is the human's, so it is not parsed.
HUMAN_MARK = json.dumps(HUMAN_ORIGIN).encode("utf-8")
TAIL_BLOCK_BYTES = 1 << 20
SKILL_LISTING = "skill_listing"
# A line without these bytes cannot hold a listing of skills, so it is not parsed.
SKILL_LISTING_MARK = json.dumps(SKILL_LISTING).encode("utf-8")
# The weights of the four kinds of tokens in the weighted figure: Claude's list-price ratios, with an input token as 1.
TOKEN_WEIGHTS = TokenWeights(input=1, cache_write=1.25, cache_read=0.1, output=5)

# HELPERS ---------------------------------------------------------------- #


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


def origin_kind(holder: dict) -> Optional[str]:
    """Give the kind of the origin that an entry or an attachment states, or None when it states none."""
    origin = holder.get("origin")
    kind = origin.get("kind") if isinstance(origin, dict) else None
    return kind if isinstance(kind, str) else None


def may_be_from_human(entry: dict) -> bool:
    """Say whether an entry can be the human's: its origin is the human's or it states none, unlike a task notification or another session's message."""
    return origin_kind(entry) in (None, HUMAN_ORIGIN)


def content_text(content: object) -> Optional[str]:
    """Give the text of a message's content, a text or a list of blocks, or None when it is neither or holds a tool result."""
    if isinstance(content, str):
        return content
    if not isinstance(content, list) or any(isinstance(block, dict) and block.get("type") == "tool_result" for block in content):
        return None
    texts = [block["text"] for block in content if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)]
    return "\n".join(texts)


def user_text(entry: dict) -> Optional[str]:
    """Give the text of a user entry, whoever started it, or None for meta, a compact summary, a sidechain entry, or a tool result."""
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isCompactSummary") or entry.get("isSidechain"):
        return None
    message = entry.get("message")
    return content_text(message.get("content") if isinstance(message, dict) else None)


def prompt_text(entry: dict) -> Optional[str]:
    """Give the text of a user prompt, or None when the entry is not one: meta, a compact summary, a sidechain entry, a turn that no human started, or a tool result."""
    return user_text(entry) if may_be_from_human(entry) else None


def human_text(entry: dict) -> Optional[str]:
    """Give the text of a message marked as the human's, typed or queued while the agent worked, or None for any other entry."""
    if entry.get("type") != "attachment":
        return user_text(entry) if origin_kind(entry) == HUMAN_ORIGIN else None
    attachment = entry.get("attachment")
    if entry.get("isSidechain") or not isinstance(attachment, dict) or attachment.get("type") != "queued_command":
        return None
    return content_text(attachment.get("prompt")) if origin_kind(attachment) == HUMAN_ORIGIN else None


def as_typed(text: str) -> str:
    """Give a recorded command as the architect typed it, `/name` with its input, and any other text as it is."""
    command = COMMAND_NAME.search(text) if text.startswith(COMMAND_START) else None
    if command is None:
        return text
    args = COMMAND_ARGS.search(text)
    return f"/{command.group(1)} {args.group(1).strip() if args else ''}".rstrip()


def lines_from_end(path: Path) -> Iterator[bytes]:
    """Give the lines of a file from its last to its first, reading it from the end in blocks."""
    with path.open("rb") as handle:
        position = handle.seek(0, os.SEEK_END)
        # The pieces of the line whose start is not read yet, the latest piece first.
        pieces: List[bytes] = []
        while position:
            size = min(TAIL_BLOCK_BYTES, position)
            position -= size
            handle.seek(position)
            lines = handle.read(size).split(b"\n")
            if len(lines) > 1:
                yield lines.pop() + b"".join(reversed(pieces))
                yield from reversed(lines[1:])
                pieces = []
            pieces.append(lines[0])
        yield b"".join(reversed(pieces))


def input_text(inputs: dict, *keys: str) -> str:
    """Give the first of some fields of a tool's input or result that holds a text, or an empty text."""
    return next((inputs[key] for key in keys if isinstance(inputs.get(key), str)), "")


def skill_listing_in(entry: dict) -> Optional[dict]:
    """Give the listing of skills that an entry of the main session holds, or None when it holds none that can be read."""
    listing = entry.get("attachment")
    if entry.get("isSidechain") or not isinstance(listing, dict) or listing.get("type") != SKILL_LISTING:
        return None
    return listing if isinstance(listing.get("names"), list) and isinstance(listing.get("content"), str) else None


def listed_sizes(names: List[object], content: str) -> Dict[str, int]:
    """Give the characters of each skill's entry in the text of a listing, `- <name>: <description>` or `- <name> (<other name>): <description>`. An entry ends where that of the next name starts, since a description may span lines. A name with no entry has no characters."""
    starts: Dict[str, int] = {name: len(content) for name in names if isinstance(name, str)}
    position = 0
    for name in starts:
        entry = re.compile(rf"^- {re.escape(name)}(?: \([^)\n]*\))?(?=:|$)", re.MULTILINE).search(content, position)
        if entry is not None:
            starts[name], position = entry.start(), entry.end()
    ends = sorted({*starts.values(), len(content)})
    return {name: len(content[start : next((end for end in ends if end > start), start)].rstrip()) for name, start in starts.items()}


# CORE - FINDING TRANSCRIPTS ---------------------------------------------------------------- #


def session_transcripts(config_folder: Path) -> List[Path]:
    """Give the transcripts of the sessions of a configuration folder, the one written last first. An entry that is no file is left out."""
    files = filter(Path.is_file, (Path(config_folder) / PROJECTS_FOLDER).glob(f"*/*{TRANSCRIPT_SUFFIX}"))
    return sorted(files, key=lambda path: path.stat().st_mtime, reverse=True)


def worker_transcripts(path: Path) -> List[Path]:
    """Give the transcripts of a session's subagents, which sit in a folder named for the session."""
    return sorted((Path(path).with_suffix("") / SUBAGENTS_FOLDER).glob(f"*{TRANSCRIPT_SUFFIX}"))


def worker_transcript(path: Path, worker_id: str) -> Path:
    """Give the transcript of one subagent of a session, by the subagent's id."""
    return Path(path).with_suffix("") / SUBAGENTS_FOLDER / f"{AGENT_PREFIX}{worker_id}{TRANSCRIPT_SUFFIX}"


# CORE - READING TRANSCRIPTS ---------------------------------------------------------------- #


def add_prompt(reading: Reading, entry: dict, text: str, seconds: float) -> None:
    """Record a user prompt and make it the current one. A command the architect typed is a start of a skill."""
    reading.prompts += 1
    time = entry["timestamp"] if isinstance(entry.get("timestamp"), str) else ""
    reading.thread.prompts.append(Prompt(number=reading.prompts, text=text, time=time))
    command = COMMAND_NAME.search(text)
    if command:
        reading.thread.skills.append(SkillUse(command.group(1), reading.prompts, seconds))


def add_tool_use(reading: Reading, block: dict, seconds: float) -> None:
    """Record a tool call: the item its tool makes, and the pending use that waits for the result."""
    use_id, name = block.get("id"), str(block.get("name"))
    inputs = block["input"] if isinstance(block.get("input"), dict) else {}
    thread, prompt = reading.thread, reading.prompts
    path = one_spelling(input_text(inputs, "file_path")) if name == READ_TOOL else ""
    skill = input_text(inputs, "skill")
    written = input_text(inputs, "file_path", "notebook_path")
    background = inputs.get("run_in_background") is True
    if name == SKILL_TOOL and skill:
        thread.skills.append(SkillUse(skill, prompt, seconds))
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


def add_background_task(reading: Reading, entry: dict, seconds: float) -> None:
    """Record the background task that the result in a user entry tells of. A result that lacks its identifier or its output file, or has another type for one, records nothing."""
    result = entry.get("toolUseResult")
    if not isinstance(result, dict):
        return
    task_id, output_path = input_text(result, TASK_ID_FIELD), input_text(result, TASK_OUTPUT_FIELD)
    if task_id and output_path:
        reading.thread.background_tasks.append(BackgroundTask(task_id, output_path, reading.prompts, seconds))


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
        add_background_task(reading, entry, seconds)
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


def read_skill_listing(path: Path) -> SkillListing:
    """Read the skills that the agent of a session sees, empty when its transcript holds no listing. An initial listing is the whole one and replaces those before it, and any other adds to them."""
    found = SkillListing()
    with Path(path).open("rb") as handle:
        for line in handle:
            entry = parse_line(line) if SKILL_LISTING_MARK in line else None
            listing = skill_listing_in(entry) if entry is not None else None
            if entry is None or listing is None:
                continue
            if listing.get("isInitial"):
                found = SkillListing()
            found.sizes.update(listed_sizes(listing["names"], listing["content"]))
            if isinstance(entry.get("cwd"), str) and entry["cwd"] not in found.folders:
                found.folders.append(entry["cwd"])
    return found


def latest_prompt(path: Path) -> Optional[str]:
    """Give the newest message that the architect wrote, typed or queued, or None when there is none or the file cannot be read."""
    try:
        for line in lines_from_end(Path(path)):
            entry = parse_line(line) if HUMAN_MARK in line else None
            text = human_text(entry) if entry is not None else None
            if text is not None:
                return as_typed(text)
    except OSError:
        return None
    return None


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
