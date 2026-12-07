import unittest

import numpy as np

from cara.audio.claps import ClapDetector
from cara.audio.config import HOP, SAMPLE_RATE


def clap(n, rng, amp=0.5):
    """Aplauso: ráfaga de ruido que decae en unos 15 ms."""
    t = np.arange(n) / SAMPLE_RATE
    return amp * rng.normal(0, 1, n) * np.exp(-t / 0.015)


def thump(n, rng, amp=0.5):
    """Golpe sordo: seno grave que decae despacio (una puerta, un golpe en la mesa)."""
    t = np.arange(n) / SAMPLE_RATE
    return amp * np.sin(2 * np.pi * 100 * t) * np.exp(-t / 0.05)


class ClapDetectorTest(unittest.TestCase):
    def run_scene(self, events, seconds=4.0, noise=0.002, sustained=None, sensitivity=1.0):
        """events: [(segundo, función(n, rng) -> muestras)]. Devuelve el detector."""
        rng = np.random.default_rng(3)
        total = int(seconds * SAMPLE_RATE)
        signal = rng.normal(0, noise, total)
        for at, make in events:
            i = int(at * SAMPLE_RATE)
            burst = make(min(int(0.3 * SAMPLE_RATE), total - i), rng)
            signal[i:i + len(burst)] += burst
        if sustained:
            a, b = (int(x * SAMPLE_RATE) for x in sustained)
            signal[a:b] += rng.normal(0, 0.3, b - a)
        clock = {"t": 0.0}
        detector = ClapDetector(sensitivity, clock=lambda: clock["t"])
        for k in range(0, total - HOP, HOP):
            clock["t"] = k / SAMPLE_RATE
            detector.feed(signal[k:k + HOP], now=clock["t"])
        return detector

    def test_two_claps_activate(self):
        self.assertTrue(self.run_scene([(1.5, clap), (1.9, clap)]).done.is_set())

    def test_one_clap_does_not_activate(self):
        self.assertFalse(self.run_scene([(1.5, clap)]).done.is_set())

    def test_claps_too_far_apart_do_not_activate(self):
        self.assertFalse(self.run_scene([(1.2, clap), (2.8, clap)]).done.is_set())

    def test_dull_thumps_are_ignored(self):
        self.assertFalse(self.run_scene([(1.5, thump), (1.9, thump)]).done.is_set())

    def test_sustained_loud_noise_is_not_a_clap(self):
        self.assertFalse(self.run_scene([], sustained=(1.2, 3.0)).done.is_set())

    def test_claps_work_in_a_noisy_room(self):
        self.assertTrue(self.run_scene([(1.5, clap), (2.0, clap)], noise=0.02).done.is_set())

    def test_quiet_claps_need_more_sensitivity(self):
        def quiet(n, rng):
            return clap(n, rng, amp=0.05)

        scene = [(1.5, quiet), (1.9, quiet)]
        self.assertTrue(self.run_scene(scene, noise=0.003, sensitivity=2.0).done.is_set())

    def test_no_activation_while_calibrating(self):
        self.assertFalse(self.run_scene([(0.1, clap), (0.4, clap)], seconds=1.0).done.is_set())

    def test_reset_allows_a_second_activation(self):
        detector = self.run_scene([(1.5, clap), (1.9, clap)])
        detector.reset()
        self.assertFalse(detector.done.is_set())
        self.assertEqual(detector.claps, 0)


if __name__ == "__main__":
    unittest.main()
