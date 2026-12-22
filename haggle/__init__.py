"""Search Kaggle datasets, inspect them, and download them once, as mappings.

>>> from haggle import KaggleDatasets
>>> s = KaggleDatasets()  # doctest: +SKIP
>>> list(s.search("word frequency"))  # doctest: +SKIP
>>> s.describe("rtatman/english-word-frequency")["description"]  # doctest: +SKIP
>>> s["rtatman/english-word-frequency"]["unigram_freq.csv"]  # doctest: +SKIP
"""

from haggle.dacc import (
    KaggleCredentialsError,
    KaggleDatasetInfoReader,
    KaggleDatasets,
    get_kaggle_dataset,
)

__all__ = [
    "KaggleCredentialsError",
    "KaggleDatasetInfoReader",
    "KaggleDatasets",
    "get_kaggle_dataset",
]
