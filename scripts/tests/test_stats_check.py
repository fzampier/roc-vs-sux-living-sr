import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import stats_check  # noqa: E402


class TwoByTwo(unittest.TestCase):
    def test_chi_square_without_and_with_yates(self):
        self.assertAlmostEqual(stats_check.chi2_2x2(0, 50, 3, 50)[1], 0.0786, places=3)
        self.assertAlmostEqual(stats_check.chi2_2x2(0, 50, 3, 50, yates=True)[1], 0.2411, places=3)
        self.assertAlmostEqual(stats_check.chi2_2x2(47, 50, 48, 50)[1], 0.6464, places=3)

    def test_fisher_two_sided(self):
        self.assertAlmostEqual(stats_check.fisher_2x2(0, 50, 3, 50), 0.2424, places=3)
        self.assertAlmostEqual(stats_check.fisher_2x2(47, 50, 48, 50), 1.0, places=6)

    def test_fisher_doubled_one_sided(self):
        self.assertAlmostEqual(stats_check.fisher_2x2(100, 107, 98, 102, doubled=True), 0.59376, places=5)
        self.assertAlmostEqual(stats_check.fisher_2x2(29, 102, 12, 107, doubled=True), 0.00284, places=5)
        self.assertAlmostEqual(stats_check.fisher_2x2(0, 50, 3, 50, doubled=True), 0.2424, places=4)
        self.assertEqual(stats_check.fisher_2x2(47, 50, 48, 50, doubled=True), 1.0)

    def test_zero_margin_gives_p_of_one(self):
        self.assertEqual(stats_check.chi2_2x2(0, 50, 0, 50), (0.0, 1.0))


class RowsByColumns(unittest.TestCase):
    def test_chi_square_critical_values(self):
        self.assertAlmostEqual(stats_check.chi2_p(5.991, 2), 0.0500, places=4)
        self.assertAlmostEqual(stats_check.chi2_p(7.815, 3), 0.0500, places=4)
        self.assertAlmostEqual(stats_check.chi2_p(3.841, 1), 0.0500, places=4)

    def test_two_by_three_table(self):
        x, df, p = stats_check.chi2_rxc([[10, 20, 30], [20, 20, 20]])
        self.assertAlmostEqual(x, 16.0 / 3.0, places=6)
        self.assertEqual(df, 2)
        self.assertAlmostEqual(p, 0.06948, places=4)

    def test_two_by_two_matches_chi2_2x2(self):
        x, df, p = stats_check.chi2_rxc([[47, 3], [48, 2]])
        self.assertEqual(df, 1)
        self.assertAlmostEqual(p, stats_check.chi2_2x2(47, 50, 48, 50)[1], places=9)

    def test_empty_column_is_dropped(self):
        self.assertEqual(stats_check.chi2_rxc([[10, 0, 30], [20, 0, 20]])[1], 1)


class Granularity(unittest.TestCase):
    def test_grim_guidance_example(self):
        # INSPECT-SR guidance v1.1.2, check 4.8, Example 1: Apgar scores, 30 participants
        self.assertEqual(stats_check.grim("8.96", 30), (False, True))
        self.assertEqual(stats_check.grim("9.96", 30), (False, True))
        self.assertEqual(stats_check.grim("9.93", 30), (True, True))

    def test_grimmer_guidance_example(self):
        self.assertEqual(stats_check.grimmer("9.93", "0.18", 30), (False, True))

    def test_grim_needs_n_below_the_precision(self):
        self.assertEqual(stats_check.grim("63.1", 15), (True, False))  # steps of 1/15 are finer than 0.1
        self.assertEqual(stats_check.grim("2.13", 15), (True, True))  # 32/15
        self.assertEqual(stats_check.grim("2.15", 15), (False, True))
        self.assertEqual(stats_check.grim("4.2", 610), (True, False))

    def test_grim_accepts_either_rounding_of_a_half(self):
        self.assertTrue(stats_check.grim("2.5", 2)[0])
        self.assertTrue(stats_check.grim("0.13", 8)[0])  # 1/8 = 0.125

    def test_grimmer_consistent_and_parity_failure(self):
        self.assertEqual(stats_check.grimmer("3.00", "1.58", 5), (True, True))  # 1, 2, 3, 4, 5
        self.assertEqual(stats_check.grimmer("3.00", "1.50", 5), (False, True))  # sum 15 odd, sum of squares 54 even

    def test_grimmer_inherits_a_grim_failure(self):
        self.assertFalse(stats_check.grimmer("8.96", "0.50", 30)[0])

    def test_grim_on_a_percentage(self):
        self.assertTrue(stats_check.grim_percent("37.2", 196)[0])
        self.assertEqual(stats_check.grim_percent("33.3", 10), (False, True))
        self.assertEqual(stats_check.grim_percent("30.0", 10), (True, True))


class TTest(unittest.TestCase):
    def test_student_t_critical_value(self):
        t, df, p = stats_check.t_test(2.228, 1.0, 6, 0.0, 1.0, 6)
        self.assertEqual(df, 10)
        self.assertAlmostEqual(stats_check.t_p(2.228, 10), 0.0500, places=3)

    def test_large_df_matches_normal(self):
        self.assertAlmostEqual(stats_check.t_p(1.96, 10 ** 6), 0.0500, places=3)

    def test_reported_age_comparison(self):
        t, df, p = stats_check.t_test(46.8, 15.4, 50, 45.2, 14.9, 50)
        self.assertAlmostEqual(t, 0.528, places=2)
        self.assertAlmostEqual(p, 0.599, places=2)

    def test_welch_degrees_of_freedom(self):
        t, df, p = stats_check.t_test(10.0, 1.0, 10, 9.0, 3.0, 30, welch=True)
        self.assertAlmostEqual(df, 37.96, places=1)


if __name__ == "__main__":
    unittest.main()
