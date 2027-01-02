"""No test may start the real Claude or Codex program. Tests that need one use a stand-in."""

import os

os.environ["OMNI_LOCAL_AI"] = "0"
