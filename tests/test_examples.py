"""Every day's solution has to give the answers printed in its puzzle's example."""

import importlib
import unittest

from loop import DAYS, clean


class Examples(unittest.TestCase):
    def test_examples(self):
        paths = sorted(DAYS.glob("day[0-9][0-9].py"))
        if not paths:
            self.skipTest("no days yet")
        for path in paths:
            day = importlib.import_module(f"days.{path.stem}")
            examples = (day.EXAMPLE, getattr(day, "EXAMPLE2", None) or day.EXAMPLE)
            for part, (example, expected) in enumerate(zip(examples, day.ANSWERS), 1):
                with self.subTest(day=path.stem, part=part):
                    if not example.strip() or expected is None:
                        self.skipTest("example or answer not filled in yet")
                    self.assertEqual(getattr(day, f"part{part}")(clean(example)), expected)


if __name__ == "__main__":
    unittest.main()
