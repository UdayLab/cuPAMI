# cuFuzzyCMine

Find fuzzy itemsets that cover many transactions with limited overlap between
an ordered prefix and the next item. Use pre-fuzzified `labels:memberships`
input in the [fuzzy text format](../fuzzy-data.md). Missing labels have
membership zero. Keep each eligible label, including multiple regions of the
same base item.

```python
from cupami import cuFuzzyCMine

miner = cuFuzzyCMine('fuzzy.csv', minRF=0.30, minCS=0.75, maxOR=0.20)
miner.mine()
print(miner.getPatterns())
```

For this `fuzzy.csv`, the output is `{'A\tB': 3.2}`.

```text
A,B:0.9,0.1
A:0.8
A,B:0.1,0.8
B:0.7
```

`A` and `B` have average memberships of 45% and 40%. The pointwise maximum
is `[0.9, 0.8, 0.8, 0.7]`, giving total coverage 3.2 and coverage support
80%. The pointwise minimum sums to 0.2. Adding `B` to `A` therefore gives
overlap `0.2 / 1.6`, or 12.5%.

| Parameter | Meaning |
|---|---|
| `minRF` | Minimum average membership of each label, in `(0, 1]` |
| `minCS` | Minimum average of the pointwise maxima, in `(0, 1]` |
| `maxOR` | Maximum sum of the pointwise minima divided by the added item's total membership, in `[0, 1]` |
| `sep` | Optional delimiter for the fuzzy text input |

Ratios include equality. Comparisons at nonzero thresholds allow a relative
tolerance of `1e-12` for float64 arithmetic. `maxOR=0` requires zero overlap.
The denominator for `minRF` and `minCS` includes explicit empty transactions
(`:`). Blank lines are ignored. `cuCMine` omits empty rows, so compare binary
memberships on inputs that retain the same transactions.

Items are sorted by descending total membership, breaking equal totals
lexically. Each extension must meet `maxOR` against the prefix union. Only
`maxOR` limits growth after singleton filtering. Every reported pattern,
including singletons, must meet `minCS`.

`getPatterns()` maps tab-separated labels to absolute fuzzy coverage sums.
`getPatternsAsDataFrame()` has `Patterns` and `Coverage` columns. `save()`
writes `pattern : coverage` lines. The loading and mining methods report
seconds.

```bash
python cupami/fuzzyCoveragePattern/cuFuzzyCMine.py fuzzy.csv coverage.txt 0.30 0.75 0.20
```

CUDA mining requires CuPy and an NVIDIA GPU. The miner shares the CPU reader
with `cuFFIMiner` and stores one float64 membership row per retained label on
the GPU. A GPU block per extension reduces overlap and coverage in batches.
Each active prefix retains its pointwise maximum, so GPU memory depends on the
number of retained labels, number of transactions, and search depth.

The scoring combines the ordered overlap definition from the
[CMine model](https://archives.iw3c2.org/www2011/proceedings/companion/p131.pdf)
with the max/min operators in
[Zadeh's fuzzy set model](https://people.eecs.berkeley.edu/~pister/publications/FamousPapers/Zadeh65FuzzySets.pdf).
