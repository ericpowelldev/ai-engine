"""The neutral model of a session's transcript, which a reader of one brand's transcripts fills.

It holds the data classes and the pure functions over them: the parent prompt of a worker, the token counts of calls with their weighted figure, and the peak context. It reads nothing.
The weights of the four kinds of tokens in the weighted figure are an argument: a transcript reader states its brand's weights, and every kind counts alike when it states none.
Every item that happens during a prompt carries `prompt`, the number of the user prompt that was current when it happened: prompts are numbered from 1, and 0 means before the first prompt.
Every item with a `timestamp` holds seconds since the epoch, and 0 when its entry carries no time.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Sequence

# TYPES ---------------------------------------------------------------- #


@dataclass
class Call:
    """One model call: its model, the tokens of its four kinds, the prompt it belongs to, and when it was made."""

    model: str
    input_tokens: int
    cache_write_tokens: int
    cache_read_tokens: int
    output_tokens: int
    prompt: int = 0
    message_id: str = ""
    timestamp: float = 0.0

    @property
    def context(self) -> int:
        """The context the call carried: everything it read, wrote to the cache, or sent as input."""
        return self.input_tokens + self.cache_write_tokens + self.cache_read_tokens


@dataclass
class ToolResult:
    """One tool result: the tool that made it, the characters of its content, the file path of a read, and when the result came."""

    tool: str
    chars: int
    prompt: int = 0
    path: str = ""
    timestamp: float = 0.0


@dataclass
class FileRead:
    """One call of the tool that reads a file, recorded when the call is made."""

    path: str
    prompt: int = 0
    timestamp: float = 0.0


@dataclass
class ProcedureUse:
    """One start of a procedure, by the agent or by the architect."""

    name: str
    prompt: int = 0
    timestamp: float = 0.0


@dataclass
class Prompt:
    """One user prompt: its number, its text, and its timestamp text (empty when it has none)."""

    number: int
    text: str
    time: str


@dataclass
class WrittenFile:
    """A file that a tool call that writes or edits names. A file written by a shell command is not seen."""

    path: str
    tool: str
    prompt: int = 0
    timestamp: float = 0.0


@dataclass
class Command:
    """One call of a shell tool, and whether it asked to run in the background."""

    text: str
    tool: str
    prompt: int = 0
    timestamp: float = 0.0
    background: bool = False


@dataclass
class WorkerLaunch:
    """One call of the tool that starts a worker, by the id of the call."""

    tool_use_id: str
    prompt: int
    timestamp: float = 0.0


@dataclass
class PendingUse:
    """A tool call whose result has not been read yet."""

    tool: str
    path: str
    prompt: int
    timestamp: float = 0.0
    background: bool = False


@dataclass
class Cursor:
    """Everything an incremental read carries from one read to the next."""

    offset: int = 0
    prompts: int = 0
    last_message_id: str = ""
    last_call: Optional[Call] = None
    pending: Dict[str, PendingUse] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Give the cursor as a dict of JSON types only."""
        return {
            "offset": self.offset,
            "prompts": self.prompts,
            "last_message_id": self.last_message_id,
            "last_call": asdict(self.last_call) if self.last_call is not None else None,
            "pending": {use_id: asdict(use) for use_id, use in self.pending.items()},
        }

    @classmethod
    def from_dict(cls, data: object) -> Cursor:
        """Rebuild a cursor from `to_dict` output. Anything that is not a well-formed dict gives a fresh cursor."""
        try:
            return _cursor_from_dict(data)
        except (KeyError, TypeError, ValueError):
            return cls()


@dataclass
class Tokens:
    """The model calls of some threads, with their tokens of each of the four kinds added up."""

    calls: int = 0
    input_tokens: int = 0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0
    output_tokens: int = 0

    def weighted(self, weights: TokenWeights) -> float:
        """Give the tokens counted by the weights of their four kinds."""
        return (
            self.input_tokens * weights.input
            + self.cache_write_tokens * weights.cache_write
            + self.cache_read_tokens * weights.cache_read
            + self.output_tokens * weights.output
        )


@dataclass(frozen=True)
class TokenWeights:
    """The weights of a model call's four kinds of tokens in a weighted figure, with every kind counted alike unless a transcript reader states its own."""

    input: float = 1
    cache_write: float = 1
    cache_read: float = 1
    output: float = 1

    @property
    def text(self) -> str:
        """The weights as one line of text, by kind."""
        return f"input {self.input}, cache write {self.cache_write}, cache read {self.cache_read}, output {self.output}"


@dataclass
class Thread:
    """One transcript: the main session's, or one worker's. A worker's thread names its agent type and the id of the launch that started it."""

    name: str
    calls: List[Call] = field(default_factory=list)
    tool_results: List[ToolResult] = field(default_factory=list)
    file_reads: List[FileRead] = field(default_factory=list)
    procedures: List[ProcedureUse] = field(default_factory=list)
    prompts: List[Prompt] = field(default_factory=list)
    written_files: List[WrittenFile] = field(default_factory=list)
    commands: List[Command] = field(default_factory=list)
    launches: List[WorkerLaunch] = field(default_factory=list)
    compactions: int = 0
    agent_type: str = ""
    launch_id: str = ""
    replaces_call: Optional[Call] = None
    last_timestamp: float = 0.0

    @property
    def model(self) -> str:
        """The model of the thread's first call, or an empty text when it made none."""
        return self.calls[0].model if self.calls else ""


@dataclass
class Session:
    """A session: the main thread and the threads of its workers."""

    main: Thread
    workers: List[Thread] = field(default_factory=list)


# HELPERS ---------------------------------------------------------------- #


def _whole_number(value: object) -> int:
    """Give a count from a stored field: a whole number, with a negative one clamped to 0."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError("a whole number is needed")
    return max(value, 0)


def _seconds_of_field(value: object) -> float:
    """Give a time from a stored field: a number of seconds, never below 0."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise TypeError("a number is needed")
    return max(float(value), 0.0)


def _text_of(value: object) -> str:
    """Give a stored text field."""
    if not isinstance(value, str):
        raise TypeError("a text is needed")
    return value


def _call_from_dict(data: object) -> Call:
    """Build a call from its stored dict. Raises when a field is missing or of the wrong type."""
    if not isinstance(data, dict):
        raise TypeError("a dict is needed")
    return Call(
        model=_text_of(data["model"]),
        input_tokens=_whole_number(data["input_tokens"]),
        cache_write_tokens=_whole_number(data["cache_write_tokens"]),
        cache_read_tokens=_whole_number(data["cache_read_tokens"]),
        output_tokens=_whole_number(data["output_tokens"]),
        prompt=_whole_number(data["prompt"]),
        message_id=_text_of(data["message_id"]),
        timestamp=_seconds_of_field(data["timestamp"]),
    )


def _pending_from_dict(data: object) -> Dict[str, PendingUse]:
    """Give the pending calls from `Cursor.to_dict` output. Raises when a field is of the wrong type."""
    if not isinstance(data, dict):
        raise TypeError("a dict is needed")
    return {
        _text_of(use_id): PendingUse(
            tool=_text_of(use["tool"]),
            path=_text_of(use["path"]),
            prompt=_whole_number(use["prompt"]),
            timestamp=_seconds_of_field(use["timestamp"]),
            background=bool(use["background"]),
        )
        for use_id, use in data.items()
    }


def _cursor_from_dict(data: object) -> Cursor:
    """Build a cursor from `Cursor.to_dict` output. Raises when a field is missing or of the wrong type."""
    if not isinstance(data, dict):
        raise TypeError("a dict is needed")
    last_call = data["last_call"]
    return Cursor(
        offset=_whole_number(data["offset"]),
        prompts=_whole_number(data["prompts"]),
        last_message_id=_text_of(data["last_message_id"]),
        last_call=_call_from_dict(last_call) if last_call is not None else None,
        pending=_pending_from_dict(data["pending"]),
    )


# CORE - PARENT PROMPT ---------------------------------------------------------------- #


def parent_prompt(session: Session, thread: Thread) -> int:
    """Give the prompt on which the main thread launched a worker's thread, or 0 when there is none."""
    for launch in session.main.launches:
        if launch.tool_use_id == thread.launch_id:
            return launch.prompt
    return 0


# CORE - TOKEN COUNTS ---------------------------------------------------------------- #


def add_up(calls: Sequence[Call]) -> Tokens:
    """Add up the tokens of some calls."""
    return Tokens(
        calls=len(calls),
        input_tokens=sum(call.input_tokens for call in calls),
        cache_write_tokens=sum(call.cache_write_tokens for call in calls),
        cache_read_tokens=sum(call.cache_read_tokens for call in calls),
        output_tokens=sum(call.output_tokens for call in calls),
    )


def peak_context(calls: Sequence[Call]) -> int:
    """Give the largest context of some calls, or 0 when there are none."""
    return max((call.context for call in calls), default=0)
