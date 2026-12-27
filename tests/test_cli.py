"""Exercise file selection through the command line."""

import shutil
from pathlib import Path

import pytest
from click import BadParameter
from click.testing import CliRunner

from rhinopics.__main__ import main
from rhinopics.rhinopic import Rhinopic


@pytest.fixture
def album(tmp_path, monkeypatch):
    monkeypatch.setattr(Rhinopic, "counter", 1)
    fixtures = Path(__file__).parent / "fixtures"
    shutil.copyfile(fixtures / "imgA.JPG", tmp_path / "imgA.JPG")
    shutil.copyfile(fixtures / "imgB.jpg", tmp_path / "imgB.JpEg")
    return tmp_path


def run_cli(album, *options):
    return CliRunner().invoke(main, ["-d", str(album), "trip", *options])


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        (["--extension", ".jpg"], {"trip_20191224_1.jpg", "imgB.JpEg"}),
        (["--regex", r"^imgB\."], {"imgA.JPG", "trip_NoDateFound_1.jpeg"}),
        (
            ["-e", "JPG", "-e", "jpeg"],
            {"trip_20191224_1.jpg", "trip_NoDateFound_2.jpeg"},
        ),
        (["-e", "jpg", "--regex", "imgB"], {"imgA.JPG", "imgB.JpEg"}),
        ([], {"trip_20191224_1.jpg", "trip_NoDateFound_2.jpeg"}),
    ],
)
def test_select_files(album, options, expected):
    result = run_cli(album, *options)

    assert result.exit_code == 0, result.output
    assert {path.name for path in album.iterdir()} == expected


def test_filter_before_reading_metadata_or_counting_files(album):
    (album / "imgFolder.jpg").mkdir()
    for number in range(10):
        (album / f"img{number}.mov").touch()
    (album / "imgA.txt").touch()

    result = run_cli(album, "--backup", "-e", "jpg", "--regex", "^img")

    assert result.exit_code == 0, result.output
    original = (album / "imgA.JPG").read_bytes()
    assert (album / "trip_20191224_1.jpg").read_bytes() == original


def test_invalid_regex_leaves_files_untouched(album):
    result = run_cli(album, "--regex", "[")

    assert result.exit_code == BadParameter.exit_code
    assert "Invalid value for '--regex'" in result.output
    assert {path.name for path in album.iterdir()} == {"imgA.JPG", "imgB.JpEg"}
