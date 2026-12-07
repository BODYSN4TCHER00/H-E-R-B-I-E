import io
import threading
import unittest

import numpy as np

from cara.app.console import Console
from cara.app.wake import wait_for_claps
from tests.fakes import FakeAudio, two_claps


class WakeTest(unittest.TestCase):
    def test_two_claps_end_the_wait_and_report_status(self):
        out, audio = io.StringIO(), FakeAudio(two_claps())
        self.assertTrue(wait_for_claps(audio, "mic", console=Console(out)))
        text = out.getvalue()
        for expected in ("en espera", "micrófono", "Calibrando", "Aplaude dos veces",
                         "aplausos 1/2", "Doble aplauso detectado"):
            self.assertIn(expected, text)
        self.assertEqual(audio.listeners, [])                   # no deja oyentes colgados

    def test_audio_failure_is_reported_and_returns_false(self):
        out = io.StringIO()
        audio = FakeAudio(error="no pude lanzar parec")
        self.assertFalse(wait_for_claps(audio, "mic", console=Console(out)))
        self.assertIn("no pude lanzar parec", out.getvalue())

    def test_saturated_input_is_flagged(self):
        out = io.StringIO()
        audio = FakeAudio(np.zeros(32_000), clipping=1.0)
        timer = threading.Timer(1.5, lambda: setattr(audio, "error", "fin de la prueba"))
        timer.start()
        wait_for_claps(audio, "mic", console=Console(out))
        timer.cancel()
        self.assertIn("saturado", out.getvalue())


if __name__ == "__main__":
    unittest.main()
