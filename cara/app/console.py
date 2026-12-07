"""Salida de texto en la terminal: líneas fijas y una línea "viva" que se reescribe en su sitio."""
import sys
from typing import TextIO


class Console:
    """Escribe en `out` (por defecto la terminal)."""

    def __init__(self, out: TextIO | None = None) -> None:
        self._out = out or sys.stdout

    def line(self, text: str) -> None:
        """Escribe una línea completa (sustituye a la línea viva, si la hay)."""
        self._out.write(f"\r\033[K{text}\n")
        self._out.flush()

    def live(self, text: str) -> None:
        """Reescribe la línea actual sin saltar a la siguiente."""
        self._out.write(f"\r\033[K{text}")
        self._out.flush()
