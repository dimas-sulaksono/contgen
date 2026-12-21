#!/usr/bin/env python3
"""Cross-platform wrapper (replaces symlinks for Windows compatibility)."""
import os
import runpy
import sys

TARGET = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..",
    "content-gen",
    "scripts",
    "fetch_character_reference.py",
)
sys.path.insert(0, os.path.dirname(os.path.abspath(TARGET)))
runpy.run_path(os.path.abspath(TARGET), run_name="__main__")
