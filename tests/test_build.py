import json
import unittest
from build import make_theme


class Defaults(unittest.TestCase):
    def test_build(self):
        for seconds in (10, 30, 90, 300, 900, 86400):
            css = json.loads(make_theme(seconds))["css"]
            self.assertIn(f"--winterline-seconds:{seconds}", css)
            self.assertIn(f"animation:winterline {3 * seconds}s", css)
            self.assertIn(f"animation:glassToneLong {3 * seconds}s", css)
            self.assertIn("rail-trip 18s", css)
            for i in range(3):
                self.assertEqual(
                    css.count(f"{100 * ((i + 1) * seconds - 5) / (3 * seconds):.9f}%"),
                    2,
                )

    def test_invalid(self):
        for seconds in (0, 5, 14, 86405):
            with self.assertRaises(ValueError):
                make_theme(seconds)
