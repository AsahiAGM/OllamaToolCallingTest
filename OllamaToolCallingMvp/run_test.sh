#!/usr/bin/env bash
set -e

echo "=== Running ReferenceValidator Tests ==="
python3 -m unittest tests.test_reference_validator -v

echo ""
echo "=== All Tests Complete ==="
