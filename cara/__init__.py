"""Cara animada: ojos y una boca-línea que cambian de expresión y reaccionan al sonido.

Paquetes (las dependencias van siempre de arriba hacia abajo, ver docs/architecture.md):

* ``cara.core``   dominio puro: poses, expresiones, comportamientos y geometría.
* ``cara.audio``  entrada de sonido: captura, análisis de frecuencias y aplausos.
* ``cara.render`` dibujo con pygame.
* ``cara.app``    orquestación: ventana, modo espera y arranque.
"""
import os

# Que el estado que se imprime en la terminal no vaya precedido del banner de pygame.
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

__version__ = "0.1.0"
