# haggle

Search Kaggle datasets, inspect them, and download them once, as mappings.

```pycon
>>> from haggle import KaggleDatasets
>>> s = KaggleDatasets()
>>> list(s.search("word frequency"))
>>> s.describe("rtatman/english-word-frequency")["description"]
>>> s["rtatman/english-word-frequency"]["unigram_freq.csv"]
```

### Functions

| [`get_kaggle_dataset`](#haggle.get_kaggle_dataset)(dataset[, rootdir])   | Get a Kaggle dataset.   |
|-------------------------------------------------------------------------------------------|-------------------------|

### Classes

| [`KaggleDatasetInfoReader`](#haggle.KaggleDatasetInfoReader)(\*[, group, sort_by, ...])   | The datasets a search finds: a mapping from refs to `Record`.     |
|-------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------|
| [`KaggleDatasets`](#haggle.KaggleDatasets)([rootdir, cache_metas_on_search])     | Kaggle datasets by ref (`owner/dataset`) or URL, downloaded once. |

### Exceptions

| [`KaggleCredentialsError`](#haggle.KaggleCredentialsError)   | There are no usable Kaggle credentials; the message says how to get them.   |
|---------------------------------------------------------------------------|-----------------------------------------------------------------------------|

### *exception* haggle.KaggleCredentialsError

Bases: [`OSError`](https://docs.python.org/3/builtins/exceptions.html#OSError)

There are no usable Kaggle credentials; the message says how to get them.

### *class* haggle.KaggleDatasetInfoReader(`*`, group=None, sort_by=None, filetype=None, license=None, tagids=None, search=None, user=None, start_page=1, max_n_pages=10, warn_if_there_are_more_items=False, \*\*kwargs)

Bases: `_Head`, [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)

The datasets a search finds: a mapping from refs to `Record`.

It asks Kaggle once, when it is first read, page by page up to `max_n_pages`.

```pycon
>>> found = KaggleDatasetInfoReader(search='coronavirus covid')
>>> found = KaggleDatasetInfoReader(
...         user='sudalairajkumar', start_page=1, max_n_pages=2)
```

#### cut_short

True once `max_n_pages` stopped the listing before Kaggle did

#### max_pages_reached

True once Kaggle had no further page

### *class* haggle.KaggleDatasets(rootdir='/home/runner/haggle', cache_metas_on_search=True)

Bases: [`LocalKaggleZips`](haggle.dacc.html.md#haggle.dacc.LocalKaggleZips)

Kaggle datasets by ref (`owner/dataset`) or URL, downloaded once.

```pycon
>>> s = KaggleDatasets()
>>> list(s.search('word frequency'))
>>> s.describe('rtatman/english-word-frequency')
>>> s.files('rtatman/english-word-frequency')
>>> files = s['rtatman/english-word-frequency']
>>> files['unigram_freq.csv'][:10]
b'word,count'
```

#### describe(dataset)

The full record of a dataset (its description and licences), asked of Kaggle now.

#### download(dataset)

Download a dataset, over the local copy if there is one; returns the path of its zip.

#### files(dataset)

The names and sizes of a dataset’s files, asked of Kaggle without downloading it.

#### *property* kaggle_api

The authenticated `kaggle.KaggleApi`, for what haggle does not cover.

#### search(search_term=None, \*\*filters)

The datasets Kaggle finds, by ref; `filters` are those of [`KaggleDatasetInfoReader`](#haggle.KaggleDatasetInfoReader).

### haggle.get_kaggle_dataset(dataset, rootdir='/home/runner/haggle')

Get a Kaggle dataset.

* **Parameters:**
  **dataset** – Either a Kaggle dataset ref (“owner/dataset”) or an http(s) Kaggle URL
  of the form “[https://www.kaggle.com/datasets](https://www.kaggle.com/datasets)/<owner>/<dataset>”.

### Examples

```pycon
>>> get_kaggle_dataset('https://www.kaggle.com/datasets/rtatman/emojinet')
...
```

### Modules

| [`dacc`](haggle.dacc.html.md#module-haggle.dacc)             | Kaggle datasets as mappings: search, inspect, download once, read from a local copy.   |
|--------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------|
| [`small_test`](haggle.small_test.html.md#module-haggle.small_test) | Some tests                                                                             |
