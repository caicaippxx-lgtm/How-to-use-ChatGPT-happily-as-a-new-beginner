#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "$0")/../Resources" && pwd)"
exec /Library/Frameworks/Python.framework/Versions/3.12/bin/python3 "$SCRIPT_DIR/widget.py"
