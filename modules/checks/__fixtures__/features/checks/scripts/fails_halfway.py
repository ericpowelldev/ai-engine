"""A fixture check: it writes half of a correction, then crashes."""

import os
from pathlib import Path

Path(os.environ["ENGINE_CHECK_FILE"]).write_text("half", encoding="utf-8")
raise RuntimeError("the fixture crashes")
