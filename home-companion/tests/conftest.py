import os
import sys
from pathlib import Path

# Modules in home-companion/ import each other flat (as on the Jetson).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("FIDO_SIMULATE", "1")
