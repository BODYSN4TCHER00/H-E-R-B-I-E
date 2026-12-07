"""Ajustes de una ejecución, independientes de cómo se hayan pedido (línea de comandos u otro)."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    """Opciones del programa.

    Attributes:
        expression: expresión inicial.
        scale: tamaño inicial de la ventana (1 = 468x135).
        auto_cycle: cambiar de expresión automáticamente.
        cycle_seconds: segundos entre expresiones en el ciclo automático.
        calm_gaze: sin movimiento aleatorio de la mirada.
        wait_for_claps: esperar dos aplausos antes de mostrar la cara.
        listen: si no se espera a los aplausos, empezar escuchando el sonido.
        clap_sensitivity: sensibilidad del detector de aplausos (1 = normal).
        source: fuente de audio: ``"mic"``, ``"system"`` o un nombre de pactl.
    """

    expression: str = "neutral"
    scale: float = 2.0
    auto_cycle: bool = False
    cycle_seconds: float = 4.0
    calm_gaze: bool = False
    wait_for_claps: bool = True
    listen: bool = False
    clap_sensitivity: float = 1.0
    source: str = "mic"
