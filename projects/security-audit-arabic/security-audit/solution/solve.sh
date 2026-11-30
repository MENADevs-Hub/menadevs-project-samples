#!/bin/bash
set -euo pipefail

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cp "$SOLUTION_DIR/app/app.py" /app/app.py
cp "$SOLUTION_DIR/app_tests/"*.py /app/tests/
cp "$SOLUTION_DIR/SECURITY_REPORT.md" /app/SECURITY_REPORT.md
cp "$SOLUTION_DIR/security_findings.json" /app/security_findings.json

echo "Security fixes applied under /app"
