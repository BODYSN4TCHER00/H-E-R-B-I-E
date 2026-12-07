#!/home/dangermouse/.venvs/face/bin/python
"""Lanzador: ``./face.py`` equivale a ``python -m cara`` (ver README.md)."""
import sys

from cara.cli import main

if __name__ == "__main__":
    sys.exit(main())
