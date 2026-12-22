"""haggle over the real ``kaggle`` package: only its HTTP client is replaced.

What these tests hold is the contract with the installed ``kaggle``: the names of its
arguments, the shape of its answers, and what it writes to disk.
"""

import contextlib
import io
import json
import os
import zipfile
from types import SimpleNamespace

import pytest

# kaggle 1 (what Python 3.10 gets) looks for credentials when it is imported. These are not used.
os.environ.setdefault("KAGGLE_USERNAME", "nobody")
os.environ.setdefault("KAGGLE_KEY", "none")
pytest.importorskip("kagglesdk")

from kaggle import KaggleApi
from kagglesdk.datasets.types import dataset_api_service as sdk
from kagglesdk.datasets.types.dataset_types import DatasetInfo

from haggle import KaggleCredentialsError, KaggleDatasets, get_kaggle_dataset
from haggle import dacc

REF = "ada/loaves"


def _zip(**files):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for name, text in files.items():
            z.writestr(name.replace("_", "."), text)
    return data.getvalue()


class HTTPError(Exception):
    def __init__(self, status):
        super().__init__(f"{status} error")
        self.response = SimpleNamespace(status_code=status)


class Client:
    """Kaggle's side: one dataset of two files, in the SDK's own types."""

    def __init__(self):
        self.asked, self.fail, self.body = [], None, _zip(data_csv="x\n1\n")

    def _ask(self, name, request):
        self.asked.append((name, request))
        if self.fail:
            raise HTTPError(self.fail)

    def list_datasets(self, request):
        self._ask("list", request)
        found, answer = [], sdk.ApiListDatasetsResponse()
        if (request.page or 1) == 1:
            item = sdk.ApiDataset()
            item.ref, item.title, item.total_bytes = REF, "Loaves", 1234
            found = [item]
        answer.datasets = found
        return answer

    def get_dataset_metadata(self, request):
        self._ask("metadata", request)
        answer, info = sdk.ApiGetDatasetMetadataResponse(), DatasetInfo()
        info.title, info.description = "Loaves", "Weights of loaves — à la main."
        answer.info = info
        return answer

    def list_dataset_files(self, request):
        self._ask("files", request)
        answer, item = sdk.ApiListDatasetFilesResponse(), sdk.ApiDatasetFile()
        item.name, item.total_bytes = ("b.csv" if request.page_token else "a.csv"), 5
        answer.dataset_files = [item]
        answer.next_page_token = None if request.page_token else "more"
        return answer

    def download_dataset(self, request):
        self._ask("download", request)
        return SimpleNamespace(
            headers={"Content-Length": str(len(self.body))},
            url="https://example.org/x",
            status_code=200,
            iter_content=lambda size: iter([self.body]),
            raise_for_status=lambda: None,
        )


@pytest.fixture
def client(monkeypatch):
    client = Client()

    class Api(KaggleApi):
        def authenticate(self):
            pass

        @contextlib.contextmanager
        def build_kaggle_client(self):
            datasets = SimpleNamespace(dataset_api_client=client)
            yield SimpleNamespace(datasets=datasets, http_client=lambda: None)

    monkeypatch.setattr(dacc, "KaggleApi", Api)
    monkeypatch.setattr(dacc, "kaggle_remote_datasets_bytes", dacc.KaggleBytesDatasetReader())
    return client


@pytest.fixture
def s(client, tmp_path):
    return KaggleDatasets(tmp_path / "deep" / "haggle")


def test_every_filter_reaches_kaggle_under_its_present_name(s, client):
    found = s.search("bread", filetype="csv", license="cc", tagids="7", sort_by="votes", max_size=9)
    assert list(found) == [REF]
    request = client.asked[0][1]
    assert (request.search, request.tag_ids, request.max_size) == ("bread", "7", 9)
    assert "CSV" in str(request.file_type) and "CC" in str(request.license)
    assert "VOTES" in str(request.sort_by)
    list(s.search(group="my"))
    assert "MY" in str(client.asked[-1][1].group)
    with pytest.raises(ValueError, match="user="):
        s.search(group="user")


def test_records_read_as_dicts_and_as_kaggle_objects(s):
    found = s.search("bread")[REF]
    assert found["totalBytes"] == found.total_bytes == 1234
    with pytest.raises(AttributeError):
        found.no_such_thing
    assert s.meta[REF]["title"] == "Loaves"  # kept by the search
    json.dumps(found)


def test_describe_gives_the_full_record_and_keeps_it(s, client):
    s.search("bread")
    full = s.describe(REF)
    assert "à la main" in full["description"] and full["totalBytes"] == 1234
    assert full["ref"] == REF and full["url"].endswith("/datasets/ada/loaves")
    asked = len(client.asked)
    assert s.meta[REF] == full and len(client.asked) == asked  # from the local folder


def test_a_record_not_kept_is_asked_of_kaggle(s):
    assert not list(s.meta)
    assert s.meta["https://www.kaggle.com/datasets/ada/loaves"]["title"] == "Loaves"
    assert list(s.meta) == [REF]


def test_files_lists_every_page_without_downloading(s, client):
    assert [(f["name"], f.total_bytes) for f in s.files(REF)] == [("a.csv", 5), ("b.csv", 5)]
    assert {name for name, _ in client.asked} == {"files"}


def test_a_dataset_is_downloaded_once_and_can_be_dropped(s, client):
    assert REF not in s and list(s) == []
    assert s[REF]["data.csv"] == b"x\n1\n"
    assert REF in s and list(s) == [REF] and len(s) == 1
    assert s["https://www.kaggle.com/datasets/ada/loaves"]["data.csv"] == b"x\n1\n"
    assert [name for name, _ in client.asked] == ["download"]
    client.body = _zip(new_csv="2")
    s.download(REF)  # again, over the local copy
    assert list(s[REF]) == ["new.csv"]
    del s[REF]
    assert REF not in s and not list(s)
    with pytest.raises(KeyError):
        del s[REF]
    assert get_kaggle_dataset(REF, rootdir=s.rootdir)["new.csv"] == b"2"


def test_a_failed_download_leaves_nothing_behind(s, client):
    for status, error in ((404, KeyError), (403, KeyError), (401, KaggleCredentialsError), (500, HTTPError)):
        client.fail = status
        with pytest.raises(error):
            s[REF]
    assert REF not in s and os.listdir(s.zips_dir) == []


def test_what_an_older_haggle_kept_is_still_read(s, client):
    folder = os.path.join(s.meta_dir, "ada")
    os.makedirs(folder)
    old = {"_ref": REF, "_total_bytes": 7, "_tags": [{"_name": "food", "_is_frozen": True}], "_is_frozen": True}
    for name, value in (("loaves", old), ("rolls", "/tmp/dataset-metadata.json")):
        with open(os.path.join(folder, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump(value, f)
    assert s.meta[REF] == {"ref": REF, "totalBytes": 7, "tags": [{"name": "food"}]}
    assert not client.asked
    assert s.meta["ada/rolls"]["title"] == "Loaves"  # a path was kept: asked again


def test_without_credentials_the_error_says_what_to_do(monkeypatch, tmp_path):
    class Api:
        def authenticate(self):
            print("help for a terminal")
            raise SystemExit(1)

    monkeypatch.setattr(dacc, "KaggleApi", Api)
    with pytest.raises(KaggleCredentialsError, match="KAGGLE_API_TOKEN"):
        KaggleDatasets(tmp_path).search("bread")


def test_a_ref_never_leaves_the_folder(s):
    for wrong in ("../loaves", "ada/..", "ada/a\\b", "ada", "/x", "a/b/c"):
        assert wrong not in s
        with pytest.raises(ValueError, match="owner_slug/dataset_slug"):
            s[wrong] = b""


def test_only_kaggles_urls_are_read_as_refs(s):
    for wrong in ("https://notkaggle.com/datasets/ada/loaves", "https://www.kaggle.com/code/ada/x"):
        with pytest.raises(ValueError, match="kaggle"):
            s[wrong]


def test_the_warning_about_more_results_comes_only_when_there_may_be_more(client):
    import warnings

    def reader(pages):
        return dacc.KaggleDatasetInfoReader(max_n_pages=pages, warn_if_there_are_more_items=True)

    with pytest.warns(UserWarning, match="max_n_pages"):
        len(reader(1))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert len(reader(3)) == 1


def test_a_person_who_declines_the_folder_gets_no_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(dacc, "_stdin_is_interactive", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _="": "n")
    with pytest.raises(NotADirectoryError):
        KaggleDatasets(tmp_path / "no")
    assert not (tmp_path / "no").exists()
