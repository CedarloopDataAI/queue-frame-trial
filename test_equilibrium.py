"""Exact hand checks and independent finite enumeration for equilibrium.py."""
from fractions import Fraction as F
from math import fsum
from unittest import TestCase

from equilibrium import bins, limited, literal, oracle_mean, tail


class SensorTests(TestCase):
    def test_identical_half_busy_queues(self):
        pair = (F(1, 2), 2) * 2
        self.assertEqual(tail(*pair), (F(1, 3), F(1, 3), F(1, 3)))
        self.assertEqual(oracle_mean(*pair), F(2, 3))
        self.assertEqual(limited(*pair, 0), 1)
        self.assertEqual(limited(*pair, 1), F(3, 4))

    def test_hand_check_block_11(self):
        pair = (F(3, 5), 5, F(11, 12), 12)
        self.assertEqual(bins(*pair[2:], 1), [(F(1, 12), F(1, 12)), (F(11, 12), F(13, 12))])
        self.assertEqual(60 * limited(*pair, 0), 30)
        self.assertEqual(60 * literal(*pair, 1), 60)
        self.assertEqual(60 * limited(*pair, 1), F(335, 12))

    def test_finite_grid_check(self):
        # Geometric tails beyond 96 are negligible for these low loads.
        # Independently compare the two integer products on each cell.
        for m, n, a, b in [(5, 7, 1, 3), (8, 12, 4, 5), (12, 6, 7, 2)]:
            pair = (F(a, m), m, F(b, n), n)
            p, q = a / m, b / n
            cells = [(i*n - j*m, (1-p) * p**(i-1) * (1-q) * q**(j-1))
                     for i in range(1, 97) for j in range(1, 97)]
            approx = (fsum(w for d, w in cells if d > 0),
                      fsum(w for d, w in cells if d == 0),
                      fsum(w * max(d, 0) / (m*n) for d, w in cells))
            for x, y in zip(approx, tail(*pair)):
                self.assertAlmostEqual(x, float(y), places=12)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            bins(F(1, 3), 3, -1)
        with self.assertRaises(ValueError):
            tail(F(1), 7, F(2, 7), 7)
