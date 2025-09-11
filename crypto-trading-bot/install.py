"""Utility script to install project dependencies."""

from __future__ import annotations

import pathlib
import subprocess
import sys


def main() -> None:
    req_file = pathlib.Path(__file__).with_name("requirements.txt")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(req_file)])


if __name__ == "__main__":
    main()
