"""Check chronological numbering across dates through the CLI."""

import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from click.testing import CliRunner

from rhinopics.__main__ import main
from rhinopics.rhinopic import Rhinopic
from rhinopics.rhinovid import Rhinovid


class TestDailyCounter(unittest.TestCase):
    def test_numbering(self):
        dates = {
            "first.jpg": "20190810 094000",
            "second.jpg": "20190810 220000",
            "third.jpg": "20190811 081000",
            "clip.mov": "20190810 153000",
            "later.mov": "20190811 090000",
            "unknown.jpg": "NoDateFound",
        }

        def capture_date(media, full=False):
            timestamp = dates[media.path.name]
            return timestamp if full else timestamp.partition(" ")[0]

        runner = CliRunner()
        for options, third, later, unknown in [
            ([], 3, 2, 4),
            (["--reset-daily"], 1, 1, 1),
        ]:
            with self.subTest(options=options), runner.isolated_filesystem():
                for name in reversed(dates):
                    Path(name).write_text(name)
                with ExitStack() as stack:
                    for cls in (Rhinopic, Rhinovid):
                        stack.enter_context(patch.object(cls, "get_date", capture_date))
                        stack.enter_context(patch.object(cls, "counter", 1))
                    result = runner.invoke(main, ["trip", "--backup", *options])
                assert result.exit_code == 0, result.output
                expected = {
                    "trip_20190810_1.jpg": "first.jpg",
                    "trip_20190810_2.jpg": "second.jpg",
                    f"trip_20190811_{third}.jpg": "third.jpg",
                    "trip_20190810_1.mov": "clip.mov",
                    f"trip_20190811_{later}.mov": "later.mov",
                    f"trip_NoDateFound_{unknown}.jpg": "unknown.jpg",
                }
                actual = {p.name: p.read_text() for p in Path().glob("trip_*")}
                assert actual == expected
