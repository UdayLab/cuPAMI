# Fuzzy coverage patterns

`cuFuzzyCMine` finds fuzzy itemsets that cover many transactions with limited
overlap. It uses the pointwise maximum of memberships for coverage and the
pointwise minimum for overlap, with CUDA reductions.

```python
from cupami import cuFuzzyCMine

miner = cuFuzzyCMine("fuzzy.csv", minRF=0.30, minCS=0.75, maxOR=0.20)
miner.mine()
print(miner.getPatterns())
```

Input uses the [fuzzy text format](../../docs/fuzzy-data.md). CUDA mining
requires CuPy and an NVIDIA GPU.

See the [algorithm guide](../../docs/algorithms/cuFuzzyCMine.md) and
[notebook](../../notebooks/fuzzyCoveragePattern/cuFuzzyCMine.ipynb).
