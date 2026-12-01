"""CUDA fuzzy coverage using CMine's ordered search and Zadeh's max/min sets."""

# SPDX-License-Identifier: GPL-3.0-or-later

from functools import lru_cache, partial
import math
from pathlib import Path
import sys
import time

import numpy as np

if __name__ == '__main__' and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = 'cupami.fuzzyCoveragePattern'

from ..fuzzyFrequentPattern._fuzzy import singleton_supports
from ..fuzzyFrequentPattern.cuFFIMiner import cuFFIMiner
from ..coveragePattern.cuCMine import _coveragePrefixes, cuCMine


_SOURCE = r'''
extern "C" __global__ void extension_scores(
    const double* prefix, const double* items, unsigned long long transactions,
    double* overlaps, double* coverages) {
    unsigned int thread = threadIdx.x;
    const double* item = items + (unsigned long long)blockIdx.x * transactions;
    __shared__ double overlap_partial[256], coverage_partial[256];
    double overlap = 0, coverage = 0;
    for (unsigned long long row = thread; row < transactions; row += blockDim.x) {
        overlap += fmin(prefix[row], item[row]);
        coverage += fmax(prefix[row], item[row]);
    }
    overlap_partial[thread] = overlap;
    coverage_partial[thread] = coverage;
    __syncthreads();
    for (unsigned int stride = blockDim.x / 2; stride; stride >>= 1) {
        if (thread < stride) {
            overlap_partial[thread] += overlap_partial[thread + stride];
            coverage_partial[thread] += coverage_partial[thread + stride];
        }
        __syncthreads();
    }
    if (thread == 0) {
        overlaps[blockIdx.x] = overlap_partial[0];
        coverages[blockIdx.x] = coverage_partial[0];
    }
}
'''


@lru_cache(maxsize=None)
def _extensionKernel(device):
    import cupy as cp

    return cp.RawKernel(_SOURCE, 'extension_scores')


class cuFuzzyCMine(cuFFIMiner):
    """Mine fuzzy itemsets with high coverage and limited overlap on CUDA.

    Input uses the fuzzy ``labels:memberships`` format accepted by cuFFIMiner.
    Every fuzzy label is eligible independently, including multiple regions of
    the same base item. ``minRF`` and ``minCS`` are ratios in (0, 1]; ``maxOR``
    is in [0, 1]. Sort labels by decreasing membership sum, breaking ties
    lexically. Missing memberships are zero. Explicit empty rows (``:``)
    count in the denominator and blank lines are ignored.

    Coverage is the sum of the pointwise maximum memberships. An extension
    must pass the overlap test against its prefix, measured as the sum of the
    pointwise minima divided by the new item's membership sum. ``minCS``
    filters the output, and ``getPatterns()`` returns absolute coverage sums.
    """

    _EXTENSION_BATCH_SIZE = 4096

    def __init__(self, iFile, minRF, minCS, maxOR, sep=None):
        self.minRF = cuCMine._ratio('minRF', minRF, allow_zero=False)
        self.minCS = cuCMine._ratio('minCS', minCS, allow_zero=False)
        self.maxOR = cuCMine._ratio('maxOR', maxOR, allow_zero=True)
        # cuFFIMiner supplies fuzzy input and reporting. Its minSup is unused.
        super().__init__(iFile, 1, sep=sep)

    @staticmethod
    def _meetsMinimum(ratio, threshold):
        return ratio >= threshold or math.isclose(ratio, threshold, rel_tol=1e-12)

    def _extensions(self, cp, pattern, covered, _coverage, start, matrix, supports):
        kernel = _extensionKernel(cp.cuda.runtime.getDevice())
        for begin in range(start, len(supports), self._EXTENSION_BATCH_SIZE):
            end = min(begin + self._EXTENSION_BATCH_SIZE, len(supports))
            scores = cp.empty((2, end - begin), dtype=cp.float64)
            kernel((end - begin,), (256,), (covered, matrix[begin:end],
                   np.uint64(self._transactionCount), scores[0], scores[1]))
            overlaps, coverages = cp.asnumpy(scores)
            for item, (overlap, coverage) in enumerate(zip(overlaps, coverages), start=begin):
                if self.maxOR == 0:
                    accepted = overlap == 0
                else:
                    accepted = self._meetsMinimum(self.maxOR, overlap / supports[item])
                if accepted:
                    yield pattern + (item,), cp.maximum(covered, matrix[item]), float(coverage), item + 1

    def mine(self):
        """Evaluate ordered prefixes with CUDA coverage and overlap reductions."""
        self._startTime = self._endTime = time.perf_counter()
        self._finalPatterns = {}
        cp = self._getCudaModule()
        if self._labels:
            columns, values = cp.asarray(self._columns), cp.asarray(self._memberships)
            totals = singleton_supports(cp, columns, values, len(self._labels))
            order = sorted((i for i, total in enumerate(totals) if total > 0 and
                            self._meetsMinimum(total / self._transactionCount, self.minRF)),
                           key=lambda i: (-totals[i], self._labels[i]))
            if order:
                matrix = self._membershipMatrix(cp, columns, values, order)
                supports = [totals[i] for i in order]
                labels = [self._labels[i] for i in order]
                extend = partial(self._extensions, cp, matrix=matrix, supports=supports)
                for pattern, coverage in _coveragePrefixes(matrix, supports, extend):
                    if self._meetsMinimum(coverage / self._transactionCount, self.minCS):
                        self._finalPatterns[tuple(labels[i] for i in pattern)] = coverage
        cp.cuda.get_current_stream().synchronize()
        self._endTime = time.perf_counter()

    def getPatternsAsDataFrame(self):
        """Return tab-separated pattern names and absolute fuzzy coverage."""
        return super().getPatternsAsDataFrame().rename(columns={'Support': 'Coverage'})

    def printResults(self):
        cuCMine.printResults(self)


if __name__ == '__main__':
    if len(sys.argv) not in (6, 7):
        sys.exit('Usage: python -m cupami.fuzzyCoveragePattern.cuFuzzyCMine '
                 '<inputFile> <outputFile> <minRF> <minCS> <maxOR> [sep]')
    miner = cuFuzzyCMine(sys.argv[1], *map(float, sys.argv[3:6]),
                         sep=sys.argv[6] if len(sys.argv) == 7 else None)
    miner.mine()
    miner.save(sys.argv[2])
    miner.printResults()
