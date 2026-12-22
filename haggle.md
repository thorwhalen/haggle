> built 2026-12-22 03:51 UTC from 9b21202 (master) · haggle 0.1.23. Details: build_info.json

# index.html.md

# haggle

Search, inspect and download [Kaggle](https://www.kaggle.com/) datasets from Python. Each dataset is downloaded once, and reads as a dict of its files.

```bash
pip install haggle
```

```python
from haggle import KaggleDatasets

s = KaggleDatasets()
list(s.search("word frequency"))                 # refs: 'rtatman/english-word-frequency', ...
files = s["rtatman/english-word-frequency"]      # downloaded the first time, then read from disk
files["unigram_freq.csv"]                        # the bytes of one file, without unzipping
```

Searching and downloading need a free Kaggle account: see [Credentials]().

## For agents

- **Follow the shipped skill**, [`haggle/data/skills/haggle/SKILL.md`](haggle/data/skills/haggle/SKILL.md): search, inspect, download, and what to do on each error. To install it, copy or link that folder into your skills folder (`~/.claude/skills/` for Claude Code).
- Look before you download: `s.describe(ref)` gives the description and licences, `s.files(ref)` the file names and sizes. Neither downloads the dataset.
- Any `https://www.kaggle.com/datasets/<owner>/<dataset>` URL works in place of a ref.
- Nothing prompts when there is no terminal, and importing haggle neither logs in nor touches the disk. Without credentials, the first call to Kaggle raises `KaggleCredentialsError`, which says how to get them.

| To                                     | Do                                                                                         |
|----------------------------------------|--------------------------------------------------------------------------------------------|
| search                                 | `s.search("terms", sort_by="votes", filetype="csv", license="cc", user=..., max_size=...)` |
| read what Kaggle says of a dataset     | `s.describe(ref)`; `s.meta[ref]` prefers the copy kept from a search                       |
| list its files without downloading     | `s.files(ref)`                                                                             |
| get it                                 | `s[ref]`: a mapping from file names to bytes                                               |
| get the zip’s path                     | `s.path_of(ref)`                                                                           |
| see what is on disk                    | `list(s)`, `ref in s`                                                                      |
| download again, or drop the local copy | `s.download(ref)`, `del s[ref]`                                                            |

## By hand

### Search

A search result is a mapping too: refs to records, which read as dicts, so they make a table directly.

```python
import pandas as pd

results = s.search("word frequency")
df = pd.DataFrame(results.values())[["ref", "title", "downloadCount", "totalBytes"]]
df.set_index("ref").sort_values("downloadCount", ascending=False).head()
```

| ref                            | title                  |   downloadCount |   totalBytes |
|--------------------------------|------------------------|-----------------|--------------|
| jealousleopard/goodreadsbooks  | Goodreads-books        |           19532 |       637338 |
| yekenot/fasttext-crawl-300d-2m | FastText crawl 300d 2M |            5665 |   1545551987 |
| rtatman/english-word-frequency | English Word Frequency |            3079 |      2236581 |

It asks Kaggle for at most ten pages; `max_n_pages=` changes that.

### Read a dataset

```python
from io import BytesIO

files = s["rtatman/english-word-frequency"]
list(files)                                              # ['unigram_freq.csv']
df = pd.read_csv(BytesIO(files["unigram_freq.csv"]))     # 333333 rows: word, count
```

### Where things are kept

`KaggleDatasets(rootdir)` keeps everything under `rootdir`: by default `~/haggle`, or the folder in the environment variable `HAGGLE_ROOTDIR`.

```text
zips/<owner>/<dataset>.zip      the datasets, as Kaggle serves them
meta/<owner>/<dataset>.json     their records, from searches and from describe
```

`s.meta` is a mapping over the second folder, so what you found before makes one table: `pd.DataFrame(s.meta.values())`. To keep no records of searches: `KaggleDatasets(cache_metas_on_search=False)`.

### Beyond datasets

haggle covers datasets. `s.kaggle_api` is the authenticated [`kaggle.KaggleApi`](https://github.com/Kaggle/kaggle-cli), for competitions, models and notebooks.

## Credentials

Create a free account on [kaggle.com](https://www.kaggle.com/), then do one of these:

- run `kaggle auth login`, which opens a browser and leaves nothing to copy (Python 3.11 or later);
- make a token at [kaggle.com/settings/api](https://www.kaggle.com/settings/api), and put it in the environment variable `KAGGLE_API_TOKEN` or in the file `~/.kaggle/access_token`.

An older `~/.kaggle/kaggle.json`, or `KAGGLE_USERNAME` with `KAGGLE_KEY`, still works, and is what Python 3.10 needs. Keep the file to yourself: `chmod 600 ~/.kaggle/*`.

## The name

*Haggle*, /ˈhaɡəl/: to wrangle over a price or the terms of an agreement. It rhymes with Kaggle.


# api.html.md

# API reference

| [`haggle`](_autosummary/haggle.html.md#module-haggle)   | Search Kaggle datasets, inspect them, and download them once, as mappings.   |
|-------------------------------------------------------------------------|------------------------------------------------------------------------------|


# _autosummary/haggle.html.md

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

| [`get_kaggle_dataset`](_autosummary/haggle.html.md#haggle.get_kaggle_dataset)(dataset[, rootdir])   | Get a Kaggle dataset.   |
|-------------------------------------------------------------------------------------------|-------------------------|

### Classes

| [`KaggleDatasetInfoReader`](_autosummary/haggle.html.md#haggle.KaggleDatasetInfoReader)(\*[, group, sort_by, ...])   | The datasets a search finds: a mapping from refs to `Record`.     |
|-------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------|
| [`KaggleDatasets`](_autosummary/haggle.html.md#haggle.KaggleDatasets)([rootdir, cache_metas_on_search])     | Kaggle datasets by ref (`owner/dataset`) or URL, downloaded once. |

### Exceptions

| [`KaggleCredentialsError`](_autosummary/haggle.html.md#haggle.KaggleCredentialsError)   | There are no usable Kaggle credentials; the message says how to get them.   |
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

Bases: [`LocalKaggleZips`](_autosummary/haggle.dacc.html.md#haggle.dacc.LocalKaggleZips)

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

The datasets Kaggle finds, by ref; `filters` are those of [`KaggleDatasetInfoReader`](_autosummary/haggle.html.md#haggle.KaggleDatasetInfoReader).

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

| [`dacc`](_autosummary/haggle.dacc.html.md#module-haggle.dacc)             | Kaggle datasets as mappings: search, inspect, download once, read from a local copy.   |
|--------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------|
| [`small_test`](_autosummary/haggle.small_test.html.md#module-haggle.small_test) | Some tests                                                                             |


# _autosummary/haggle.dacc.html.md

# haggle.dacc

Kaggle datasets as mappings: search, inspect, download once, read from a local copy.

[`KaggleDatasets`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleDatasets) is the facade. Its keys are dataset refs (`owner/dataset`,
or the dataset’s URL) and its values the downloaded files, themselves a mapping.
Listing it is local; [`KaggleDatasets.search()`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleDatasets.search) is remote; getting a dataset
looks in the local folder first and downloads it when it is not there.

Under the root folder (`~/haggle`, or `$HAGGLE_ROOTDIR`):

```default
zips/<owner>/<dataset>.zip     the datasets, as Kaggle serves them
meta/<owner>/<dataset>.json    their records: from searches, and from describe
```

Nothing here logs in to Kaggle before a call needs it.

### Module Attributes

| [`KaggleApi`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleApi)                 | The `kaggle` package authenticates *when it is imported*, so it is imported (and the API authenticated) on first use, never at `import haggle`.   |
|----------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------|
| [`FILES_PAGE_SIZE`](_autosummary/haggle.dacc.html.md#haggle.dacc.FILES_PAGE_SIZE)           | How many files of a dataset are asked for at a time.                                                                                              |
| [`CREDENTIALS_HELP_KAGGLE_1`](_autosummary/haggle.dacc.html.md#haggle.dacc.CREDENTIALS_HELP_KAGGLE_1) | `kaggle` 1, the last for Python 3.10, knows neither `kaggle auth` nor the tokens.                                                                 |

### Functions

| `clog`(condition, \*args)                                                                       |                                                                       |
|-------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------|
| [`get_kaggle_dataset`](_autosummary/haggle.dacc.html.md#haggle.dacc.get_kaggle_dataset)(dataset[, rootdir])         | Get a Kaggle dataset.                                                 |
| [`handle_missing_dir`](_autosummary/haggle.dacc.html.md#haggle.dacc.handle_missing_dir)(dirpath[, prefix_msg, ...]) | Make a folder that is missing; a person at a terminal is asked first. |
| [`owner_and_dataset_slugs`](_autosummary/haggle.dacc.html.md#haggle.dacc.owner_and_dataset_slugs)(ref)                   | The owner and dataset slugs of a ref.                                 |

### Classes

| [`DataInfoPaggedItems`](_autosummary/haggle.dacc.html.md#haggle.dacc.DataInfoPaggedItems)()                              | Pages of items, each item found by its `ref`.                                                                |
|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------|
| [`KaggleBytesDatasetReader`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleBytesDatasetReader)(\*[, group, ...])         | Downloads a dataset and gives the bytes of its zip file.                                                     |
| [`KaggleDatasetInfoReader`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleDatasetInfoReader)(\*[, group, sort_by, ...]) | The datasets a search finds: a mapping from refs to [`Record`](_autosummary/haggle.dacc.html.md#haggle.dacc.Record). |
| [`KaggleDatasetReader`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleDatasetReader)(\*[, group, sort_by, ...])     | Downloads a dataset and gives its files, as a mapping from names to bytes.                                   |
| [`KaggleDatasets`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleDatasets)([rootdir, cache_metas_on_search])   | Kaggle datasets by ref (`owner/dataset`) or URL, downloaded once.                                            |
| [`KaggleMeta`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleMeta)(rootdir)                                | The records of datasets: the local one, or else Kaggle's, which is then kept.                                |
| [`KaggleMetadataReader`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleMetadataReader)(\*[, group, sort_by, ...])    | The full record of a dataset, its description and licences included.                                         |
| [`LocalKaggleMeta`](_autosummary/haggle.dacc.html.md#haggle.dacc.LocalKaggleMeta)(rootdir)                           | The records of datasets in a local folder.                                                                   |
| [`LocalKaggleZips`](_autosummary/haggle.dacc.html.md#haggle.dacc.LocalKaggleZips)(rootdir)                           | The datasets in a local folder: each a mapping from file names to bytes.                                     |
| [`Record`](_autosummary/haggle.dacc.html.md#haggle.dacc.Record)                                             | What Kaggle says of a dataset (or a file): a dict, whose keys can be read as attributes too.                 |

### Exceptions

| [`KaggleCredentialsError`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleCredentialsError)   | There are no usable Kaggle credentials; the message says how to get them.   |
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

Bases: [`KaggleDatasetInfoReader`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleDatasetInfoReader)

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

The datasets a search finds: a mapping from refs to [`Record`](_autosummary/haggle.dacc.html.md#haggle.dacc.Record).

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

Bases: [`KaggleBytesDatasetReader`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleBytesDatasetReader)

Downloads a dataset and gives its files, as a mapping from names to bytes.

### *class* haggle.dacc.KaggleDatasets(rootdir='/home/runner/haggle', cache_metas_on_search=True)

Bases: [`LocalKaggleZips`](_autosummary/haggle.dacc.html.md#haggle.dacc.LocalKaggleZips)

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

The datasets Kaggle finds, by ref; `filters` are those of [`KaggleDatasetInfoReader`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleDatasetInfoReader).

### *class* haggle.dacc.KaggleMeta(rootdir)

Bases: [`LocalKaggleMeta`](_autosummary/haggle.dacc.html.md#haggle.dacc.LocalKaggleMeta)

The records of datasets: the local one, or else Kaggle’s, which is then kept.

#### refresh(k)

Ask Kaggle for the full record of a dataset, and add it to what is kept.

### *class* haggle.dacc.KaggleMetadataReader(`*`, group=None, sort_by=None, filetype=None, license=None, tagids=None, search=None, user=None, start_page=1, max_n_pages=10, warn_if_there_are_more_items=False, \*\*kwargs)

Bases: [`KaggleDatasetInfoReader`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleDatasetInfoReader)

The full record of a dataset, its description and licences included.

#### files(k)

The files of a dataset, without downloading it: a list of [`Record`](_autosummary/haggle.dacc.html.md#haggle.dacc.Record).

### *class* haggle.dacc.LocalKaggleMeta(rootdir)

Bases: `_LocalByRef`

The records of datasets in a local folder.

#### append(item)

Store a record under its own `ref`, over what is kept of it.

A search gives no description or licences: what [`KaggleMeta.refresh()`](_autosummary/haggle.dacc.html.md#haggle.dacc.KaggleMeta.refresh) found stays.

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


# _autosummary/haggle.small_test.html.md

# haggle.small_test

Some tests

### Functions

| `simple_smoke_test`()   |    |
|-------------------------|----|


# ai-agents.html.md

# For AI agents

`haggle` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `haggle`

Find, inspect and download Kaggle datasets from Python with the haggle package: search Kaggle, read a dataset’s description, licence, size and file list before downloading, download it once into a local cache, and read its files without unzipping. Use on “download a Kaggle dataset”, “find a dataset on Kaggle”, “is there a dataset for”, “get this kaggle.com/datasets link”, “what files are in this Kaggle dataset”, “load a Kaggle CSV into pandas”, or whenever a task needs public data that Kaggle may have.

```bash
gh skill install thorwhalen/haggle haggle --agent claude-code
```

Source: [`haggle/data/skills/haggle`](https://github.com/thorwhalen/haggle/tree/HEAD/haggle/data/skills/haggle) (bundled with the pip package).

The bundled skills are also on disk after `pip install haggle`, under the package’s `data/skills/` directory; link them into an agent without network access with `skill link-skills <that directory>`.

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://thorwhalen.github.io/haggle/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`haggle.md`](https://thorwhalen.github.io/haggle/haggle.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://thorwhalen.github.io/haggle/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-22 03:51 UTC** from commit 9b21202 on branch master, for **haggle 0.1.23** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.1.23) is behind the latest release on PyPI (0.1.24): `pip install haggle` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 9b212028f14e00029255cf63ba85f02b2544386a |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/haggle     |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/haggle                                                             |
| Run          | 50966467228                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 9b212028f14e00029255cf63ba85f02b2544386a (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                             |
|---------------|-----------------------------|
| theme         | auto (Sphinx theme shibuya) |
| accent        | #7c397e                     |
| api_generator | autosummary                 |
| ignore        | tests/, scrap/, examples/   |
| agent_outputs | true                        |
| aggregates    | md                          |
| ai_artifacts  | true                        |

## Package on PyPI

Latest release: 0.1.24, newer than the documented version (0.1.23).

## Reproduce

```bash
git clone https://github.com/thorwhalen/haggle && cd haggle
git checkout 9b212028f14e00029255cf63ba85f02b2544386a
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


