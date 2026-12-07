"""Catálogo de expresiones. Para añadir una, basta con agregarla a ``EXPRESSIONS``.

Cada expresión se describe con :func:`build`: se indican solo los parámetros que difieren
del valor por defecto (ver :class:`~cara.core.poses.EyePose` y
:class:`~cara.core.poses.MouthPose`). Un nombre de parámetro mal escrito falla al importar.
"""
from dataclasses import replace
from typing import Any

from cara.core.mathutil import Point
from cara.core.poses import EyePose, MouthPose, Pose


def build(
    eyes: dict[str, Any] | None = None,
    left: dict[str, Any] | None = None,
    right: dict[str, Any] | None = None,
    mouth: dict[str, Any] | None = None,
    gaze: Point = (0.0, 0.0),
    shake: float = 0.0,
) -> Pose:
    """Arma una pose. `eyes` aplica a ambos ojos; `left` y `right` ajustan cada uno."""
    base = EyePose(**(eyes or {}))
    return Pose(
        left=replace(base, **(left or {})),
        right=replace(base, **(right or {})),
        mouth=MouthPose(**(mouth or {})),
        gaze=gaze,
        shake=shake,
    )


EXPRESSIONS: dict[str, Pose] = {
    "neutral": build(mouth=dict(reactivity=14)),
    "calma": build(
        eyes=dict(width=1.05, openness=0.2, squareness=6.0, roll=7, offset_y=2),
        mouth=dict(length=0),
    ),
    "hablando": build(
        eyes=dict(spread=62),
        mouth=dict(dip=0, voice_amp=26, reactivity=28, idle_motion=0.5),
    ),
    "esceptico": build(
        eyes=dict(spread=6),
        left=dict(lid=0.22, tilt=-1.0, offset_y=3),
        right=dict(lid=0.38, offset_y=4),
        mouth=dict(length=0),
    ),
    "plano": build(
        eyes=dict(spread=70, width=1.08, height=1.08),
        mouth=dict(dip=0, reactivity=20),
    ),
    "muerto": build(
        eyes=dict(crossed=1.0, spread=14),
        mouth=dict(length=0, tongue=1),
    ),
    "feliz": build(
        eyes=dict(happy=1.0, offset_y=-3, spread=24),
        mouth=dict(dip=0, curve=15, attach_y=2, reactivity=8),
    ),
    "triste": build(
        eyes=dict(lid=0.18, tilt=-0.65, offset_y=4, spread=16),
        mouth=dict(dip=0, curve=-13, attach_y=16, reactivity=8),
    ),
    "enojado": build(
        eyes=dict(lid=0.16, tilt=0.8, offset_y=2, spread=12),
        mouth=dict(dip=0, zigzag=9, attach_y=10, reactivity=12),
        shake=0.9,
    ),
    "sorprendido": build(
        eyes=dict(width=1.1, height=1.22, offset_y=-3, spread=12),
        mouth=dict(length=0, ring=1),
    ),
}

#: Nombres en el orden en que se recorren con el teclado.
EXPRESSION_NAMES: tuple[str, ...] = tuple(EXPRESSIONS)
