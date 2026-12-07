import random
import tempfile
import unittest
from itertools import combinations
from pathlib import Path

from cupami import cuMSEclat


class MSEclatTest(unittest.TestCase):
    def test_against_exhaustive_itemsets(self):
        rng = random.Random(143)
        mis = dict(zip("abcd", (12, 3, 15, 1)))
        for size in (0, 32, 33, 65):
            rows = [rng.choices("abcde", k=4) for _ in range(size)]
            expected = {}
            for length in range(1, len(mis) + 1):
                for pattern in combinations(mis, length):
                    support = sum(set(pattern).issubset(row) for row in rows)
                    if support >= min(mis[x] for x in pattern):
                        expected["\t".join(pattern)] = support
            miner = cuMSEclat(rows, mis)
            miner.mine()
            self.assertEqual(miner.getPatterns(), expected)

    def test_infrequent_singletons_can_form_a_frequent_triple(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "thresholds.txt"
            path.write_text("a,4\nb,5\nz,2\n")
            miner = cuMSEclat([["a", "b", "z"]] * 2, path, sep=",")
            for _ in range(2):
                miner.mine()
                self.assertEqual(miner.getPatterns(), {
                    "z": 2, "a\tz": 2, "b\tz": 2, "a\tb\tz": 2,
                })

    def test_invalid_thresholds(self):
        for value in (0, -1, 1.5):
            with self.assertRaises(ValueError):
                cuMSEclat([], {"a": value})
