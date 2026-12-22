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
