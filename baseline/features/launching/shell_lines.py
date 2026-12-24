"""The quoting of a shell word, a batch word, and a PowerShell text, and the export line that the engine gives to the architect."""

# CONSTANTS ---------------------------------------------------------------- #

ESCAPED_CHARACTERS = "\\\"$`"

# HELPERS ---------------------------------------------------------------- #


def powershell_literal(text: str) -> str:
    """Write a PowerShell string in single quotes, which expands nothing."""
    return "'%s'" % text.replace("'", "''")


# CORE - SHELL LINES ---------------------------------------------------------------- #


def escape_double_quoted(value: str) -> str:
    """Escape the characters that a double-quoted shell word reads specially."""
    for character in ESCAPED_CHARACTERS:
        value = value.replace(character, "\\" + character)
    return value


def shell_word(word: str) -> str:
    """Write a double-quoted shell word."""
    return '"%s"' % escape_double_quoted(word)


def cmd_word(word: str) -> str:
    """Write a double-quoted batch word: a percent sign and a quote are each doubled."""
    return '"%s"' % word.replace("%", "%%").replace('"', '""')


def export_line(name: str, value: str, keep_before: str = "") -> str:
    """Build an export line. The text `keep_before` goes in as written, ahead of the escaped value."""
    return 'export %s="%s%s"' % (name, keep_before, escape_double_quoted(value))
