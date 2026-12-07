"""Multiple minimum support Eclat with CUDA tidset intersections."""

import csv
import time
from collections.abc import Mapping
from numbers import Integral
from pathlib import Path

from cupami.frequentPattern.cuEclat import cuEclat


class cuMSEclat(cuEclat):
    """Mine patterns whose support reaches the smallest MIS among their items.

    MIS is an item-to-count mapping or a two-column, headerless file. File
    columns use sep (tab by default). Items without a threshold are ignored.
    """

    def __init__(self, iFile, MIS, sep=None, use_gds="auto", use_gpu_io="auto"):
        loading_start = time.perf_counter()
        if isinstance(MIS, Mapping):
            thresholds = MIS.items()
        else:
            with Path(MIS).open(encoding="utf-8", newline="") as source:
                thresholds = [row for row in csv.reader(source, delimiter=sep or "\t") if row]
        self._mis = {}
        for item, value in thresholds:
            if isinstance(value, str):
                value = int(value)
            if isinstance(value, bool) or not isinstance(value, Integral) or value < 1:
                raise ValueError("MIS thresholds must be positive integer counts")
            self._mis[str(item).strip()] = int(value)
        super().__init__(iFile, min(self._mis.values(), default=1), sep, use_gds, use_gpu_io)
        self._loadingTime = time.perf_counter() - loading_start

    def _candidateItems(self, items, supports):
        candidates = []
        for i, support in enumerate(supports):
            if items[i] in self._mis and support >= self._minSup:
                candidates.append(i)
                self._recordPattern((items[i],), support)
        # A high-MIS singleton may fail alone but extend a lower-MIS prefix.
        # Ascending MIS keeps the threshold fixed throughout each prefix class.
        return sorted(candidates, key=lambda i: self._mis[items[i]])

    def _recordPattern(self, pattern, support):
        if support < self._mis[pattern[0]]:
            return False
        self._finalPatterns[tuple(sorted(pattern))] = int(support)
        return True


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputFile")
    parser.add_argument("outputFile")
    parser.add_argument("MIS")
    parser.add_argument("sep", nargs="?")
    args = parser.parse_args()
    miner = cuMSEclat(args.inputFile, args.MIS, args.sep)
    miner.mine()
    miner.save(args.outputFile)
    miner.printResults()
