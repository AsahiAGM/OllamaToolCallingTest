#!/usr/bin/env python3
"""Run all unit tests in the current workspace."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

loader = unittest.TestLoader()
suite = loader.discover(str(Path(__file__).resolve().parent / "tests"), pattern="test_*.py")
runner = unittest.TextTestRunner(verbosity=2)
result = runner.run(suite)

sys.exit(0 if result.wasSuccessful() else 1)
