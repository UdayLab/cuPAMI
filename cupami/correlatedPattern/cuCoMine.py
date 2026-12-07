"""Correlated frequent itemsets using CoMine's all-confidence and CUDA bitset joins."""

from pathlib import Path

from cupami.frequentPattern.cuEclat import cuEclat


class cuCoMine(cuEclat):
    """Mine patterns meeting minSup and minAllConf (inclusive, between 0 and 1).

    Results map tab-separated itemsets to (support count, all-confidence).
    Transaction sources, IO options and support units follow cuEclat.
    """

    def __init__(self, iFile, minSup, minAllConf, sep=None, use_gds="auto", use_gpu_io="auto"):
        if not (minSup > 0 and (minSup <= 1 or int(minSup) == minSup)):
            raise ValueError("minSup must be a positive count or fraction")
        self.minAllConf = float(minAllConf)
        if not 0 <= self.minAllConf <= 1:
            raise ValueError("minAllConf must be between 0 and 1")
        super().__init__(iFile, minSup, sep, use_gds, use_gpu_io)

    def _candidateItems(self, items, supports):
        self._singletonSupports = dict(zip(items, supports))
        return super()._candidateItems(items, supports)

    def _recordPattern(self, pattern, support):
        if support < self._minSup:
            return False
        confidence = support / max(self._singletonSupports[item] for item in pattern)
        if confidence < self.minAllConf:
            return False
        self._finalPatterns[pattern] = (int(support), confidence)
        return True

    def getPatternsAsDataFrame(self):
        import pandas as pd

        rows = [(pattern, *values) for pattern, values in self.getPatterns().items()]
        return pd.DataFrame(rows, columns=["Patterns", "Support", "AllConfidence"])

    def save(self, outputFile):
        with Path(outputFile).open("w", encoding="utf-8") as output:
            for pattern, (support, confidence) in sorted(self.getPatterns().items()):
                output.write(f"{pattern} : {support} : {confidence}\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputFile")
    parser.add_argument("outputFile")
    parser.add_argument("minSup")
    parser.add_argument("minAllConf", type=float)
    parser.add_argument("sep", nargs="?")
    args = parser.parse_args()
    try:
        minSup = int(args.minSup)
    except ValueError:
        minSup = float(args.minSup)
    miner = cuCoMine(args.inputFile, minSup, args.minAllConf, args.sep)
    miner.mine()
    miner.save(args.outputFile)
    miner.printResults()
