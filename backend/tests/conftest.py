"""
Pytest configuration for ResumeGen backend tests.
"""

import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).parent.parent
BACKEND_SRC = BACKEND_ROOT / "src"

sys.path.insert(0, str(BACKEND_ROOT))
sys.path.insert(0, str(BACKEND_SRC))
