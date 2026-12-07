"""Entrada de sonido: captura, análisis de frecuencias y detección de aplausos.

Solo depende de ``cara.core`` (le entrega :class:`~cara.core.features.AudioFeatures`).
"""
from cara.audio.claps import ClapDetector
from cara.audio.input import AudioInput

__all__ = ["AudioInput", "ClapDetector"]
