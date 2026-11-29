"""Loading the replication data.

Raw data is not committed: it comes from the paper's replication package, it is
not ours to redistribute, and it is always re-downloadable. That makes "the file
is not there" the normal first-run experience for a teammate, so the error says
exactly what to do about it rather than raising a bare :class:`FileNotFoundError`.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Final

import pandas as pd

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

__all__ = ["DataFileMissingError", "load", "repo_root"]


class DataFileMissingError(FileNotFoundError):
    """A dataset was requested that is not checked out locally."""

    def __init__(self, path: Path) -> None:
        """Report the missing path and how to obtain it.

        Parameters
        ----------
        path
            Absolute path the loader expected to find.
        """
        # as_posix(), not str(): every path in this repository is written with
        # forward slashes -- in load() calls and in the READMEs -- and a message
        # that answers with backslashes on Windows reads like a different path
        # than the one the reader is looking for.
        rel = _relative_to_root(path).as_posix()
        super().__init__(
            f"Dataset not found: {rel}\n"
            f"Raw data is deliberately not committed. Download it from the "
            f"replication package and save it to that path. The data/README.md "
            f"next to it names the exact file and where it comes from."
        )
        self.path: Final = path


def repo_root() -> Path:
    """Locate the repository root from this file's position.

    Returns
    -------
    Path
        Directory holding ``pyproject.toml``.

    Notes
    -----
    Anchoring on the package file rather than the working directory is what lets
    a notebook in ``replication/`` and a test in ``tests/`` resolve
    the same relative data path.
    """
    return Path(__file__).resolve().parents[2]


def _relative_to_root(path: Path) -> Path:
    """Express a path relative to the repository root when it lies inside it."""
    try:
        return path.relative_to(repo_root())
    except ValueError:
        return path


def _read_csv(path: Path, columns: list[str] | None) -> pd.DataFrame:
    """Read a CSV file, optionally only some of its columns."""
    return pd.read_csv(path, usecols=columns)


def _read_stata(path: Path, columns: list[str] | None) -> pd.DataFrame:
    """Read a Stata file, optionally only some of its columns."""
    return pd.read_stata(path, columns=columns)


def _read_parquet(path: Path, columns: list[str] | None) -> pd.DataFrame:
    """Read a Parquet file, optionally only some of its columns."""
    return pd.read_parquet(path, columns=columns)


def _read_excel(path: Path, columns: list[str] | None) -> pd.DataFrame:
    """Read the first sheet of a workbook.

    Parameters
    ----------
    path
        Workbook to read.
    columns
        Columns to keep, or ``None`` for all of them.

    Returns
    -------
    pandas.DataFrame
        The first sheet.

    Notes
    -----
    pandas-stubs types ``read_excel``'s ``io`` parameter against optional
    engine classes (openpyxl's ``Workbook``, xlrd's ``Book``), and xlrd is not
    installed here, which leaves the overload set partially unknown. With the
    default ``sheet_name`` the call returns a single frame.
    """
    return pd.read_excel(path, usecols=columns)  # pyright: ignore[reportUnknownMemberType]


# One wrapper per format, because each pandas reader names its column selection
# differently: ``usecols`` for CSV and Excel, ``columns`` for Stata and Parquet.
_READERS: Final[dict[str, Callable[[Path, list[str] | None], pd.DataFrame]]] = {
    ".csv": _read_csv,
    ".dta": _read_stata,
    ".parquet": _read_parquet,
    ".xlsx": _read_excel,
}


def load(relative: str | Path, *, columns: Sequence[str] | None = None) -> pd.DataFrame:
    """Read a dataset addressed relative to the repository root.

    Parameters
    ----------
    relative
        Path below the repository root, for example
        ``"replication/data/ab_data.dta"``. An absolute path is used as it is.
    columns
        Read only these columns, in the file's order. The paper's firm-week
        panel has fifty columns and 7.3 million rows; a regression needs five
        of them, which is a tenth of the memory and of the reading time.

    Returns
    -------
    pandas.DataFrame
        The dataset, with the reader chosen from the file suffix.

    Raises
    ------
    DataFileMissingError
        The file is not checked out.
    ValueError
        The suffix has no registered reader.

    Examples
    --------
    >>> load("replication/data/ab_data.dta")  # doctest: +SKIP
    """
    path = repo_root() / Path(relative)
    if not path.is_file():
        raise DataFileMissingError(path)

    reader = _READERS.get(path.suffix.lower())
    if reader is None:
        known = ", ".join(sorted(_READERS))
        msg = f"No reader for suffix {path.suffix!r}. Known suffixes: {known}."
        raise ValueError(msg)

    return reader(path, None if columns is None else list(columns))
