"""A fixture check: it corrects a label by adding a line with the year, slowly enough that a second correction at the same time would be lost."""

import os
import sys
import time
from pathlib import Path

label = Path(os.environ["ENGINE_CHECK_FILE"])
text = label.read_text(encoding="utf-8")
time.sleep(0.2)
label.write_text(text + "year\n", encoding="utf-8")
print("Added the year.")
sys.exit(2)
