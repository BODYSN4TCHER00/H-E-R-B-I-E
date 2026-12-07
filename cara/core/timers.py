"""Temporizador periódico, con intervalo fijo o aleatorio."""
import time
from collections.abc import Callable


class Every:
    """Avisa cada cierto tiempo: ``due(now)`` es ``True`` cuando se cumple el intervalo.

    Args:
        interval: segundos entre avisos, o una función que devuelve el siguiente intervalo.
        delay: segundos hasta el primer aviso (0 = en la primera consulta).
    """

    def __init__(self, interval: float | Callable[[], float], delay: float = 0.0) -> None:
        self._interval = interval
        self._next = time.time() + delay

    def due(self, now: float) -> bool:
        """``True`` si ya toca; en ese caso programa el siguiente aviso."""
        if now < self._next:
            return False
        step = self._interval() if callable(self._interval) else self._interval
        self._next = now + step
        return True
