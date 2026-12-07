import random
import tempfile
import unittest
from itertools import combinations
from pathlib import Path

from cupami import cuCoMine


class CoMineTest(unittest.TestCase):
    def test_against_exhaustive_itemsets(self):
        rng = random.Random(143)
        for size in (0, 32, 33, 65):
            rows = [rng.choices("abcde", k=4) for _ in range(size)]
            for confidence in (0, 0.5, 1):
                miner = cuCoMine(rows, 0.25, confidence)
                expected = {}
                for length in range(1, 6):
                    for pattern in combinations("abcde", length):
                        support = sum(set(pattern).issubset(row) for row in rows)
                        if not support:
                            continue
                        ratio = support / max(sum(x in row for row in rows) for x in pattern)
                        if support >= size * .25 and ratio >= confidence:
                            expected["\t".join(pattern)] = (support, ratio)
                miner.mine()
                self.assertEqual(miner.getPatterns(), expected)

    def test_correlation_boundary_and_output(self):
        miner = cuCoMine([["a", "a", "b"], ["a", "c"], ["a", "b", "c"]], 2, 2 / 3)
        miner.mine()
        self.assertEqual(miner.getPatterns(), {
            "a": (3, 1), "b": (2, 1), "c": (2, 1),
            "a\tb": (2, 2 / 3), "a\tc": (2, 2 / 3),
        })
        frame = miner.getPatternsAsDataFrame().set_index("Patterns")
        self.assertEqual(tuple(frame.loc["a\tb"]), (2, 2 / 3))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "patterns.txt"
            miner.save(path)
            self.assertIn(f"a\tb : 2 : {2 / 3}", path.read_text().splitlines())

    def test_invalid_thresholds(self):
        for value in (-.1, 1.01, float("nan")):
            with self.assertRaises(ValueError):
                cuCoMine([], 1, value)
