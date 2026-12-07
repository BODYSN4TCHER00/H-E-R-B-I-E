import unittest

from cara.app.controller import FaceController
from cara.core.expressions import EXPRESSION_NAMES
from cara.settings import Settings
from tests.fakes import FakeAudio


def make(audio=None, **overrides):
    messages = []
    audio = audio or FakeAudio()
    controller = FaceController(Settings(**overrides), audio, notify=messages.append)
    return controller, audio, messages


class ControllerTest(unittest.TestCase):
    def test_starts_on_the_requested_expression(self):
        controller, _, _ = make(expression="feliz")
        self.assertEqual(controller.index, EXPRESSION_NAMES.index("feliz"))
        self.assertEqual(controller.model.target_name, "feliz")

    def test_step_wraps_around_both_ways(self):
        controller, _, _ = make()
        controller.step(-1)
        self.assertEqual(controller.index, len(EXPRESSION_NAMES) - 1)
        controller.step(1)
        self.assertEqual(controller.index, 0)

    def test_select_changes_the_model_target(self):
        controller, _, _ = make()
        controller.select(2)
        self.assertEqual(controller.model.target_name, EXPRESSION_NAMES[2])

    def test_listening_toggles_the_audio(self):
        controller, audio, _ = make()
        controller.toggle_listening()
        self.assertTrue(audio.running)
        controller.toggle_listening()
        self.assertFalse(audio.running)

    def test_source_toggle_alternates_and_starts_listening(self):
        controller, audio, _ = make()
        controller.toggle_source()
        controller.toggle_source()
        self.assertEqual([c for c in audio.calls if c[0] == "start"], [("start", "system"), ("start", "mic")])

    def test_start_listens_only_when_asked(self):
        controller, audio, _ = make(listen=False)
        controller.start()
        self.assertFalse(audio.running)
        controller, audio, _ = make(listen=True, source="system")
        controller.start()
        self.assertEqual(audio.calls, [("start", "system")])

    def test_title_mentions_what_it_listens_to(self):
        controller, audio, _ = make(expression="triste")
        self.assertEqual(controller.title, "Cara · triste")
        audio.start("system")
        self.assertIn("audio del sistema", controller.title)

    def test_auto_cycle_advances_when_time_is_up(self):
        controller, _, _ = make(auto_cycle=True, cycle_seconds=0.0)
        controller.tick(1 / 60)
        self.assertEqual(controller.index, 1)

    def test_audio_problems_are_reported_only_once(self):
        controller, _, messages = make(audio=FakeAudio(error="se cayó", running=True, clipping=1.0))
        for _ in range(5):
            controller.tick(1 / 60)
        self.assertEqual(len(messages), 2)                        # el error y la saturación, una vez cada uno
        self.assertTrue(any("se cayó" in m for m in messages))
        self.assertTrue(any("saturada" in m for m in messages))

    def test_recalibrate_resets_the_audio(self):
        controller, audio, _ = make()
        controller.recalibrate_audio()
        self.assertEqual(audio.calls, [("reset",)])


if __name__ == "__main__":
    unittest.main()
