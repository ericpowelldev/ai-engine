"""A fixture check: it changes a written label to lower case."""

# IMPORTS ---------------------------------------------------------------- #

import os
import sys
from pathlib import Path

label = Path(os.environ["ENGINE_CHECK_FILE"])
text = label.read_text(encoding="utf-8")
if text == text.lower():
    raise SystemExit(0)
label.write_text(text.lower(), encoding="utf-8")
print("Changed the label to lower case.", file=sys.stderr)
raise SystemExit(2)
