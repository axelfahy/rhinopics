# -*- coding: utf-8 -*-
"""Entry point of the rhinopics cli."""

from __future__ import annotations

import pathlib
import re

import click
import click_pathlib
from tqdm import tqdm

from .rhinobuilder import RhinoBuilder


def _select_files(directory, extensions, regex):
    """Filter supported files before reading metadata or sizing the counter."""
    try:
        pattern = re.compile(regex) if regex is not None else None
    except (re.error, OverflowError) as exc:
        raise click.BadParameter(str(exc), param_hint="'--regex'") from exc

    allowed = RhinoBuilder.IMG_EXTS | RhinoBuilder.VIDEO_EXTS
    if extensions:
        allowed &= {f".{ext.lstrip('.').lower()}" for ext in extensions}

    return [
        path
        for path in directory.iterdir()
        if path.suffix.lower() in allowed
        and (pattern is None or pattern.search(path.name))
        and path.is_file()
    ]


def _date_key(rhino):
    """Sort files without a date after all dated files."""
    date = rhino.get_date(full=True)
    return date == "NoDateFound", date


@click.command()
@click.argument("keyword", type=str, default=pathlib.Path.cwd().name)
@click.option(
    "--directory",
    "-d",
    default="./",
    show_default=True,
    type=click_pathlib.Path(exists=True, file_okay=False, dir_okay=True, readable=True),
    help="Directory containing the pictures to rename.",
)
@click.option(
    "--backup",
    "-b",
    is_flag=True,
    show_default=True,
    help="Create copies instead of renaming the files.",
)
@click.option(
    "--lowercase",
    "-l",
    is_flag=True,
    default=True,
    show_default=True,
    help="Modify the extension to lowercase.",
)
@click.option(
    "--extension",
    "-e",
    "extensions",
    multiple=True,
    metavar="EXT",
    help="Select an extension (e.g. jpg or .JPG). Repeat to include more extensions.",
)
@click.option(
    "--regex",
    metavar="PATTERN",
    help="Search filenames, including the extension, with a regular expression.",
)
def main(
    keyword: str,
    directory: pathlib.Path,
    backup: bool,
    lowercase: bool,
    extensions: tuple[str, ...],
    regex: str | None,
):
    """Rename selected pictures and videos in a directory with a common keyword.

    The new name combines KEYWORD (by default, the current folder name), the
    date from the file's metadata and a counter, e.g. mykeyword_20190621_001.jpg.

    By default all supported files are selected. If you specify both
    --extension and --regex, files must match both filters.
    """
    paths = _select_files(directory, extensions, regex)
    nb_digits = len(str(len(paths)))
    builder = RhinoBuilder(nb_digits, keyword, backup, lowercase)

    files = [builder.factory(path) for path in paths]
    for rhino in tqdm(sorted(files, key=_date_key)):
        rhino.rename()


if __name__ == "__main__":
    main()  # pylint: disable=no-value-for-parameter
