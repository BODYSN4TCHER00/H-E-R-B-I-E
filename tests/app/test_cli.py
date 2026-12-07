import contextlib
import io
import unittest

from cara.cli import build_parser, settings_from


def parse(*argv):
    return settings_from(build_parser().parse_args(argv))


class CliTest(unittest.TestCase):
    def test_defaults_wait_for_claps(self):
        settings = parse()
        self.assertTrue(settings.wait_for_claps)
        self.assertEqual(settings.expression, "neutral")
        self.assertEqual(settings.source, "mic")

    def test_now_skips_the_wait(self):
        self.assertFalse(parse("--now").wait_for_claps)

    def test_options_are_translated_to_settings(self):
        settings = parse("-e", "feliz", "-s", "3", "-a", "-i", "2", "-q", "-m",
                         "--clap-sensitivity", "1.5", "--source", "system")
        self.assertEqual(
            (settings.expression, settings.scale, settings.auto_cycle, settings.cycle_seconds,
             settings.calm_gaze, settings.listen, settings.clap_sensitivity, settings.source),
            ("feliz", 3.0, True, 2.0, True, True, 1.5, "system"),
        )

    def test_unknown_expression_is_rejected(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            parse("-e", "inexistente")


if __name__ == "__main__":
    unittest.main()
