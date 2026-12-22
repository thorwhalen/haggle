---
name: haggle
description: >-
  Find, inspect and download Kaggle datasets from Python with the haggle package: search Kaggle, read a dataset's description, licence, size and file list before downloading, download it once into a local cache, and read its files without unzipping. Use on "download a Kaggle dataset", "find a dataset on Kaggle", "is there a dataset for", "get this kaggle.com/datasets link", "what files are in this Kaggle dataset", "load a Kaggle CSV into pandas", or whenever a task needs public data that Kaggle may have.
metadata:
  audience: agents
---

# haggle: Kaggle datasets, from search to bytes

Work in this order. Each step is cheaper than the next, and the first two download nothing.

```python
from haggle import KaggleDatasets

s = KaggleDatasets()  # cache: ~/haggle, or $HAGGLE_ROOTDIR, or a path given here
```

## 1. Search

```python
found = s.search("word frequency", sort_by="votes", filetype="csv")
for ref, r in list(found.items())[:10]:
    print(
        ref,
        r["title"],
        r["totalBytes"],
        r["licenseName"],
        r["downloadCount"],
        sep=" | ",
    )
```

- Keys are refs (`owner/dataset`); values are dicts of what Kaggle says.
- Filters: `sort_by` (hottest, votes, updated, active, published), `filetype` (csv, sqlite, json, bigQuery, and parquet with `kaggle` 2), `license` (cc, gpl, odb, other), `user`, `tagids`, `max_size` and `min_size` in bytes, `max_n_pages` (10 by default; each page is one request).
- Kaggle's search matches words, not meaning: try two or three wordings before you say there is nothing.

## 2. Inspect before you download

```python
r = s.describe("rtatman/english-word-frequency")  # description, licenses, keywords
s.files("rtatman/english-word-frequency")  # [{"name": ..., "totalBytes": ...}, ...]
```

Check three things: the **size** (add up `totalBytes` over `s.files(ref)`; ask the user before a download of several GB), the **licence** (tell the user what it allows when the data will be published or used commercially), and that the files hold what the task needs.

## 3. Download and read

```python
files = s[
    "rtatman/english-word-frequency"
]  # downloads once; later calls read the local copy
list(files)  # ['unigram_freq.csv']

import io, pandas as pd

df = pd.read_csv(io.BytesIO(files["unigram_freq.csv"]))
```

- A URL works wherever a ref does: `s["https://www.kaggle.com/datasets/<owner>/<dataset>"]`.
- `ref in s` and `list(s)` look only at the local copies. `s.download(ref)` downloads again, for a new version; `del s[ref]` drops the local copy.
- The zip itself is at `s.path_of(ref)`, for a tool that needs a file (or for files too large to hold in memory).

## When it fails

| Error | What to do |
|---|---|
| `KaggleCredentialsError` | Only the user can fix it. Give them the message: it names the ways that work with the installed `kaggle` (version 2: `kaggle auth login`, or a token in `KAGGLE_API_TOKEN` or `~/.kaggle/access_token`; version 1, on Python 3.10: `~/.kaggle/kaggle.json`). Never ask them to paste a token into the chat |
| `KeyError ... no such dataset, or it is private or needs its terms accepted` | Check the ref with a search; if it exists, the user opens the page in the message and accepts the terms |
| HTTP 429 | Kaggle's rate limit: wait, and lower `max_n_pages` |

For competitions, models and notebooks, haggle has no facade yet: `s.kaggle_api` is the authenticated `kaggle.KaggleApi`.
