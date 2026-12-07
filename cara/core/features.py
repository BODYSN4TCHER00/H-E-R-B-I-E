"""Contrato entre el audio y la cara: lo único que el dominio necesita saber del sonido."""
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AudioFeatures:
    """Instantánea del sonido, ya reducida a números entre 0 y 1.

    Attributes:
        bands: energía por banda de frecuencia, de graves (índice 0) a agudos.
        level: volumen general.
        bass: energía de los graves.
        active: ``False`` si no se está escuchando; entonces el resto se ignora.
    """

    bands: Sequence[float] = ()
    level: float = 0.0
    bass: float = 0.0
    active: bool = False


SILENCE = AudioFeatures()
