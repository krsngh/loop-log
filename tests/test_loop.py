import tempfile
import unittest
from pathlib import Path

import loop

ROWS = [
    {"day": "1", "stars": "2", "minutes": "20", "runtime_ms": "1.5", "lines": "12", "note": "sort, then zip"},
    {"day": "2", "stars": "1", "minutes": "75", "runtime_ms": "1234.56", "lines": "30", "note": "a | b"},
]


class CountLines(unittest.TestCase):
    def count(self, source: str) -> int:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "day01.py")
            path.write_text(source, encoding="utf-8")
            return loop.count_lines(path)

    def test_counts_only_solution_code(self):
        source = (
            '"""day 1"""\n'
            "\n"
            'EXAMPLE = """\\\n'
            "1\n"
            "2\n"
            '"""\n'
            "ANSWERS = (3, None)\n"
            "\n"
            "# a comment\n"
            "def part1(text):\n"
            "    return sum(map(int, text.split()))\n"
        )
        self.assertEqual(self.count(source), 2)

    def test_new_day_template_is_four_lines_of_code(self):
        self.assertEqual(self.count(loop.TEMPLATE.format(day=1)), 4)


class Clean(unittest.TestCase):
    def test_line_endings_and_trailing_newlines(self):
        self.assertEqual(loop.clean("a\r\nb\n\n"), "a\nb")

    def test_keeps_leading_spaces(self):
        self.assertEqual(loop.clean("    [D]\n1 2\n"), "    [D]\n1 2")


class Table(unittest.TestCase):
    def test_summary_and_rows(self):
        text = loop.table(ROWS)
        self.assertIn("2 days · 3 stars · 1.6 hours", text)
        self.assertIn('srcset="log-dark.svg"', text)
        self.assertIn("| 2 | ★ | 75 | 1,234.6 ms | 30 | a \\| b |", text)

    def test_one_day_is_singular(self):
        self.assertIn("1 day · 2 stars", loop.table(ROWS[:1]))

    def test_empty(self):
        self.assertEqual(loop.table([]), "nothing logged yet.")


class Chart(unittest.TestCase):
    def test_one_column_per_day_and_only_the_longest_labelled(self):
        svg = loop.chart(ROWS)
        self.assertEqual(svg.count('class="bar"'), 2)
        self.assertIn(">75 min</text>", svg)
        self.assertNotIn(">20 min</text>", svg)

    def test_empty(self):
        svg = loop.chart([])
        self.assertNotIn('class="bar"', svg)
        self.assertIn("nothing logged yet", svg)

    def test_light_and_dark_use_their_own_colors(self):
        light, dark = loop.chart(ROWS, "light"), loop.chart(ROWS, "dark")
        self.assertIn(loop.THEMES["light"]["bar"], light)
        self.assertIn(loop.THEMES["dark"]["bar"], dark)
        self.assertNotIn(loop.THEMES["dark"]["ink"], light)

    def test_ticks_cover_the_longest_day(self):
        for longest in (0, 1, 20, 75, 200, 1000):
            with self.subTest(longest=longest):
                scale = loop.ticks(longest)
                self.assertEqual(scale[0], 0)
                self.assertGreaterEqual(scale[-1], longest)
                self.assertLessEqual(len(scale), 6)


if __name__ == "__main__":
    unittest.main()
