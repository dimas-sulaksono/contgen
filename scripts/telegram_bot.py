#!/usr/bin/env python3
"""Windows-safe wrapper that delegates to content-gen/scripts/telegram_bot.py."""
import os
import runpy
import sys

TARGET = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "content-gen",
    "scripts",
    "telegram_bot.py",
)
sys.argv[0] = TARGET
runpy.run_path(TARGET, run_name="__main__")
