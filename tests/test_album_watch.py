import json
import sys
import time
from pathlib import Path
from shutil import copytree
from unittest import mock

import pytest
from vcr import VCR
from vcr.request import Request

from icloudpd import base, download
from icloudpd.cli import cli
from pyicloud_ipd.services.photos import PhotoAlbum, PhotoLibrary
from tests.helpers import recorded_sizes_ignored


def test_watch_downloads_each_album_and_discovers_new_albums(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fixtures = Path(__file__).parent
    cookies = tmp_path / "cookies"
    copytree(fixtures / "cookie", cookies)
    photos = tmp_path / "photos"
    album_names = ["Family", "Trips/Italy", "Hidden", "Recently Deleted", "Screenshots"]

    def albums(library: PhotoLibrary) -> dict[str, PhotoAlbum]:
        return {name: library.all for name in album_names}

    monkeypatch.setattr(PhotoLibrary, "albums", property(albums))
    monkeypatch.setenv("CLIENT_ID", "DE309E26-942E-11E8-92F5-14109FE0B321")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "icloudpd",
            "--username",
            "jdoe@gmail.com",
            "--password",
            "password1",
            "--directory",
            str(photos),
            "--cookie-directory",
            str(cookies),
            "--auto-discovery-album",
            "--exclude-album",
            "Screenshots",
            "--folder-structure",
            "{album}/{:%Y/%m/%d}",
            "--watch-with-interval",
            "1",
            "--recent",
            "1",
            "--skip-live-photos",
            "--no-progress-bar",
        ],
    )
    initial_files = {
        "Family/2018/07/31/IMG_7409.JPG",
        "Trips/Italy/2018/07/31/IMG_7409.JPG",
    }

    class StopWatching(Exception):
        pass

    def wait(seconds: int) -> None:
        assert seconds == 1
        files = {path.relative_to(photos).as_posix() for path in photos.rglob("*.JPG")}
        if "New album" not in album_names:
            assert files == initial_files
            album_names.append("New album")
            time.sleep(seconds)
        else:
            assert files == initial_files | {"New album/2018/07/31/IMG_7409.JPG"}
            raise StopWatching

    def match_record_type(first: Request, second: Request) -> None:
        # Indexing and photo listing use the same URL with different query types.
        if first.path == second.path and first.path.endswith("/records/query"):
            first_query = (json.loads(first.body or "{}") or {}).get("query", {})
            second_query = (json.loads(second.body or "{}") or {}).get("query", {})
            record_type = first_query.get("recordType")
            if record_type == "CPLAssetAndMasterByAssetDateWithoutHiddenOrDeleted":
                record_type = "CPLAssetAndMasterByAddedDate"
            assert record_type == second_query.get("recordType")

    vcr = VCR(decode_compressed_response=True, record_mode="none")
    vcr.register_matcher("record_type", match_record_type)
    with (
        mock.patch.object(base, "time", wraps=time) as clock,
        mock.patch.object(download, "download_media", wraps=download.download_media) as fetch,
        recorded_sizes_ignored(),
        vcr.use_cassette(
            str(fixtures / "vcr_cassettes" / "listing_photos.yml"),
            allow_playback_repeats=True,
            match_on=("method", "uri", "record_type"),
        ),
    ):
        clock.sleep.side_effect = wait
        with pytest.raises(StopWatching):
            cli()

    assert clock.sleep.call_count == 2
    assert fetch.call_count == 3
