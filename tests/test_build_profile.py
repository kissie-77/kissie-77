"""Tests for scripts/build_profile.py — run from the repo root: python -m unittest discover -s tests"""
import unittest
from datetime import date, timedelta

from scripts import build_profile as bp

D = date.fromisoformat


class WindowTest(unittest.TestCase):
    def test_window_is_three_calendar_months_back_inclusive(self):
        self.assertEqual(bp.window(D("2026-12-01")), (D("2026-09-01"), D("2026-12-01")))

    def test_window_clamps_to_short_month_and_crosses_the_year(self):
        self.assertEqual(bp.window(D("2026-05-31")), (D("2026-02-28"), D("2026-05-31")))
        self.assertEqual(bp.window(D("2026-03-31")), (D("2025-12-31"), D("2026-03-31")))


class GridTest(unittest.TestCase):
    def test_columns_start_on_sunday_and_hide_days_before_the_window(self):
        weeks = bp.grid({}, D("2026-09-01"), D("2026-09-02"))  # Tue, Wed
        self.assertEqual([[c[0] if c else None for c in w] for w in weeks],
                         [[None, None, D("2026-09-01"), D("2026-09-02"), None, None, None]])

    def test_sunday_opens_a_new_column(self):
        weeks = bp.grid({}, D("2026-09-05"), D("2026-09-06"))  # Sat, Sun
        self.assertEqual([sum(c is not None for c in w) for w in weeks], [1, 1])

    def test_every_day_in_the_window_is_drawn_exactly_once(self):
        start, end = D("2026-09-01"), D("2026-12-01")
        cells = [c[0] for w in bp.grid({}, start, end) for c in w if c]
        self.assertEqual(cells, [start + timedelta(days=i) for i in range((end - start).days + 1)])


class BannerTest(unittest.TestCase):
    DAYS = {D("2026-11-30"): (4, 2), D("2026-12-01"): (8, 3)}

    def test_banner_states_range_and_total_and_draws_every_day(self):
        svg = bp.render_svg(self.DAYS, D("2026-09-01"), D("2026-12-01"))
        self.assertIn("2026-09-01 — 2026-12-01", svg)
        self.assertIn("累计 12", svg)
        self.assertEqual(svg.count('class="contrib-day"'), 92)
        self.assertIn('data-date="2026-11-30"', svg)

    def test_banner_labels_each_month_at_its_first_week(self):
        svg = bp.render_svg({}, D("2026-09-01"), D("2026-12-01"))
        self.assertEqual(svg.count('class="mono contrib-month"'), 4)  # 9月 10月 11月 12月
        self.assertIn(">12月<", svg)

    def test_banner_panel_ends_with_sync_note_and_five_step_legend(self):
        svg = bp.render_svg({}, D("2026-09-01"), D("2026-12-01"))
        self.assertIn(">自动同步<", svg)
        self.assertIn(">少<", svg)
        self.assertIn(">多<", svg)
        self.assertEqual(svg.count('class="contrib-legend"'), 5)

    def test_readme_block_is_replaced_and_the_rest_untouched(self):
        readme = "# hi\n\n" + bp.START + "\nold\n" + bp.END + "\n\n## footer\n"
        out = bp.update_readme(readme, "<svg>a</svg>", D("2026-09-01"), D("2026-12-01"), 12)
        self.assertTrue(out.startswith("# hi\n\n" + bp.START))
        self.assertTrue(out.endswith(bp.END + "\n\n## footer\n"))
        self.assertNotIn("old", out)
        self.assertIn(f"{bp.RAW}/portfolio-launch.svg?v=", out)
        self.assertIn("共 12 次贡献", out)

    def test_cache_buster_changes_with_the_picture(self):
        shell = "x" + bp.START + bp.END
        a = bp.update_readme(shell, "<svg>a</svg>", D("2026-09-01"), D("2026-12-01"), 1)
        b = bp.update_readme(shell, "<svg>b</svg>", D("2026-09-01"), D("2026-12-01"), 1)
        self.assertNotEqual(a, b)


class CardTest(unittest.TestCase):
    def test_card_escapes_markup_and_carries_its_title(self):
        svg = bp.card_svg("Rokid <Lottie> & Co", "渲染验证", "实验", "glasses")
        self.assertIn("&lt;Lottie&gt; &amp; Co", svg)
        self.assertNotIn("<Lottie>", svg)
        self.assertIn('width="2252" height="906"', svg)


if __name__ == "__main__":
    unittest.main()
