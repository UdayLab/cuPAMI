# cuMSEclat

Assign each item a positive integer minimum item support (MIS). An itemset qualifies when its transaction count reaches the **smallest** MIS among its members. In this example milk falls below its own threshold, while the pair qualifies at tea's threshold of 2.

```python
from cupami import cuMSEclat

rows = [["tea", "milk"], ["tea"], ["tea", "milk"]]
miner = cuMSEclat(rows, MIS={"tea": 2, "milk": 3})
miner.mine()
assert miner.getPatterns() == {"tea": 3, "milk\ttea": 2}
```

Pass thresholds as a mapping or a headerless file with one item and count per row, separated by a tab or the supplied `sep`. Items without a threshold are excluded. Transaction inputs and output methods follow cuEclat.

The miner uses [PAMI MSECLAT's frequency rule](https://github.com/UdayLab/PAMI/blob/main/PAMI/multipleMinimumSupportBasedFrequentPattern/basic/MSECLAT.py). It visits items in ascending MIS order so each prefix keeps its lowest threshold as the GPU intersects more transaction bitsets.
