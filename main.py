"""Single-application entry point for the TaskPulse productivity system."""

from __future__ import annotations

import sys

from productivity_tracker.cli import main

if __name__ == "__main__":
    sys.exit(main())
