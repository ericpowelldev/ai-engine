"""reach.py: a file that loads code of another module, reaches the home folder, and types a file name."""

from pathlib import Path

from modules.other.helper import help_out

from lib.files.python_file import load_python_file


def reach(folder: Path) -> object:
    """Load a helper of another module from a path that names it, and read the module file."""
    helper = load_python_file(Path("engine:modules/other/features/helper.py"))
    return help_out(helper, Path.home(), folder / "module.json")
