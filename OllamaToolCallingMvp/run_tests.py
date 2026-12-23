#!/usr/bin/env python3
"""Simple test runner that imports and runs all unit tests in a project."""

import sys
import unittest
from pathlib import Path


def run_tests(project_path: str) -> int | None:
    """Run all unit tests in a project. Returns None on success."""

    # Add the project root to sys.path so that we can import modules from it.
    sys.path.insert(0, str(Path(project_path).resolve()))

    # Find all test files in the project directory.
    try:
        loader = unittest.TestLoader()
        suite = loader.discover(str(Path(project_path) / "tests"), pattern="test_*.py")
    except FileNotFoundError as e:
        print(f"Error discovering tests: {e}", file=sys.stderr)
        return 1

    # Run the test suite and print verbose output.
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    if result.errors:
        for error in result.errors:
            print(f"\n=== ERROR ===\n{error[0]}\n", file=sys.stderr)
        return 1

    if result.failures:
        for failure in result.failures:
            print(f"\n=== FAILURE ===\n{failure[0]}\n", file=sys.stderr)
        return 1

    # If we get here, all tests passed. Return None to indicate success.
    return None


if __name__ == "__main__":
    project_root = "OllamaToolCallingMvp"
    exit_code = run_tests(project_root)
    sys.exit(exit_code if exit_code is not None else 0)
