"""Disposición de la cara en el panel, en coordenadas lógicas (independientes de la ventana).

El panel mide 468x135 unidades; la ventana lo escala conservando la proporción.
"""
from enum import Enum

from cara.core.mathutil import Point

PANEL_WIDTH = 468
PANEL_HEIGHT = 135

CENTER_X = 234          # eje vertical de simetría de la cara
EYE_Y = 63              # altura de los ojos en reposo
EYE_HALF_GAP = 62.5     # distancia de cada ojo al eje, en reposo
EYE_RADIUS = 38         # radio de un ojo con tamaño relativo 1.0


class Side(Enum):
    """Lado de la cara al que pertenece un ojo."""

    LEFT = "L"
    RIGHT = "R"

    @property
    def inner(self) -> int:
        """Hacia dónde queda la nariz: +1 para el ojo izquierdo (+x), -1 para el derecho."""
        return 1 if self is Side.LEFT else -1

    @property
    def rest_position(self) -> Point:
        """Centro del ojo en reposo."""
        return (CENTER_X - self.inner * EYE_HALF_GAP, EYE_Y)
