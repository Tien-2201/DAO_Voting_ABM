import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Tests use the bundled sample dataset so they are deterministic and need no Internet.
from src import data_loader  # noqa: E402
data_loader.DATA_DIR = ROOT / "data" / "bundled_sample"
