"""Modelos de datos de una expresión: la forma de los ojos, de la boca y de la cara entera.

Son inmutables (``frozen``): la cara nunca modifica una pose, sino que calcula una nueva
mezclando la actual con la expresión elegida (ver :func:`blend`).
"""
from dataclasses import dataclass, fields, is_dataclass, replace
from typing import Any

from cara.core.layout import Side
from cara.core.mathutil import Point, lerp


@dataclass(frozen=True, slots=True)
class EyePose:
    """Forma de un ojo. Los tamaños son relativos al radio base del ojo (1.0 = círculo normal).

    Attributes:
        width: ancho relativo.
        height: alto relativo.
        offset_y: desplazamiento vertical, en unidades del panel (+ baja el ojo).
        lid: fracción del ojo tapada por el párpado superior (0 abierto, 1 cerrado).
        tilt: inclinación del párpado; >0 baja el lado interior (enojo), <0 lo sube (tristeza).
        happy: recorte curvo inferior que da ojos felices en forma de «^» (0..1).
        openness: apertura vertical (1 abierto; valores bajos dan una raya).
        spread: separación del ojo hacia fuera del centro, en unidades del panel.
        roll: giro en grados; >0 sube el lado interior.
        squareness: 2 = elipse; valores mayores acercan la forma a un rectángulo redondeado.
        crossed: 0..1, convierte el ojo en un aro con una X (ojo «muerto»).
    """

    width: float = 1.0
    height: float = 1.0
    offset_y: float = 0.0
    lid: float = 0.0
    tilt: float = 0.0
    happy: float = 0.0
    openness: float = 1.0
    spread: float = 0.0
    roll: float = 0.0
    squareness: float = 2.0
    crossed: float = 0.0


@dataclass(frozen=True, slots=True)
class MouthPose:
    """Forma de la boca: una línea que une los ojos.

    Attributes:
        length: fracción visible de la línea (0 = oculta, 1 = completa).
        dip: profundidad de la «V» central, en unidades del panel.
        curve: curvatura; >0 sonrisa, <0 ceño.
        attach_y: altura (respecto al centro del ojo) donde la línea se une al ojo.
        voice_amp: amplitud de la onda de voz simulada (solo se usa sin audio real).
        reactivity: amplitud máxima de la reacción al audio real.
        zigzag: amplitud de un zigzag regular.
        idle_motion: factor del movimiento de reposo (ondas lentas y temblor).
        ring: 0..1, boca redonda «o» en el centro.
        tongue: 0..1, lengüita en el centro.
    """

    length: float = 1.0
    dip: float = 17.0
    curve: float = 0.0
    attach_y: float = 0.0
    voice_amp: float = 0.0
    reactivity: float = 12.0
    zigzag: float = 0.0
    idle_motion: float = 1.0
    ring: float = 0.0
    tongue: float = 0.0


@dataclass(frozen=True, slots=True)
class Pose:
    """Pose completa de la cara.

    Attributes:
        left: ojo izquierdo.
        right: ojo derecho.
        mouth: boca.
        gaze: desplazamiento fijo de la mirada (x, y) propio de la expresión.
        shake: amplitud del temblor de toda la cara (p. ej. enojo).
    """

    left: EyePose
    right: EyePose
    mouth: MouthPose
    gaze: Point = (0.0, 0.0)
    shake: float = 0.0

    def eye(self, side: Side) -> EyePose:
        """Ojo del lado indicado."""
        return self.left if side is Side.LEFT else self.right


def blend(a: Any, b: Any, t: float) -> Any:
    """Mezcla dos poses (o cualquiera de sus partes) campo a campo: `a` con t=0, `b` con t=1."""
    if is_dataclass(a) and not isinstance(a, type):
        return replace(a, **{f.name: blend(getattr(a, f.name), getattr(b, f.name), t) for f in fields(a)})
    if isinstance(a, tuple):
        return tuple(blend(x, y, t) for x, y in zip(a, b, strict=True))
    return lerp(a, b, t)
