"""Kaggle datasets as mappings: search, inspect, download once, read from a local copy.

:class:`KaggleDatasets` is the facade. Its keys are dataset refs (``owner/dataset``,
or the dataset's URL) and its values the downloaded files, themselves a mapping.
Listing it is local; :meth:`KaggleDatasets.search` is remote; getting a dataset
looks in the local folder first and downloads it when it is not there.

Under the root folder (``~/haggle``, or ``$HAGGLE_ROOTDIR``)::

    zips/<owner>/<dataset>.zip     the datasets, as Kaggle serves them
    meta/<owner>/<dataset>.json    their records: from searches, and from describe

Nothing here logs in to Kaggle before a call needs it.
"""

import contextlib
import io
import json
import os
import sys
import tempfile
from collections.abc import Mapping, MutableMapping
from functools import cached_property
from pathlib import Path
from zipfile import is_zipfile
from urllib.parse import urlparse

from dol import FilesOfZip
from dol.trans import add_ipython_key_completions

#: The ``kaggle`` package authenticates *when it is imported*, so it is imported (and the
#: API authenticated) on first use, never at ``import haggle``. Assign a class here to
#: inject another implementation (tests do).
KaggleApi = None

DFLT_MAX_PAGES = 10
#: How many files of a dataset are asked for at a time.
FILES_PAGE_SIZE = 200

ROOTDIR_ENVVAR = "HAGGLE_ROOTDIR"
DFLT_ROOTDIR = os.environ.get(ROOTDIR_ENVVAR, os.path.expanduser("~/haggle"))

CREDENTIALS_HELP = """\
Kaggle needs credentials for this. Create a free account, then either:
- run `kaggle auth login` (opens a browser; nothing to copy), or
- make a token at https://www.kaggle.com/settings/api and put it in the environment
  variable KAGGLE_API_TOKEN, or in the file ~/.kaggle/access_token.
An older ~/.kaggle/kaggle.json, or KAGGLE_USERNAME with KAGGLE_KEY, still works."""

#: ``kaggle`` 1, the last for Python 3.10, knows neither ``kaggle auth`` nor the tokens.
CREDENTIALS_HELP_KAGGLE_1 = """\
Kaggle needs credentials for this. Create a free account, make a legacy API key at
https://www.kaggle.com/settings/api, and save the kaggle.json it gives as
~/.kaggle/kaggle.json (or set KAGGLE_USERNAME and KAGGLE_KEY).
The newer tokens need kaggle 2, which needs Python 3.11 or later."""


def _credentials_error(said=""):
    """The error to raise, with what ``kaggle`` itself said was wrong, if it did."""
    from importlib.metadata import PackageNotFoundError, version

    try:
        old = version("kaggle").startswith("1.")
    except PackageNotFoundError:
        old = False
    # once each: kaggle says it when it is imported, and again when asked to log in
    lines = dict.fromkeys(line.strip() for line in said.splitlines())
    reasons = [line for line in lines if line.startswith("Error:")]
    advice = CREDENTIALS_HELP_KAGGLE_1 if old else CREDENTIALS_HELP
    return KaggleCredentialsError("\n".join([*reasons, advice]))


class KaggleCredentialsError(OSError):
    """There are no usable Kaggle credentials; the message says how to get them."""


# --------------------------------------------------------------------------------------
# the Kaggle API


def _import_kaggle_api():
    """Import ``kaggle.KaggleApi``, turning the usual failures into helpful errors."""
    try:
        from kaggle import KaggleApi as api_cls
    except ModuleNotFoundError as err:
        raise ModuleNotFoundError(f"{err}. Try `pip install kaggle`.") from err
    except (OSError, SystemExit) as err:
        raise _credentials_error() from err
    except ValueError as err:  # kaggle 1, of a kaggle.json that lacks something
        raise _credentials_error(str(err)) from err
    return api_cls


def _authenticated_api():
    """The Kaggle API, logged in. Without credentials ``kaggle`` prints and exits: here it raises."""
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            api = (KaggleApi or _import_kaggle_api())()
            api.authenticate()
    except SystemExit as err:
        raise _credentials_error(said.getvalue()) from err
    except OSError as err:
        if type(err) is not OSError:  # a network error, or one that says enough
            raise
        raise _credentials_error(said.getvalue()) from err
    except ValueError as err:
        raise _credentials_error(str(err)) from err
    return api


@contextlib.contextmanager
def _explained(ref=None):
    """Turn the errors of a call (about ``ref``, if one is given) into errors that say what to do."""
    try:
        yield
    except Exception as err:
        status = getattr(getattr(err, "response", None), "status_code", None)
        if status == 401:
            raise _credentials_error(
                "Error: Kaggle refused the credentials it was given (HTTP 401): they may be "
                "wrong, revoked or expired."
            ) from err
        if (
            ref and type(err) is Exception
        ):  # how kaggle passes on an answer's error message
            raise KeyError(f"{ref}: {err}") from err
        if ref and status in (403, 404):
            raise KeyError(
                f"{ref}: Kaggle has no such dataset, or it is private or needs its terms "
                f"accepted at https://www.kaggle.com/datasets/{ref} (HTTP {status})"
            ) from err
        raise


class Record(dict):
    """What Kaggle says of a dataset (or a file): a dict, whose keys can be read as attributes too.

    The keys are those of Kaggle's JSON. The Python API writes them in snake case,
    and both work:

    >>> r = Record(ref="ada/loaves", totalBytes=12)
    >>> r["totalBytes"], r.total_bytes, r.ref
    (12, 12, 'ada/loaves')
    """

    def __getattr__(self, name):
        for key in (name, _camel_case(name)):
            if key in self:
                return self[key]
        raise AttributeError(name)


def _as_records(data):
    """JSON data with every object in it a :class:`Record`."""
    if isinstance(data, Mapping):
        return Record({k: _as_records(v) for k, v in data.items()})
    if isinstance(data, (list, tuple)):
        return [_as_records(x) for x in data]
    return data


def _camel_case(name):
    first, *others = name.split("_")
    return first + "".join(other.capitalize() for other in others)


def _record(item):
    """A :class:`Record` of an object of the Kaggle API (or of anything with attributes)."""
    if isinstance(item, Mapping):
        return _as_records(item)
    if hasattr(item, "to_dict"):
        return _as_records(item.to_dict(ignore_defaults=False))
    return Record(vars(item))


# --------------------------------------------------------------------------------------
# refs


def owner_and_dataset_slugs(ref):
    """The owner and dataset slugs of a ref.

    >>> owner_and_dataset_slugs("ada/loaves")
    ('ada', 'loaves')
    """
    parts = str(ref).split("/")
    # A ref becomes a path: a part that is empty or starts with a dot would leave the folder.
    if len(parts) != 2 or any(p[:1] in ("", ".") or "\\" in p for p in parts):
        raise ValueError(
            f'Invalid ref: {ref}. Should be of the form "owner_slug/dataset_slug"'
        )
    return tuple(parts)


def _kaggle_dataset_ref_from_http_url(url: str) -> str:
    """Extract a Kaggle dataset ref ("owner/dataset") from a Kaggle URL.

    This is used to make higher-level helpers accept either a dataset ref or the
    full URL you might copy-paste from Kaggle.

    Examples
    --------
    >>> _kaggle_dataset_ref_from_http_url('https://www.kaggle.com/datasets/rtatman/emojinet')
    'rtatman/emojinet'
    >>> _kaggle_dataset_ref_from_http_url('https://kaggle.com/datasets/rtatman/emojinet?select=README.md')
    'rtatman/emojinet'
    >>> _kaggle_dataset_ref_from_http_url('https://www.kaggle.com/datasets/rtatman/emojinet/')
    'rtatman/emojinet'
    """
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"Expected an http(s) URL. Got: {url!r}")

    host = (parsed.hostname or "").lower()
    if host != "kaggle.com" and not host.endswith(".kaggle.com"):
        raise ValueError(f"Expected a URL of kaggle.com. Got: {url!r}")

    parts = [p for p in parsed.path.split("/") if p]
    # Canonical dataset URLs are: /datasets/<owner>/<dataset>
    if len(parts) >= 3 and parts[0] == "datasets":
        return f"{parts[1]}/{parts[2]}"

    raise ValueError(
        "Unrecognized Kaggle dataset URL format. Expected something like "
        "'https://www.kaggle.com/datasets/<owner>/<dataset>'. "
        f"Got: {url!r}"
    )


def _ref_of(dataset):
    """The ref of a dataset given by its ref or its URL."""
    if isinstance(dataset, str) and dataset.startswith(("http://", "https://")):
        dataset = _kaggle_dataset_ref_from_http_url(dataset)
    return "/".join(owner_and_dataset_slugs(dataset))


# --------------------------------------------------------------------------------------
# remote readers


class DataInfoPaggedItems:
    """Pages of items, each item found by its ``ref``."""

    def __init__(self):
        self.pages = []
        self.ref_to_idx = dict()

    def append(self, page_contents):
        # TODO: Atomize this code so it can't be broken by async
        page = self.n_pages()
        for i, v in enumerate(page_contents):
            ref = getattr(v, "ref", None)
            if ref is not None:
                self.ref_to_idx[ref] = (page, i)
        self.pages.append(page_contents)

    def __getitem__(self, ref):
        page, i = self.ref_to_idx[ref]
        return self.pages[page][i]

    def __len__(self):
        return len(self.ref_to_idx)

    def get_page_contents(self, page):
        return self.pages[page]

    def n_pages(self):
        return len(self.pages)


#: What haggle's filters are called in ``kaggle``'s ``dataset_list`` since its version 1.5.
_FILTER_NAMES = {
    "filetype": "file_type",
    "license": "license_name",
    "tagids": "tag_ids",
}


class _Head:
    def head(self):
        """The first ``(key, value)``, to see what is in there; ``None`` when it is empty."""
        return next(((k, self[k]) for k in self), None)


class KaggleDatasetInfoReader(_Head, Mapping):
    """The datasets a search finds: a mapping from refs to :class:`Record`.

    It asks Kaggle once, when it is first read, page by page up to ``max_n_pages``.

    >>> found = KaggleDatasetInfoReader(search='coronavirus covid')  # doctest: +SKIP
    >>> found = KaggleDatasetInfoReader(  # doctest: +SKIP
    ...         user='sudalairajkumar', start_page=1, max_n_pages=2)

    """

    def __init__(
        self,
        *,
        group=None,
        sort_by=None,
        filetype=None,
        license=None,
        tagids=None,
        search=None,
        user=None,
        start_page=1,
        max_n_pages=DFLT_MAX_PAGES,
        warn_if_there_are_more_items=False,
        **kwargs,
    ):
        """
        :param str group: ``"my"`` for your own datasets, ``"public"`` for all (the default)
        :param str sort_by: hottest, votes, updated, active or published
        :param str filetype: all, csv, sqlite, json, bigQuery or parquet
        :param str license: all, cc, gpl, odb or other
        :param str tagids: A comma separated list of tags to filter by
        :param str search: Search terms
        :param str user: Display datasets by a specific user or organization
        :param int start_page: Page to start at (the first is 1)
        :param int max_n_pages: Maximum number of pages to ask for (to avoid API overuse)
        :param bool warn_if_there_are_more_items: Warn when ``max_n_pages`` cut the results
        :param kwargs: Any other argument of ``kaggle``'s ``dataset_list``, such as
            ``max_size`` and ``min_size``, in bytes
        """
        if group not in (None, "public", "my"):
            raise ValueError(
                f"group={group!r}: Kaggle now knows 'public' and 'my'; for someone's "
                "datasets use user=."
            )
        given = {
            "sort_by": sort_by,
            "filetype": filetype,
            "license": license,
            "tagids": tagids,
            "search": search,
            "user": user,
            "mine": True if group == "my" else None,
        }
        self.dataset_filt = {
            **kwargs,
            **{_FILTER_NAMES.get(k, k): v for k, v in given.items() if v is not None},
        }
        self.start_page = start_page
        self.max_n_pages = max_n_pages
        self.warn_if_there_are_more_items = warn_if_there_are_more_items
        self.last_page = None
        #: True once Kaggle had no further page
        self.max_pages_reached = None
        #: True once ``max_n_pages`` stopped the listing before Kaggle did
        self.cut_short = None

    @cached_property
    def _source(self):
        """The authenticated Kaggle API, created on first use (not at construction)."""
        return _authenticated_api()

    def _info_items_gen(self):
        page_num = self.start_page
        while (page_num - self.start_page) < self.max_n_pages:
            with _explained():
                items = self._source.dataset_list(page=page_num, **self.dataset_filt)
            if not items:
                self.max_pages_reached = True
                break
            yield from map(_record, items)
            page_num += 1
        else:
            self.cut_short = True
        self.last_page = page_num

    @cached_property
    def info_of_ref(self):
        return {item.ref: item for item in self.cached_info_items}

    @cached_property
    def cached_info_items(self):
        return list(self._info_items_gen())

    def __iter__(self):
        yield from self.info_of_ref

    def __contains__(self, k):
        """Whether the search found it. (Never a download, whatever a value is.)"""
        return k in self.info_of_ref

    def __getitem__(self, k):
        """The :class:`Record` of a dataset the search found."""
        return self.info_of_ref[k]

    def __len__(self):
        n = len(self.info_of_ref)
        if self.cut_short and self.warn_if_there_are_more_items:
            from warnings import warn

            warn(
                f"The container has {n} items, but the max number of pages "
                f"({self.max_n_pages}) was reached, so there may be more "
                "on kaggle than what you see! "
                "If you want more, set max_n_pages to something higher "
                "(but beware of overusing your API rights)"
            )
        return n


class KaggleBytesDatasetReader(KaggleDatasetInfoReader):
    """Downloads a dataset and gives the bytes of its zip file.

    Any ref can be asked for, not only those the search found.

    >>> s = KaggleBytesDatasetReader()  # doctest: +SKIP
    >>> v = s['rtatman/english-word-frequency']  # doctest: +SKIP
    >>> type(v)  # doctest: +SKIP
    <class 'bytes'>
    """

    def __getitem__(self, k):
        """The bytes of a dataset's zip. For a large one use :class:`KaggleDatasets`, which keeps it on disk."""
        with tempfile.TemporaryDirectory(prefix="haggle-") as folder:
            return Path(self.download(k, folder)).read_bytes()

    def download(self, ref, folder):
        """Download a dataset into ``folder``; returns the path of its zip file."""
        ref = _ref_of(ref)
        with _explained(ref):
            self._source.dataset_download_files(
                dataset=ref, path=str(folder), quiet=True, force=True
            )
        found = sorted(Path(folder).glob("*.zip"))
        if not found:
            raise FileNotFoundError(f"No zip file found for dataset {ref} in {folder}")
        if not is_zipfile(found[0]):  # kept, it would fail at every later read
            raise OSError(
                f"{ref}: what Kaggle sent is not a zip file. Try again later."
            )
        return str(found[0])


class KaggleDatasetReader(KaggleBytesDatasetReader):
    """Downloads a dataset and gives its files, as a mapping from names to bytes."""

    def __getitem__(self, k):
        return FilesOfZip(io.BytesIO(super().__getitem__(k)))


class KaggleMetadataReader(KaggleDatasetInfoReader):
    """The full record of a dataset, its description and licences included."""

    def __getitem__(self, k):
        """The metadata Kaggle keeps for a dataset, with its ``ref`` and ``url``."""
        ref = _ref_of(k)
        with tempfile.TemporaryDirectory(prefix="haggle-") as folder:
            with _explained(ref):
                path = self._source.dataset_metadata(ref, folder)
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(data, str):  # kaggle before 1.7.4 wrote the JSON as a JSON string
            data = json.loads(data)
        data = data.get("info") or data  # kaggle 2 writes the whole response
        url = f"https://www.kaggle.com/datasets/{ref}"
        return _as_records({**data, "ref": ref, "url": url})

    def files(self, k):
        """The files of a dataset, without downloading it: a list of :class:`Record`."""
        ref, found, token = _ref_of(k), [], None
        while True:
            with _explained(ref):
                page = self._source.dataset_list_files(
                    ref, page_token=token, page_size=FILES_PAGE_SIZE
                )
            if getattr(page, "error_message", None):
                raise KeyError(f"{ref}: {page.error_message}")
            found.extend(map(_record, page.files or []))
            token = getattr(page, "next_page_token", None)
            if not token:
                return found


# --------------------------------------------------------------------------------------
# the local folder


def clog(condition, *args):
    if condition:
        print(*args)


def _stdin_is_interactive():
    """True only when stdin is a tty, i.e. a human can answer a prompt.

    Non-interactive processes (CI, containers, services, ``</dev/null``) never
    get prompted: the directory is created without asking.
    """
    try:
        return sys.stdin is not None and sys.stdin.isatty()
    except (ValueError, AttributeError):
        return False


def handle_missing_dir(dirpath, prefix_msg="", ask_first=True, verbose=True):
    """Make a folder that is missing; a person at a terminal is asked first."""
    if not os.path.isdir(dirpath):
        if ask_first and _stdin_is_interactive():
            clog(verbose, prefix_msg)
            clog(verbose, f"This directory doesn't exist: {dirpath}")
            answer = input("Should I make that directory for you? ([Y]/n)?") or "Y"
            if next(iter(answer.strip().lower()), None) != "y":
                return
        clog(verbose, f"Making {dirpath}...")
        os.makedirs(dirpath, exist_ok=True)


class _LocalByRef(_Head, MutableMapping):
    """``<rootdir>/<owner>/<dataset><suffix>`` files, by ref (or URL). Subclasses say what a value is."""

    suffix = ""

    def __init__(self, rootdir):
        self._folder = os.path.expanduser(str(rootdir))
        handle_missing_dir(self._folder)

    def path_of(self, k):
        """Where the file of a dataset is, or would be."""
        owner, dataset = _ref_of(k).split("/")
        return Path(self._folder, owner, dataset + self.suffix)

    def __iter__(self):
        for path in sorted(Path(self._folder).glob(f"*/*{self.suffix}")):
            if not path.parent.name.startswith("."):
                yield f"{path.parent.name}/{path.name[: -len(self.suffix)]}"

    def __len__(self):
        return sum(1 for _ in self)

    def __contains__(self, k):
        try:
            return self.path_of(k).is_file()
        except ValueError:
            return False

    def __delitem__(self, k):
        self._existing(k).unlink()

    def clear(self):
        """Refused: one call would lose every download. Delete refs one by one."""
        raise NotImplementedError(
            "clear is disabled, as it would delete every local copy: use `del s[ref]` for each."
        )

    def _existing(self, k):
        path = self.path_of(k)
        if not path.is_file():
            raise KeyError(k)
        return path

    def _put(self, k, data):
        """Write bytes whole or not at all: a reader never sees half a file."""
        path = self.path_of(k)
        with self._workspace() as folder:
            part = Path(folder, "part")
            part.write_bytes(data)
            self._place(part, path)

    def _workspace(self):
        # Beside the files, so that moving one into place is a rename; dotted, so never listed.
        return tempfile.TemporaryDirectory(prefix=".haggle-", dir=self._folder)

    def _place(self, part, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.replace(part, path)
        except PermissionError as err:  # Windows, while the old copy is open
            raise PermissionError(
                f"{path} is in use, so it was not replaced: let go of what `s[ref]` gave "
                "(`del files`), and try again."
            ) from err


@add_ipython_key_completions
class LocalKaggleZips(_LocalByRef):
    """The datasets in a local folder: each a mapping from file names to bytes."""

    suffix = ".zip"

    def __getitem__(self, k):
        return FilesOfZip(str(self._existing(k)))

    def __setitem__(self, k, zip_bytes):
        self._put(k, zip_bytes)


@add_ipython_key_completions
class LocalKaggleMeta(_LocalByRef):
    """The records of datasets in a local folder."""

    suffix = ".json"

    def __getitem__(self, k):
        return self._kept(k)

    def _kept(self, k):
        path = self._existing(k)
        try:
            data = _current_form(json.loads(path.read_text(encoding="utf-8")))
        except ValueError:  # cut short by a full disk or a crash: as good as not kept
            raise KeyError(k) from None
        if not isinstance(data, dict):  # haggle 0.1.23 stored the path of a file here
            raise KeyError(k)
        return _as_records(data)

    def _merge(self, k, record, *, unsaid):
        """Add ``record`` to what is kept, except the values that say nothing."""
        try:
            known = self._kept(k)
        except KeyError:
            known = {}
        new = {
            f: v
            for f, v in _record(record).items()
            if v not in unsaid or f not in known
        }
        self[k] = merged = Record({**known, **new})
        return merged

    def __setitem__(self, k, record):
        self._put(k, json.dumps(_record(record), default=str).encode())

    def append(self, item):
        """Store a record under its own ``ref``, over what is kept of it.

        A search gives no description or licences: what :meth:`KaggleMeta.refresh` found stays.
        """
        self._merge(item.ref, item, unsaid=(None, "", []))

    def extend(self, items):
        """Store each record under its own ``ref``."""
        for item in items:
            self.append(item)


def _current_form(data):
    """What an older haggle cached, with today's keys: ``_total_bytes`` was ``totalBytes``."""
    if isinstance(data, list):
        return [_current_form(x) for x in data]
    if not isinstance(data, dict) or "_is_frozen" not in data:
        return data
    return {
        _camel_case(k[1:]): _current_form(v)
        for k, v in data.items()
        if k != "_is_frozen"
    }


class KaggleMeta(LocalKaggleMeta):
    """The records of datasets: the local one, or else Kaggle's, which is then kept."""

    def __init__(self, rootdir):
        super().__init__(rootdir)
        self.remote = KaggleMetadataReader()

    def __getitem__(self, k):
        try:
            return super().__getitem__(k)
        except KeyError:
            return self.refresh(k)

    def refresh(self, k):
        """Ask Kaggle for the full record of a dataset, and add it to what is kept."""
        return self._merge(k, self.remote[k], unsaid=(None,))


kaggle_remote_datasets_bytes = KaggleBytesDatasetReader()


class KaggleDatasets(LocalKaggleZips):
    """Kaggle datasets by ref (``owner/dataset``) or URL, downloaded once.

    >>> s = KaggleDatasets()  # doctest: +SKIP
    >>> list(s.search('word frequency'))  # doctest: +SKIP
    >>> s.describe('rtatman/english-word-frequency')  # doctest: +SKIP
    >>> s.files('rtatman/english-word-frequency')  # doctest: +SKIP
    >>> files = s['rtatman/english-word-frequency']  # doctest: +SKIP
    >>> files['unigram_freq.csv'][:10]  # doctest: +SKIP
    b'word,count'
    """

    def __init__(self, rootdir=DFLT_ROOTDIR, cache_metas_on_search=True):
        rootdir = os.path.expanduser(str(rootdir or DFLT_ROOTDIR))
        handle_missing_dir(rootdir, "You (or defaults) asked for a rootdir...")
        if not os.path.isdir(rootdir):
            raise NotADirectoryError(f"haggle needs a folder to work in: {rootdir}")
        self.rootdir = rootdir
        for folder in (self.zips_dir, self.meta_dir):
            handle_missing_dir(folder, ask_first=False, verbose=False)
        super().__init__(self.zips_dir)
        self.meta = KaggleMeta(self.meta_dir)
        self.cache_metas_on_search = cache_metas_on_search
        self.remote = kaggle_remote_datasets_bytes

    def __getitem__(self, dataset):
        """The files of a dataset, downloaded first when they are not in the local folder."""
        if dataset not in self:
            self.download(dataset)
        return super().__getitem__(dataset)

    def download(self, dataset):
        """Download a dataset, over the local copy if there is one; returns the path of its zip."""
        path = self.path_of(dataset)
        with self._workspace() as folder:
            self._place(self.remote.download(dataset, folder), path)
        return str(path)

    def search(self, search_term=None, **filters):
        """The datasets Kaggle finds, by ref; ``filters`` are those of :class:`KaggleDatasetInfoReader`."""
        found = KaggleDatasetInfoReader(search=search_term, **filters)
        if self.cache_metas_on_search:
            self.meta.extend(found.cached_info_items)
        return found

    def describe(self, dataset):
        """The full record of a dataset (its description and licences), asked of Kaggle now."""
        return self.meta.refresh(dataset)

    def files(self, dataset):
        """The names and sizes of a dataset's files, asked of Kaggle without downloading it."""
        return self.meta.remote.files(dataset)

    def pjoin(self, *p):
        return os.path.join(self.rootdir, *p)

    @property
    def zips_dir(self):
        return self.pjoin("zips")

    @property
    def meta_dir(self):
        return self.pjoin("meta")

    @property
    def kaggle_api(self):
        """The authenticated ``kaggle.KaggleApi``, for what haggle does not cover."""
        return self.remote._source


def get_kaggle_dataset(dataset, rootdir=DFLT_ROOTDIR):
    """Get a Kaggle dataset.

    Parameters
    ----------
    dataset:
        Either a Kaggle dataset ref ("owner/dataset") or an http(s) Kaggle URL
        of the form "https://www.kaggle.com/datasets/<owner>/<dataset>".

    Examples
    --------
    >>> get_kaggle_dataset('https://www.kaggle.com/datasets/rtatman/emojinet')  # doctest: +SKIP
    ...
    """
    return KaggleDatasets(rootdir=rootdir)[dataset]
