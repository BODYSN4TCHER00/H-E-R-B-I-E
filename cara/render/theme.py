"""Aspecto visual: colores, grosores y utilidades de color."""
from cara.core.mathutil import clamp, lerp

Color = tuple[int, int, int]

PANEL: Color = (29, 32, 30)
EYE: Color = (247, 175, 6)
EYE_DARK: Color = (214, 140, 4)
MOUTH: Color = (255, 212, 61)
MOUTH_DARK: Color = (222, 170, 30)

MOUTH_WIDTH = 3.2              # igual en todas las expresiones
CORNER_RADIUS = 26             # esquinas redondeadas del panel


def mix(a: Color, b: Color, t: float) -> Color:
    """Mezcla dos colores: `a` con ``t=0``, `b` con ``t=1``."""
    t = clamp(t)
    return (int(lerp(a[0], b[0], t)), int(lerp(a[1], b[1], t)), int(lerp(a[2], b[2], t)))
