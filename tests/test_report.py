"""The report's tables and figures: valid LaTeX, and files that exist."""

import math
from pathlib import Path

import pandas as pd
import pytest

from em_project.report import coefficient_figure, escape, event_figure, tabular


def test_escape_neutralises_every_special_character() -> None:
    assert escape("50% & $5_000 #1 {x} ~ ^") == (
        r"50\% \& \$5\_000 \#1 \{x\} \textasciitilde{} \textasciicircum{}"
    )
    assert escape("a\\b") == r"a\textbackslash{}b"
    assert escape("\N{MINUS SIGN}0.318") == "$-$0.318"


def test_tabular_has_header_rules_and_one_line_per_row() -> None:
    frame = pd.DataFrame(
        {"(1)": ["0.131***", "(0.022)", "Y"], "(2)": ["0.553", "(0.026)", ""]},
        index=["Using A/B tool?", "", "Week FE"],
    )
    latex = tabular(frame, midrules=[2])
    lines = latex.splitlines()

    assert lines[0] == r"\begin{tabular}{lcc}"
    assert r" & (1) & (2) \\" in lines
    assert r"Using A/B tool? & 0.131*** & 0.553 \\" in lines
    assert lines.count(r"\midrule") == 2
    assert lines.index(r"\midrule", 4) == lines.index(r"Week FE & Y &  \\") - 1
    assert lines[-1] == r"\end{tabular}"


def test_coefficient_figure_writes_a_pdf(tmp_path: Path) -> None:
    frame = pd.DataFrame(
        {
            "label": ["TWFE", "2x2, one year"],
            "ours": [0.1305, 0.2249],
            "ours_se": [0.0215, 0.054],
            "published": [0.131, math.nan],
        }
    )
    target = tmp_path / "figure.pdf"
    coefficient_figure(frame, target, xlabel="A/B testing coefficient")
    assert target.read_bytes().startswith(b"%PDF")


def _curve(shift: float) -> pd.DataFrame:
    month = list(range(-3, 4))
    coef = [0.0 if m == -1 else shift + 0.01 * m for m in month]
    return pd.DataFrame(
        {
            "month": month,
            "coef": coef,
            "ci_low": [c - 0.02 for c in coef],
            "ci_high": [c + 0.02 for c in coef],
        }
    )


def test_event_figure_writes_a_pdf(tmp_path: Path) -> None:
    target = tmp_path / "event.pdf"
    event_figure(
        {"All": _curve(0.0), "Adopters": _curve(0.05)},
        target,
        xlabel="Months from the switch",
        ylabel="Coefficient",
    )
    assert target.read_bytes().startswith(b"%PDF")


def test_event_figure_refuses_more_curves_than_colours(tmp_path: Path) -> None:
    curves = {str(i): _curve(0.0) for i in range(4)}
    with pytest.raises(ValueError, match="At most 3 curves"):
        event_figure(curves, tmp_path / "x.pdf", xlabel="", ylabel="")
