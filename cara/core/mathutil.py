"""Funciones numéricas pequeñas, puras y sin dependencias externas."""
from collections.abc import Sequence

Point = tuple[float, float]


def lerp(a: float, b: float, t: float) -> float:
    """Interpolación lineal: `a` cuando ``t=0`` y `b` cuando ``t=1``."""
    return a + (b - a) * t


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """Limita `value` al rango [`low`, `high`]."""
    return max(low, min(high, value))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    """Escalón suave: 0 antes de `edge0`, 1 después de `edge1` y una curva suave entre ambos."""
    t = clamp((x - edge0) / (edge1 - edge0))
    return t * t * (3 - 2 * t)


def sample(values: Sequence[float], position: float) -> float:
    """Valor de `values` en una posición fraccionaria, interpolando entre sus vecinos."""
    i = int(position)
    j = min(len(values) - 1, i + 1)
    return lerp(values[i], values[j], position - i)
