"""Compare GPU fuzzy coverage with exhaustive CPU membership calculations."""
from itertools import combinations
from pathlib import Path
import math
import random
import tempfile
import unittest

from cupami import cuCMine, cuFuzzyCMine


def reference(rows, min_rf, min_cs, max_or):
    labels = set().union(*rows)
    totals = {label: math.fsum(row.get(label, 0) for row in rows) for label in labels}
    order = sorted((label for label in labels if totals[label] > 0 and
                    totals[label] / len(rows) >= min_rf),
                   key=lambda label: (-totals[label], label))
    result = {}
    for size in range(1, len(order) + 1):
        for pattern in combinations(order, size):
            for index, item in enumerate(pattern[1:], start=1):
                overlap = math.fsum(min(row.get(item, 0), max(row.get(label, 0)
                                    for label in pattern[:index])) for row in rows)
                if overlap / totals[item] > max_or:
                    break
            else:
                coverage = math.fsum(max(row.get(label, 0) for label in pattern) for row in rows)
                if coverage / len(rows) >= min_cs:
                    result['\t'.join(pattern)] = coverage
    return result


class FuzzyCMineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cuFuzzyCMine._getCudaModule()
        except (ImportError, RuntimeError) as error:
            raise unittest.SkipTest(str(error))

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'memberships.csv'

    def miner(self, rows, min_rf, min_cs, max_or):
        self.path.write_text(''.join(','.join(row) + ':' + ','.join(map(str, row.values())) + '\n'
                                     for row in rows))
        return cuFuzzyCMine(self.path, min_rf, min_cs, max_or)

    def test_manual_coverage_and_inclusive_overlap_boundary(self):
        rows = [{'A': .9, 'B': .1}, {'A': .8}, {'A': .1, 'B': .8}, {'B': .7}]
        miner = self.miner(rows, .4, .8, .125)
        miner.mine()
        self.assertEqual(miner.getPatterns(), {'A\tB': 3.2})
        self.assertEqual(list(miner.getPatternsAsDataFrame()), ['Patterns', 'Coverage'])
        output = self.path.with_name('patterns.txt')
        miner.save(output)
        self.assertEqual(output.read_text(), 'A\tB : 3.2\n')
        miner.mine()
        self.assertEqual(miner.getPatterns(), {'A\tB': 3.2})
        strict = self.miner(rows, .4, .8, .124)
        strict.mine()
        self.assertEqual(strict.getPatterns(), {})

    def test_prefix_growth_and_all_regions_eligible(self):
        rows = [{'A.L': 1, 'B': 1}, {'A.H': 1}, {'C': 1}, {}]
        miner = self.miner(rows, .25, .75, 0)
        miner.mine()
        self.assertEqual(miner.getPatterns(), {'A.H\tA.L\tC': 3, 'A.H\tB\tC': 3})

    def test_randomized_against_exhaustive_cpu(self):
        rng = random.Random(42)
        labels = ('A.L', 'A.H', 'B', 'C', 'D', 'E')
        for trial, count in enumerate((9, 33, 260)):
            rows = [{label: rng.randrange(5) / 4 for label in labels if rng.random() < .65}
                    for _ in range(count)]
            for limits in ((.1, .6, .5), (.2, .7, 1), (.25, .25, .75)):
                with self.subTest(trial=trial, limits=limits):
                    miner = self.miner(rows, *limits)
                    miner._EXTENSION_BATCH_SIZE = 2
                    miner.mine()
                    self.assertEqual(miner.getPatterns(), reference(rows, *limits))

    def test_binary_parity_with_cumine(self):
        rows = [['D', 'A'], ['A'], ['C', 'D'], ['B'], ['C'], ['A', 'C', 'D']]
        fuzzy_rows = [{item: 1 for item in row} for row in rows]
        for limits in ((.2, .5, .5), (1 / 6, 1, .75), (.3, .3, 0)):
            with self.subTest(limits=limits):
                fuzzy = self.miner(fuzzy_rows, *limits)
                binary = cuCMine(rows, *limits)
                fuzzy.mine()
                binary.mine()
                self.assertEqual(fuzzy.getPatterns(), binary.getPatterns())

    def test_empty_and_zero_membership_inputs(self):
        for rows in ([], [{}, {'A': 0}]):
            miner = self.miner(rows, .1, .1, 0)
            miner.mine()
            self.assertEqual(miner.getPatterns(), {})

    def test_zero_overlap_excludes_tiny_positive_membership(self):
        rows = [{'A': 1, 'B': 1e-20}, {'B': 1}]
        miner = self.miner(rows, .5, 1, 0)
        miner.mine()
        self.assertEqual(miner.getPatterns(), {})


if __name__ == '__main__':
    unittest.main()
