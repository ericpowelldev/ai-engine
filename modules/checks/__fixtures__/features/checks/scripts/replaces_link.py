"""A fixture check: it writes half of a correction through the link that it is given, puts a file in the link's place, then crashes."""

import os
from pathlib import Path

label = Path(os.environ["ENGINE_CHECK_FILE"])
label.write_text("half", encoding="utf-8")
label.unlink()
label.write_text("half", encoding="utf-8")
raise RuntimeError("the fixture crashes")
