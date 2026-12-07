"""GPU pattern-mining utilities with CUDA and experimental OpenCL backends."""

__version__ = "2026.12.01"

from .extras.syntheticDataGenerator import (
    BinaryTransactionalDatabase, QuantitativeTransactionalDatabase,
    TemporalDatabase, TransactionalDatabase,
)
from .frequentPattern import cuApriori, cuEclat, cuFPGrowth, clApriori
from .correlatedPattern import cuCoMine
from .multipleMinimumSupportBasedFrequentPattern import cuMSEclat
from .coveragePattern import cuCMine
from .fuzzyCoveragePattern import cuFuzzyCMine
from .fuzzyFrequentPattern import cuFFIMiner, cuMFFIMiner, cuMultiFuzzyBaseline
from .georeferencedFrequentPattern import cuSpatialEclat
from .periodicFrequentPattern import cuPFApriori, cuPFEclat, cuPFGrowth, gPFMiner
from .partialPeriodicPattern import cuPPPApriori, cuPPPEclat
from .extras.fileConverter import convertFile, convertTransactions

__all__ = [
    "TransactionalDatabase", "TemporalDatabase",
    "BinaryTransactionalDatabase", "QuantitativeTransactionalDatabase",
    "cuApriori", "cuEclat", "cuFPGrowth", "clApriori",
    "cuCoMine", "cuMSEclat",
    "cuCMine", "cuFuzzyCMine",
    "cuPFApriori", "cuPFEclat", "cuPFGrowth", "gPFMiner",
    "cuFFIMiner", "cuMFFIMiner", "cuMultiFuzzyBaseline", "cuSpatialEclat",
    "cuPPPApriori", "cuPPPEclat",
    "convertFile", "convertTransactions",
]
