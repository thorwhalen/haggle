# haggle.dacc

Kaggle datasets as mappings: search, inspect, download once, read from a local copy.

[`KaggleDatasets`](#haggle.dacc.KaggleDatasets) is the facade. Its keys are dataset refs (`owner/dataset`,
or the dataset’s URL) and its values the downloaded files, themselves a mapping.
Listing it is local; [`KaggleDatasets.search()`](#haggle.dacc.KaggleDatasets.search) is remote; getting a dataset
looks in the local folder first and downloads it when it is not there.

Under the root folder (`~/haggle`, or `$HAGGLE_ROOTDIR`):

```default
zips/<owner>/<dataset>.zip     the datasets, as Kaggle serves them
meta/<owner>/<dataset>.json    their records: from searches, and from describe
```

Nothing here logs in to Kaggle before a call needs it.

### Module Attributes

| [`KaggleApi`](#haggle.dacc.KaggleApi)                 | The `kaggle` package authenticates *when it is imported*, so it is imported (and the API authenticated) on first use, never at `import haggle`.   |
|----------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------|
| [`FILES_PAGE_SIZE`](#haggle.dacc.FILES_PAGE_SIZE)           | How many files of a dataset are asked for at a time.                                                                                              |
| [`CREDENTIALS_HELP_KAGGLE_1`](#haggle.dacc.CREDENTIALS_HELP_KAGGLE_1) | `kaggle` 1, the last for Python 3.10, knows neither `kaggle auth` nor the tokens.                                                                 |

### Functions

| `clog`(condition, \*args)                                                                       |                                                                       |
|-------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------|
| [`get_kaggle_dataset`](#haggle.dacc.get_kaggle_dataset)(dataset[, rootdir])         | Get a Kaggle dataset.                                                 |
| [`handle_missing_dir`](#haggle.dacc.handle_missing_dir)(dirpath[, prefix_msg, ...]) | Make a folder that is missing; a person at a terminal is asked first. |
| [`owner_and_dataset_slugs`](#haggle.dacc.owner_and_dataset_slugs)(ref)                   | The owner and dataset slugs of a ref.                                 |

### Classes

| [`DataInfoPaggedItems`](#haggle.dacc.DataInfoPaggedItems)()                              | Pages of items, each item found by its `ref`.                                                                |
|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------|
| [`KaggleBytesDatasetReader`](#haggle.dacc.KaggleBytesDatasetReader)(\*[, group, ...])         | Downloads a dataset and gives the bytes of its zip file.                                                     |
| [`KaggleDatasetInfoReader`](#haggle.dacc.KaggleDatasetInfoReader)(\*[, group, sort_by, ...]) | The datasets a search finds: a mapping from refs to [`Record`](#haggle.dacc.Record). |
| [`KaggleDatasetReader`](#haggle.dacc.KaggleDatasetReader)(\*[, group, sort_by, ...])     | Downloads a dataset and gives its files, as a mapping from names to bytes.                                   |
| [`KaggleDatasets`](#haggle.dacc.KaggleDatasets)([rootdir, cache_metas_on_search])   | Kaggle datasets by ref (`owner/dataset`) or URL, downloaded once.                                            |
| [`KaggleMeta`](#haggle.dacc.KaggleMeta)(rootdir)                                | The records of datasets: the local one, or else Kaggle's, which is then kept.                                |
| [`KaggleMetadataReader`](#haggle.dacc.KaggleMetadataReader)(\*[, group, sort_by, ...])    | The full record of a dataset, its description and licences included.                                         |
| [`LocalKaggleMeta`](#haggle.dacc.LocalKaggleMeta)(rootdir)                           | The records of datasets in a local folder.                                                                   |
| [`LocalKaggleZips`](#haggle.dacc.LocalKaggleZips)(rootdir)                           | The datasets in a local folder: each a mapping from file names to bytes.                                     |
| [`Record`](#haggle.dacc.Record)                                             | What Kaggle says of a dataset (or a file): a dict, whose keys can be read as attributes too.                 |

### Exceptions

| [`KaggleCredentialsError`](#haggle.dacc.KaggleCredentialsError)   | There are no usable Kaggle credentials; the message says how to get them.   |
|---------------------------------------------------------------------------|-----------------------------------------------------------------------------|

### haggle.dacc.CREDENTIALS_HELP_KAGGLE_1 *= 'Kaggle needs credentials for this. Create a free account, make a legacy API key at\\nhttps://www.kaggle.com/settings/api, and save the kaggle.json it gives as\\n~/.kaggle/kaggle.json (or set KAGGLE_USERNAME and KAGGLE_KEY).\\nThe newer tokens need kaggle 2, which needs Python 3.11 or later.'*

`kaggle` 1, the last for Python 3.10, knows neither `kaggle auth` nor the tokens.

### *class* haggle.dacc.DataInfoPaggedItems

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Pages of items, each item found by its `ref`.

### haggle.dacc.FILES_PAGE_SIZE *= 200*

How many files of a dataset are asked for at a time.

### haggle.dacc.KaggleApi *= None*

The `kaggle` package authenticates *when it is imported*, so it is imported (and the
API authenticated) on first use, never at `import haggle`. Assign a class here to
inject another implementation (tests do).

### *class* haggle.dacc.KaggleBytesDatasetReader(`*`, group=None, sort_by=None, filetype=None, license=None, tagids=None, search=None, user=None, start_page=1, max_n_pages=10, warn_if_there_are_more_items=False, \*\*kwargs)

Bases: [`KaggleDatasetInfoReader`](#haggle.dacc.KaggleDatasetInfoReader)

Downloads a dataset and gives the bytes of its zip file.

Any ref can be asked for, not only those the search found.

```pycon
>>> s = KaggleBytesDatasetReader()
>>> v = s['rtatman/english-word-frequency']
>>> type(v)
<class 'bytes'>
```

#### download(ref, folder)

Download a dataset into `folder`; returns the path of its zip file.

### *exception* haggle.dacc.KaggleCredentialsError

Bases: [`OSError`](https://docs.python.org/3/builtins/exceptions.html#OSError)

There are no usable Kaggle credentials; the message says how to get them.

### *class* haggle.dacc.KaggleDatasetInfoReader(`*`, group=None, sort_by=None, filetype=None, license=None, tagids=None, search=None, user=None, start_page=1, max_n_pages=10, warn_if_there_are_more_items=False, \*\*kwargs)

Bases: `_Head`, [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)

The datasets a search finds: a mapping from refs to [`Record`](#haggle.dacc.Record).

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

### *class* haggle.dacc.KaggleDatasetReader(`*`, group=None, sort_by=None, filetype=None, license=None, tagids=None, search=None, user=None, start_page=1, max_n_pages=10, warn_if_there_are_more_items=False, \*\*kwargs)

Bases: [`KaggleBytesDatasetReader`](#haggle.dacc.KaggleBytesDatasetReader)

Downloads a dataset and gives its files, as a mapping from names to bytes.

### *class* haggle.dacc.KaggleDatasets(rootdir='/home/runner/haggle', cache_metas_on_search=True)

Bases: [`LocalKaggleZips`](#haggle.dacc.LocalKaggleZips)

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

The datasets Kaggle finds, by ref; `filters` are those of [`KaggleDatasetInfoReader`](#haggle.dacc.KaggleDatasetInfoReader).

### *class* haggle.dacc.KaggleMeta(rootdir)

Bases: [`LocalKaggleMeta`](#haggle.dacc.LocalKaggleMeta)

The records of datasets: the local one, or else Kaggle’s, which is then kept.

#### refresh(k)

Ask Kaggle for the full record of a dataset, and add it to what is kept.

### *class* haggle.dacc.KaggleMetadataReader(`*`, group=None, sort_by=None, filetype=None, license=None, tagids=None, search=None, user=None, start_page=1, max_n_pages=10, warn_if_there_are_more_items=False, \*\*kwargs)

Bases: [`KaggleDatasetInfoReader`](#haggle.dacc.KaggleDatasetInfoReader)

The full record of a dataset, its description and licences included.

#### files(k)

The files of a dataset, without downloading it: a list of [`Record`](#haggle.dacc.Record).

### *class* haggle.dacc.LocalKaggleMeta(rootdir)

Bases: `_LocalByRef`

The records of datasets in a local folder.

#### append(item)

Store a record under its own `ref`, over what is kept of it.

A search gives no description or licences: what [`KaggleMeta.refresh()`](#haggle.dacc.KaggleMeta.refresh) found stays.

#### extend(items)

Store each record under its own `ref`.

### *class* haggle.dacc.LocalKaggleZips(rootdir)

Bases: `_LocalByRef`

The datasets in a local folder: each a mapping from file names to bytes.

### *class* haggle.dacc.Record

Bases: [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

What Kaggle says of a dataset (or a file): a dict, whose keys can be read as attributes too.

The keys are those of Kaggle’s JSON. The Python API writes them in snake case,
and both work:

```pycon
>>> r = Record(ref="ada/loaves", totalBytes=12)
>>> r["totalBytes"], r.total_bytes, r.ref
(12, 12, 'ada/loaves')
```

### haggle.dacc.get_kaggle_dataset(dataset, rootdir='/home/runner/haggle')

Get a Kaggle dataset.

* **Parameters:**
  **dataset** – Either a Kaggle dataset ref (“owner/dataset”) or an http(s) Kaggle URL
  of the form “[https://www.kaggle.com/datasets](https://www.kaggle.com/datasets)/<owner>/<dataset>”.

### Examples

```pycon
>>> get_kaggle_dataset('https://www.kaggle.com/datasets/rtatman/emojinet')
...
```

### haggle.dacc.handle_missing_dir(dirpath, prefix_msg='', ask_first=True, verbose=True)

Make a folder that is missing; a person at a terminal is asked first.

### haggle.dacc.owner_and_dataset_slugs(ref)

The owner and dataset slugs of a ref.

```pycon
>>> owner_and_dataset_slugs("ada/loaves")
('ada', 'loaves')
```
