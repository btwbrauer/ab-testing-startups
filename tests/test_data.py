"""Loading datasets, and failing usefully when they are not there."""

from pathlib import Path

import pandas as pd
import pytest

from em_project.data import DataFileMissingError, load, repo_root


def test_repo_root_holds_pyproject() -> None:
    assert (repo_root() / "pyproject.toml").is_file()


def test_missing_file_names_the_path_and_the_remedy() -> None:
    with pytest.raises(DataFileMissingError) as excinfo:
        load("replication/data/does-not-exist.csv")
    message = str(excinfo.value)
    assert "replication/data/does-not-exist.csv" in message
    assert "README" in message


def test_message_uses_forward_slashes_on_every_platform() -> None:
    # Caught in CI on windows-latest: the message answered with backslashes
    # while every documented path uses forward slashes. This assertion holds the
    # fix in place from Linux too, where the bug is invisible.
    with pytest.raises(DataFileMissingError) as excinfo:
        load("replication/data/nope.dta")
    assert "\\" not in str(excinfo.value)


def test_unknown_suffix_lists_the_known_ones(tmp_path: Path) -> None:
    target = tmp_path / "scratch.sav"
    target.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match=r"\.csv"):
        load(target)


FRAME = pd.DataFrame({"a": [1, 2], "b": [3.5, 4.5]})


def test_csv_round_trip(tmp_path: Path) -> None:
    target = tmp_path / "round-trip.csv"
    FRAME.to_csv(target, index=False)
    pd.testing.assert_frame_equal(load(target), FRAME)


def test_stata_round_trip(tmp_path: Path) -> None:
    target = tmp_path / "round-trip.dta"
    FRAME.to_stata(target, write_index=False)
    pd.testing.assert_frame_equal(load(target), FRAME, check_dtype=False)


def test_parquet_round_trip(tmp_path: Path) -> None:
    target = tmp_path / "round-trip.parquet"
    FRAME.to_parquet(target, index=False)
    pd.testing.assert_frame_equal(load(target), FRAME)


def test_excel_round_trip(tmp_path: Path) -> None:
    # The reader was offered for weeks without its engine installed; this
    # test is what would have caught that.
    target = tmp_path / "round-trip.xlsx"
    # pandas-stubs types the writer against xlsxwriter, which is not installed.
    FRAME.to_excel(target, index=False)  # pyright: ignore[reportUnknownMemberType]
    pd.testing.assert_frame_equal(load(target), FRAME)


def _write(frame: pd.DataFrame, target: Path) -> None:
    match target.suffix:
        case ".csv":
            frame.to_csv(target, index=False)
        case ".dta":
            frame.to_stata(target, write_index=False)
        case ".parquet":
            frame.to_parquet(target, index=False)
        case _:
            frame.to_excel(target, index=False)  # pyright: ignore[reportUnknownMemberType]


@pytest.mark.parametrize("suffix", [".csv", ".dta", ".parquet", ".xlsx"])
def test_columns_keeps_only_the_named_ones(tmp_path: Path, suffix: str) -> None:
    target = tmp_path / f"subset{suffix}"
    _write(FRAME, target)
    subset = load(target, columns=["b"])
    assert list(subset.columns) == ["b"]
    assert subset["b"].tolist() == [3.5, 4.5]
