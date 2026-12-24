"""The action of a session that checks judge, in neutral terms: a brand's wiring builds it from the input of its agent's event."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Mapping, Optional

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Action:
    """The action at hand: the file it writes and the command it runs (each empty when it has none), the project's folder, the session's identifier, the worker that acts (empty for the main agent), the agent's own input as a text, and the source of each fact, which is called only when the fact is needed."""

    file: str = ""
    command: str = ""
    project_folder: str = ""
    session_id: str = ""
    worker_id: str = ""
    raw_input: str = ""
    fact_sources: Mapping[str, Callable[[], Optional[str]]] = field(default_factory=dict)
