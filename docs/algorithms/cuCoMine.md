# cuCoMine

A correlated frequent itemset must meet both minimum support and minimum all-confidence. All-confidence divides the itemset's transaction count by the largest singleton count among its items. A singleton has all-confidence 1. Adding an item can only lower support or leave it unchanged, and the denominator can only increase or stay the same. The miner uses this property to prune CUDA bitset joins.

```python
from cupami import cuCoMine

rows = [["tea", "milk"], ["tea"], ["tea", "milk"]]
miner = cuCoMine(rows, minSup=2, minAllConf=0.6)
miner.mine()
assert miner.getPatterns()["milk\ttea"] == (2, 2 / 3)
```

Use an integer support count or a fraction in (0, 1]. Both cutoffs are inclusive. The miner accepts the same transaction inputs as cuEclat. Results contain support and all-confidence, available through `getPatterns()`, `getPatternsAsDataFrame()`, and `save(path)`.

The GPU search uses the pattern definition from [PAMI CoMine](https://github.com/UdayLab/PAMI/blob/main/PAMI/correlatedPattern/basic/CoMine.py).
