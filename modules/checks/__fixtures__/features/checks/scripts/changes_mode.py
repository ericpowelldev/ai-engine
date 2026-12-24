"""A fixture check: it changes nothing of the written file but its mode, then crashes."""

import os

os.chmod(os.environ["ENGINE_CHECK_FILE"], 0o600)
raise RuntimeError("the fixture crashes")
