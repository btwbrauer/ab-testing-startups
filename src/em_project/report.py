r"""Tables and figures for the PS3 report, as files LaTeX includes.

The report is LaTeX, built from the TAs' template. Every number in it comes from
here: the replication notebook fits the models and hands the results to these
functions, which write a ``tabular`` for ``\input`` and a PDF for
``\includegraphics``. Nothing is typed into the report by hand, which is what
the template's reproducibility checklist asks for.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, Protocol, cast

import numpy as np
from matplotlib.figure import Figure

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from pathlib import Path

    import numpy.typing as npt
    import pandas as pd

__all__ = ["coefficient_figure", "escape", "event_figure", "tabular"]


class _Axes(Protocol):
    """The calls this module makes on a matplotlib ``Axes``.

    matplotlib annotates its drawing methods but leaves their ``**kwargs``
    untyped, which strict checking reports on every call. Naming the calls used
    here, as estimators.py does for statsmodels, keeps that in one place.
    """

    def axvline(
        self, x: float, *, color: str, linewidth: float, linestyle: str
    ) -> object: ...
    def errorbar(
        self,
        x: npt.NDArray[np.float64],
        y: npt.NDArray[np.float64],
        *,
        xerr: npt.NDArray[np.float64],
        fmt: str,
        color: str,
        markersize: float,
        capsize: float,
        label: str,
    ) -> object: ...
    def plot(
        self,
        x: npt.NDArray[np.float64],
        y: npt.NDArray[np.float64],
        *,
        marker: str,
        linestyle: str,
        markersize: float,
        markerfacecolor: str,
        markeredgecolor: str,
        label: str,
    ) -> object: ...
    def set_yticks(
        self, ticks: npt.NDArray[np.float64], labels: list[str]
    ) -> object: ...
    def set_xlabel(self, xlabel: str) -> object: ...
    def legend(
        self,
        *,
        loc: str,
        bbox_to_anchor: tuple[float, float],
        ncols: int,
        frameon: bool,
        fontsize: str,
    ) -> object: ...


class _Figure(Protocol):
    """The calls this module makes on a matplotlib ``Figure``."""

    def subplots(self) -> _Axes: ...
    def tight_layout(self) -> None: ...
    def savefig(self, fname: Path, *, bbox_inches: str) -> None: ...


class _LineAxes(Protocol):
    """The calls :func:`event_figure` makes on a matplotlib ``Axes``."""

    def axhline(
        self, y: float, *, color: str, linewidth: float, linestyle: str
    ) -> object: ...
    def axvline(
        self, x: float, *, color: str, linewidth: float, linestyle: str
    ) -> object: ...
    def fill_between(
        self,
        x: npt.NDArray[np.float64],
        y1: npt.NDArray[np.float64],
        y2: npt.NDArray[np.float64],
        *,
        color: str,
        alpha: float,
        linewidth: float,
    ) -> object: ...
    def plot(
        self,
        x: npt.NDArray[np.float64],
        y: npt.NDArray[np.float64],
        *,
        color: str,
        marker: str,
        markersize: float,
        linewidth: float,
        label: str,
    ) -> object: ...
    def set_xlabel(self, xlabel: str) -> object: ...
    def set_ylabel(self, ylabel: str) -> object: ...
    def legend(self, *, loc: str, frameon: bool, fontsize: str) -> object: ...


class _LineFigure(Protocol):
    """The calls :func:`event_figure` makes on a matplotlib ``Figure``."""

    def subplots(self) -> _LineAxes: ...
    def tight_layout(self) -> None: ...
    def savefig(self, fname: Path, *, bbox_inches: str) -> None: ...


_LINE_COLOURS: Final = ("black", "#2166ac", "#b2182b")
"""One colour per curve: the main estimate first, then up to two splits."""


_SPECIAL: Final = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "\N{MINUS SIGN}": "$-$",
}


def escape(text: str) -> str:
    """Make plain text safe to place in a LaTeX document.

    Parameters
    ----------
    text
        Text that may contain characters LaTeX treats as commands.

    Returns
    -------
    str
        The same text with every special character escaped. A minus sign,
        U+2212, becomes LaTeX's math minus, so numbers can carry a real minus
        rather than a hyphen.
    """
    return "".join(_SPECIAL.get(character, character) for character in text)


def tabular(frame: pd.DataFrame, *, midrules: Sequence[int] = ()) -> str:
    r"""Render a frame of strings as a booktabs ``tabular``.

    Parameters
    ----------
    frame
        Cells as strings. The index becomes the first, left-aligned column and
        the column labels the header row; both are escaped like the cells.
    midrules
        Row positions before which a ``\midrule`` separates the body, for
        example before the rows that list the fixed effects.

    Returns
    -------
    str
        A complete ``tabular`` environment, ready for ``\input``.
    """
    spec = "l" + "c" * len(frame.columns)
    header = " & ".join(["", *(escape(str(label)) for label in frame.columns)])
    lines = [rf"\begin{{tabular}}{{{spec}}}", r"\toprule", rf"{header} \\", r"\midrule"]
    for position, (name, row) in enumerate(frame.iterrows()):
        if position in midrules:
            lines.append(r"\midrule")
        cells = [escape(str(name)), *(escape(str(value)) for value in row)]
        lines.append(" & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", ""]
    return "\n".join(lines)


def coefficient_figure(frame: pd.DataFrame, path: Path, *, xlabel: str) -> None:
    """Plot our estimates with 95 % intervals next to the printed ones.

    Parameters
    ----------
    frame
        One row per estimate, top to bottom, with columns ``label``, ``ours``,
        ``ours_se`` and ``published``. ``published`` may be missing where the
        paper prints no number; that row then shows our estimate alone.
    path
        Where to write the figure. The suffix picks the format, PDF for LaTeX.
    xlabel
        Label of the coefficient axis.
    """
    rows = len(frame)
    position = np.arange(rows)[::-1].astype(float)
    figure = cast("_Figure", Figure(figsize=(6.0, 0.32 * rows + 1.2)))
    axes = figure.subplots()

    axes.axvline(0.0, color="0.6", linewidth=0.8, linestyle="--")
    axes.errorbar(
        frame["ours"].to_numpy(dtype=float),
        position,
        xerr=1.96 * frame["ours_se"].to_numpy(dtype=float),
        fmt="o",
        color="black",
        markersize=4,
        capsize=2,
        label="Our replication, 95 % interval",
    )
    printed = frame["published"].notna().to_numpy()
    if printed.any():
        axes.plot(
            frame["published"].to_numpy(dtype=float)[printed],
            position[printed],
            marker="D",
            linestyle="none",
            markersize=6,
            markerfacecolor="none",
            markeredgecolor="#b2182b",
            label="As printed in the paper",
        )
    axes.set_yticks(position, [str(label) for label in frame["label"]])
    axes.set_xlabel(xlabel)
    axes.legend(
        loc="upper center",
        # Below the axis label at any height: an offset of about 0.6 inches,
        # as a fraction of the axes, which grow with the rows.
        bbox_to_anchor=(0.5, -0.6 / (0.32 * rows + 0.3)),
        ncols=2,
        frameon=False,
        fontsize="small",
    )
    figure.tight_layout()
    figure.savefig(path, bbox_inches="tight")


def event_figure(
    curves: Mapping[str, pd.DataFrame], path: Path, *, xlabel: str, ylabel: str
) -> None:
    """Plot event-study coefficients by month, each with its 95 % band.

    Parameters
    ----------
    curves
        Up to three curves by legend label, the first drawn in black. Each frame
        has one row per month, with columns ``month``, ``coef``, ``ci_low`` and
        ``ci_high``, as :func:`em_project.koning.event_study` returns them.
    path
        Where to write the figure. The suffix picks the format, PDF for LaTeX.
    xlabel, ylabel
        Axis labels.

    Raises
    ------
    ValueError
        More curves than there are colours.
    """
    if len(curves) > len(_LINE_COLOURS):
        msg = f"At most {len(_LINE_COLOURS)} curves, got {len(curves)}."
        raise ValueError(msg)
    figure = cast("_LineFigure", Figure(figsize=(6.0, 3.4)))
    axes = figure.subplots()
    axes.axhline(0.0, color="0.6", linewidth=0.8, linestyle="--")
    axes.axvline(-0.5, color="0.6", linewidth=0.8, linestyle=":")
    for (label, frame), colour in zip(curves.items(), _LINE_COLOURS, strict=False):
        month = frame["month"].to_numpy(dtype=float)
        axes.fill_between(
            month,
            frame["ci_low"].to_numpy(dtype=float),
            frame["ci_high"].to_numpy(dtype=float),
            color=colour,
            alpha=0.12,
            linewidth=0.0,
        )
        axes.plot(
            month,
            frame["coef"].to_numpy(dtype=float),
            color=colour,
            marker="o",
            markersize=2.5,
            linewidth=1.0,
            label=label,
        )
    axes.set_xlabel(xlabel)
    axes.set_ylabel(ylabel)
    axes.legend(loc="upper left", frameon=False, fontsize="small")
    figure.tight_layout()
    figure.savefig(path, bbox_inches="tight")
