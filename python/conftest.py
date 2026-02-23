"""Pytest configuration for the Python codebase.

Fixes python/cmd/ shadowing stdlib cmd module by patching sys.path
before pytest tries to import pdb (which needs stdlib cmd).
"""

import sys
from pathlib import Path

# Add python/ to sys.path so both import styles work:
#   - "from internal.analysis.service import ..." (cd python style)
#   - "from python.internal.analysis.service import ..." (repo root style)
_python_dir = str(Path(__file__).resolve().parent)
if _python_dir not in sys.path:
    sys.path.insert(0, _python_dir)
