"""The message of a check held to its limit: the agent gets the start of a longer one, and the path of a file in the session's folder that has all of it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Callable, Optional

from lib.files.files import write_whole

# CONSTANTS ---------------------------------------------------------------- #

MESSAGES_SUBFOLDER = "messages"
MAIN_AGENT = "main"
MESSAGE_HASH_DIGITS = 16
UNSAFE_NAME_CHARS = re.compile(r"[^A-Za-z0-9_-]")
WHOLE_MESSAGE_NOTE = "The whole message: {path}"

# HELPERS ---------------------------------------------------------------- #


def message_start(message: str, limit: int) -> str:
    """Give the start of a message that is longer than the limit: up to the last end of a line within the limit, else up to the last end of a word, else up to the limit."""
    within = message[: limit + 1]
    for ends in (r"\n", r"\s"):
        found = [match.start() for match in re.finditer(ends, within) if match.start() > 0]
        if found:
            return within[: found[-1]].rstrip()
    return message[:limit]


def message_file_name(check_name: str, worker_id: str, message: str) -> str:
    """Name the file of a whole message by the check, the agent, and a hash of the message, so that two checks or agents at once never write the same one."""
    agent = UNSAFE_NAME_CHARS.sub("-", worker_id) or MAIN_AGENT
    digest = hashlib.sha256(message.encode("utf-8", "surrogateescape")).hexdigest()[:MESSAGE_HASH_DIGITS]
    return f"{check_name}-{agent}-{digest}.txt"


# CORE - MESSAGES ---------------------------------------------------------------- #


def shown_message(message: str, limit: int, check_name: str, worker_id: str, folder_of_checks: Callable[[], Optional[Path]]) -> str:
    """Give what the agent sees of a check's message: all of it within the limit, where 0 is no limit, else its start and the path of the file with the whole. The whole message is given when that file cannot be written."""
    if not limit or len(message) <= limit:
        return message
    folder = folder_of_checks()
    if folder is None:
        return message
    try:
        path = folder / MESSAGES_SUBFOLDER / message_file_name(check_name, worker_id, message)
        write_whole(path, message + "\n", keep_stray_bytes=True)
    except (OSError, ValueError):
        return message
    return f"{message_start(message, limit)}\n{WHOLE_MESSAGE_NOTE.format(path=path)}"
