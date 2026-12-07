import unittest

import numpy as np

from cara.audio.analyzer import SpectrumAnalyzer
from cara.audio.config import BANDS, FREQ_MAX, FREQ_MIN, HOP, SAMPLE_RATE, WINDOW


class SpectrumAnalyzerTest(unittest.TestCase):
    def setUp(self):
        self.analyzer = SpectrumAnalyzer()
        self.rng = np.random.default_rng(1)
        self.window = np.zeros(WINDOW)
        self.samples = 0

    def feed(self, seconds, tone_hz=None, tone_amp=0.2, noise=0.002):
        for _ in range(int(seconds * SAMPLE_RATE / HOP)):
            t = (np.arange(HOP) + self.samples) / SAMPLE_RATE
            chunk = self.rng.normal(0, noise, HOP)
            if tone_hz:
                chunk = chunk + tone_amp * np.sin(2 * np.pi * tone_hz * t)
            self.samples += HOP
            self.window = np.roll(self.window, -HOP)
            self.window[-HOP:] = chunk
            self.analyzer.process(self.window)

    @staticmethod
    def expected_band(hz):
        return BANDS * np.log(hz / FREQ_MIN) / np.log(FREQ_MAX / FREQ_MIN)

    def peak_band(self):
        return int(np.argmax(self.analyzer.bands))

    def test_silence_stays_quiet(self):
        self.feed(4)
        self.assertLess(self.analyzer.level, 0.2)

    def test_low_tone_lands_in_its_band(self):
        self.feed(3)
        self.feed(0.5, tone_hz=440)
        self.assertAlmostEqual(self.peak_band(), self.expected_band(440), delta=2)
        self.assertGreater(max(self.analyzer.bands), 0.8)       # su banda se enciende...
        self.assertGreater(self.analyzer.level, 0.1)            # ...y el volumen sale del silencio

    def test_high_tone_lands_in_its_band(self):
        self.feed(3)
        self.feed(0.5, tone_hz=3000)
        self.assertAlmostEqual(self.peak_band(), self.expected_band(3000), delta=2)

    def test_level_returns_to_silence_after_sound(self):
        self.feed(3)
        self.feed(0.5, tone_hz=440)
        self.feed(2)
        self.assertLess(self.analyzer.level, 0.2)

    def test_clipping_is_detected(self):
        self.feed(3)
        self.feed(1, tone_hz=200, tone_amp=3.0)
        self.assertGreater(self.analyzer.clipping, 0.5)

    def test_bands_are_normalized(self):
        self.feed(3)
        self.feed(0.5, tone_hz=1000)
        self.assertEqual(len(self.analyzer.bands), BANDS)
        self.assertTrue(all(0.0 <= b <= 1.0 for b in self.analyzer.bands))

    def test_reset_forgets_everything(self):
        self.feed(3)
        self.feed(0.5, tone_hz=440)
        self.analyzer.reset()
        self.assertEqual(max(self.analyzer.bands), 0.0)
        self.assertEqual(self.analyzer.level, 0.0)


if __name__ == "__main__":
    unittest.main()
