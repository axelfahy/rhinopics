# -*- coding: utf-8 -*-
"""Entry point of the rhinopics cli."""

import os
import pathlib

import click
import click_pathlib
from tqdm import tqdm

from .rhinobuilder import RhinoBuilder


@click.command()
@click.argument("keyword", type=str, default=str(os.path.basename(os.getcwd())))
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
    "--reset-daily",
    is_flag=True,
    help="Restart numbering at 1 for each capture date.",
)
def main(
    keyword: str,
    directory: pathlib.PosixPath,
    backup: bool,
    lowercase: bool,
    reset_daily: bool,
):
    """Rename all pictures in a directory with a common keyword.

    The date from the metadata of the pictures is retrieved and concanated
    to the keyword, followed by a counter to distinguish pictures taken the same day.

    Parameters
    ----------
    keyword : str
        Common keyword to use when renaming the pictures.
        The default value is the name of the current folder.
    directory : str, default './'
        Directory containing the pictures to rename, default is the current directory.
    backup : bool, default False
        If flag is present, copy the pictures instead of renaming them.
    reset_daily : bool, default False
        If set, start a new counter for each date.

    Examples
    --------
    $ rhinopics mykeyword
    -> mykeyword_20190621_001
    """
    paths = list(directory.glob("*"))
    nb_digits = len(str(len(paths)))
    builder = RhinoBuilder(nb_digits, keyword, backup, lowercase)

    # First pass to get the dates.
    paths_with_dates = []

    for path in paths:
        rhino = builder.factory(path)
        if rhino is None:
            print(f"Cannot handle file: {path}.")
            continue
        paths_with_dates.append((rhino, rhino.get_date(full=True)))

    # Both file types return YYYYMMDD HHMMSS. NoDateFound sorts after digits.
    paths_with_dates.sort(key=lambda item: item[1])
    previous_day = None
    for rhino, date in tqdm(paths_with_dates):
        day = date.partition(" ")[0]
        if reset_daily and day != previous_day:
            builder.reset_counters()
            previous_day = day
        rhino.rename()


if __name__ == "__main__":
    main()  # pylint: disable=no-value-for-parameter
