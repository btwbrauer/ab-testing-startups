"""The regressions of Koning, Hasan and Chatterji (2022), as the authors ran them.

Every specification below is a line of ``analysis_of_ab_data_public.do`` from
the replication package, translated from Stata's ``reghdfe`` into an R formula,
together with the number the paper prints for it. Keeping both in one place is
what makes the replication checkable line by line, and it is how two places
where the code and the printed tables disagree came to light; the comments at
those specifications say which.

The paper: Rem Koning, Sharique Hasan and Aaron Chatterji, "Experimentation and
Start-up Performance: Evidence from A/B Testing", *Management Science* 68(9),
6434-6453, 2022.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

import pandas as pd

from em_project.data import load
from em_project.estimators import feols, fepois

if TYPE_CHECKING:
    from collections.abc import Sequence

    from em_project.estimators import Fit

__all__ = [
    "AS_LABELLED",
    "COLUMNS",
    "FIGURE_1",
    "FIGURE_5",
    "GOOGLE",
    "IV",
    "LEADS",
    "LEAD_WEEKS",
    "OVB_AUXILIARY",
    "PANEL",
    "TABLE_2",
    "TREATMENT",
    "Spec",
    "compare",
    "event_panel",
    "event_study",
    "google_panel",
    "panel",
]

PANEL: Final = "replication/data/ab_data.dta"
"""The firm-week panel: 35,262 start-ups observed weekly from 2015 to 2019."""

GOOGLE: Final = "replication/data/google_360_data.dta"
"""The panel for the IV design: Google Optimize adoption and Google Tag Manager use."""

TREATMENT: Final = "using_ab_only"
"""One in the weeks a start-up's website runs an A/B testing tool."""

COLUMNS: Final = (
    "firm_id",
    "week_id",
    "pageviews",
    "log1p_pageviews",
    "asinh_pageviews",
    TREATMENT,
    "log1p_stack2",
    "ab_switcher",
    "views1",
    "x0",
    "x1",
    "x500",
    "x5k",
    "x50k",
)
"""Every column the specifications below use: fourteen of the panel's fifty."""

LEAD_WEEKS: Final = (26, 52)
"""Horizons of the leads :func:`panel` adds: half a year and a year ahead."""

_CONTROLS: Final = f"{TREATMENT} + log1p_stack2"
TWFE: Final = "week_id + firm_id"
"""Week and start-up fixed effects, the paper's two-way comparison."""
_TWFE: Final = TWFE


@dataclass(frozen=True, slots=True)
class Spec:
    """One regression of the paper, and what the paper prints for it.

    Attributes
    ----------
    group
        Where the paper reports it, for example ``"Table 2"``.
    label
        The column or marker within that group.
    formula
        R formula with the absorbed fixed effects after the bar.
    published
        Coefficient on the treatment as printed, or ``None`` where the paper
        only plots it.
    published_se
        Its standard error as printed.
    sample
        A :meth:`pandas.DataFrame.query` restricting the panel, mirroring the
        ``if`` condition of the Stata line, or ``None`` for the full panel.
    poisson
        Estimate by Poisson pseudo-maximum likelihood on the outcome in levels
        instead of by least squares.
    growth
        Absorb a linear trend in weeks for every start-up as well, the paper's
        "startup growth FE", Stata's ``absorb(c.week_id##firm_id)``.
    treatment
        The coefficient the paper reports, and :func:`compare` compares.
    """

    group: str
    label: str
    formula: str
    published: float | None = None
    published_se: float | None = None
    sample: str | None = None
    poisson: bool = False
    treatment: str = TREATMENT
    growth: bool = False

    def fit(self, panel: pd.DataFrame) -> Fit:
        """Estimate the specification with standard errors clustered by firm.

        Parameters
        ----------
        panel
            The firm-week panel, as returned by :func:`panel`.

        Returns
        -------
        Fit
            The estimates, as the authors' ``vce(cluster firm_id)`` reports them.
        """
        data = panel if self.sample is None else panel.query(self.sample)
        if self.poisson:
            return fepois(self.formula, data, cluster="firm_id")
        trend = ("firm_id", "week_id") if self.growth else None
        return feols(self.formula, data, cluster="firm_id", trend=trend)


TABLE_2: Final = (
    Spec("Table 2", "(1)", f"log1p_pageviews ~ {TREATMENT} | week_id", 2.957, 0.046),
    # The table marks this column with week fixed effects and without firm fixed
    # effects. The authors' code absorbs firm_id instead (line 124 of the .do
    # file), and only that reproduces the printed 0.190; AS_LABELLED below is
    # what the label describes.
    Spec("Table 2", "(2)", f"log1p_pageviews ~ {_CONTROLS} | firm_id", 0.190, 0.024),
    Spec("Table 2", "(3)", f"log1p_pageviews ~ {TREATMENT} | {_TWFE}", 0.553, 0.026),
    Spec("Table 2", "(4)", f"log1p_pageviews ~ {_CONTROLS} | {_TWFE}", 0.131, 0.022),
)
"""Table 2: the A/B testing coefficient as fixed effects and controls enter."""

AS_LABELLED: Final = Spec(
    "Table 2", "(2) as labelled", f"log1p_pageviews ~ {_CONTROLS} | week_id"
)
"""Column 2 as the table describes it: week fixed effects and the stack control."""

_SWITCHERS: Final = "ab_switcher == 1"


def _growth(
    group: str, sample: str | None, printed: tuple[tuple[float, float], ...]
) -> tuple[Spec, ...]:
    """Return the three outcome transformations with a trend per start-up.

    Parameters
    ----------
    group
        The marker group of Figure 1.
    sample
        The sample restriction shared by the three, ``None`` for the full panel.
    printed
        Coefficient and standard error as printed, for log(visits + 1), IHS and
        no zeros, in this order: column 2 or 5 of Tables A1 to A3.

    Returns
    -------
    tuple of Spec
        One specification per transformation.
    """
    positive = "pageviews > 0" if sample is None else f"{sample} and pageviews > 0"
    return tuple(
        Spec(
            group,
            label,
            f"{outcome} ~ {_CONTROLS} | {_TWFE}",
            coef,
            se,
            rows,
            growth=True,
        )
        for (label, outcome, rows), (coef, se) in zip(
            (
                ("log(visits + 1)", "log1p_pageviews", sample),
                ("IHS", "asinh_pageviews", sample),
                ("no zeros", "log1p_pageviews", positive),
            ),
            printed,
            strict=True,
        )
    )


FIGURE_1: Final = (
    Spec(
        "TWFE",
        "log(visits + 1)",
        f"log1p_pageviews ~ {_CONTROLS} | {_TWFE}",
        0.131,
        0.022,
    ),
    Spec("TWFE", "IHS", f"asinh_pageviews ~ {_CONTROLS} | {_TWFE}", 0.123, 0.023),
    Spec(
        "TWFE",
        "no zeros",
        f"log1p_pageviews ~ {_CONTROLS} | {_TWFE}",
        0.126,
        0.015,
        "pageviews > 0",
    ),
    *_growth("TWFE growth FE", None, ((0.061, 0.019), (0.060, 0.020), (0.049, 0.011))),
    Spec(
        "Event study sample",
        "log(visits + 1)",
        f"log1p_pageviews ~ {_CONTROLS} | {_TWFE}",
        0.056,
        0.021,
        _SWITCHERS,
    ),
    # Printed as 0.048 (0.020), the same number as the growth-FE column next to
    # it in Table A2. The code shows why: the line meant to estimate this
    # marker (line 379) carries the firm-specific trends of the growth-FE
    # model, so the paper never reports the specification its label describes.
    Spec(
        "Event study sample",
        "IHS",
        f"asinh_pageviews ~ {_CONTROLS} | {_TWFE}",
        0.048,
        0.020,
        _SWITCHERS,
    ),
    Spec(
        "Event study sample",
        "no zeros",
        f"log1p_pageviews ~ {_CONTROLS} | {_TWFE}",
        0.050,
        0.015,
        f"{_SWITCHERS} and pageviews > 0",
    ),
    *_growth(
        "Event study growth FE",
        _SWITCHERS,
        ((0.047, 0.019), (0.048, 0.020), (0.027, 0.011)),
    ),
    *(
        Spec(
            group,
            label,
            f"log1p_pageviews ~ {_CONTROLS} | {_TWFE}",
            coef,
            se,
            f"{restriction}week_id in [1, {week}]",
        )
        for group, restriction, estimates in (
            ("TWFE 2x2", "", ((0.121, 0.058), (0.225, 0.054), (0.323, 0.043))),
            (
                "Event study 2x2",
                f"{_SWITCHERS} and ",
                ((0.064, 0.059), (0.121, 0.054), (0.191, 0.043)),
            ),
        )
        for (label, week), (coef, se) in zip(
            (("half a year", 26), ("one year", 52), ("four years", 208)),
            estimates,
            strict=True,
        )
    ),
)
"""Figure 1, every point printed in Tables A1-A4.

The growth-FE groups add a linear trend per firm. pyfixest's varying-slopes
syntax did not reproduce the equivalent dummy regression in a test on
2026-11-13; :func:`em_project.estimators.feols` absorbs the trends itself,
checked against that dummy regression in ``tests/test_feols.py``.
"""

FIGURE_5: Final = tuple(
    Spec("Figure 5", label, f"{outcome} ~ {_CONTROLS} | {_TWFE}")
    for outcome, label in (
        ("x0", "0 visits"),
        ("x1", "1 to 499"),
        ("x500", "500 to 4,999"),
        ("x5k", "5,000 to 49,999"),
        ("x50k", "50,000 or more"),
    )
)
"""Figure 5: the chance of a week in each visits bracket, as a linear probability.

The five brackets partition every week, so the five coefficients sum to zero.
The paper prints no numbers for this figure, only the plot.
"""

LEADS: Final = (
    Spec(
        "Leads",
        "column 4, same sample",
        f"log1p_pageviews ~ {_CONTROLS} | {_TWFE}",
        sample="lead26 == lead26",
    ),
    Spec(
        "Leads",
        "with A/B testing in t + 26",
        f"log1p_pageviews ~ {_CONTROLS} + lead26 | {_TWFE}",
        sample="lead26 == lead26",
    ),
    Spec(
        "Leads",
        "with A/B testing in t + 26 and t + 52",
        f"log1p_pageviews ~ {_CONTROLS} + lead26 + lead52 | {_TWFE}",
        sample="lead52 == lead52",
    ),
)
"""Our extension: a test of strict exogeneity by leads of the treatment.

Strict exogeneity requires the error of week t to be unrelated to A/B testing
in every week, the future included. Given today's tool use, whether a start-up
uses a tool half a year or a year from now should then not predict its visits
today (Wooldridge, *Econometric Analysis of Cross Section and Panel Data*,
section 10.7.1). The leads are missing in the last weeks of the panel, so the
first column re-estimates column 4 of Table 2 on the sample of the second
(``x == x`` is false only for a missing value).
"""

OVB_AUXILIARY: Final = Spec(
    "Omitted variable bias",
    "stack on A/B testing",
    f"log1p_stack2 ~ {TREATMENT} | {_TWFE}",
)
"""The auxiliary regression of the omitted-variable formula, column 3 to 4.

Column 3 of Table 2 leaves out the stack control that column 4 includes. With
the same fixed effects in both, least squares gives exactly
``beta_3 = beta_4 + gamma * delta``: ``gamma`` the stack's coefficient in
column 4, ``delta`` this regression's coefficient on A/B testing.
"""

_GOOGLE_FE: Final = "firm_id + week_id"

IV: Final = (
    Spec(
        "Table A7",
        "first stage",
        f"bw_google_optimize_360 ~ post_gtm | {_GOOGLE_FE}",
        0.018,
        0.003,
        treatment="post_gtm",
    ),
    Spec(
        "Table A8",
        "2SLS",
        f"log1p_pageviews ~ log1p_stack2 | {_GOOGLE_FE}"
        " | bw_google_optimize_360 ~ post_gtm",
        5.88,
        1.67,
        treatment="bw_google_optimize_360",
    ),
)
"""The paper's IV design, in its appendix: Google Optimize, launched free on
30 March 2017, instrumented with having used Google Tag Manager before, after
against before the launch. Run on :func:`google_panel`, not on the main panel.
"""


def google_panel() -> pd.DataFrame:
    """Load the panel of the IV design with integer identifiers.

    Returns
    -------
    pandas.DataFrame
        One row per start-up and week, with the columns :data:`IV` uses.
    """
    frame = load(
        GOOGLE,
        columns=[
            "firm_id",
            "week_id",
            "log1p_pageviews",
            "log1p_stack2",
            "bw_google_optimize_360",
            "post_gtm",
        ],
    )
    for identifier in ("firm_id", "week_id"):
        frame[identifier] = frame[identifier].astype("int32")
    return frame


def panel(columns: Sequence[str] = COLUMNS) -> pd.DataFrame:
    """Load the firm-week panel with integer identifiers.

    Parameters
    ----------
    columns
        Columns to read. Defaults to every one the specifications here use.

    Returns
    -------
    pandas.DataFrame
        One row per start-up and week, 7,334,496 rows in all.

    Notes
    -----
    Stata stores ``firm_id`` and ``week_id`` as floats. They are cast to
    integers so that fixed effects and sample restrictions compare exactly.
    With ``views1``, the visits in the first week, the panel also gets
    ``top1``: the start-up was among the largest 1 % when the panel began.
    With the treatment, it gets ``lead26`` and ``lead52``: the treatment
    :data:`LEAD_WEEKS` weeks later, missing where the panel has ended by then.
    Measuring size before nearly all adoption keeps the split from selecting on
    the outcome the treatment is meant to move.
    """
    frame = load(PANEL, columns=columns)
    for identifier in ("firm_id", "week_id"):
        if identifier in frame.columns:
            frame[identifier] = frame[identifier].astype("int32")
    if "views1" in frame.columns:
        first_week = frame.drop_duplicates("firm_id")["views1"]
        frame["top1"] = frame["views1"] >= first_week.quantile(0.99)
    if TREATMENT in frame.columns and {"firm_id", "week_id"} <= set(frame.columns):
        frame = frame.sort_values(["firm_id", "week_id"], ignore_index=True)
        by_firm = frame.groupby("firm_id")[TREATMENT]
        for weeks in LEAD_WEEKS:
            frame[f"lead{weeks}"] = by_firm.shift(-weeks)
    return frame


def compare(specs: Sequence[Spec], fits: Sequence[Fit]) -> pd.DataFrame:
    """Set our estimates of the treatment coefficient next to the printed ones.

    Parameters
    ----------
    specs
        The specifications, in the order they were fitted.
    fits
        Their fits, one per specification.

    Returns
    -------
    pandas.DataFrame
        One row per specification: ``group``, ``label``, ``published``,
        ``ours``, ``difference``, ``published_se``, ``ours_se`` and ``n_obs``.
        Published cells are missing where the paper prints no number.

    Raises
    ------
    ValueError
        ``specs`` and ``fits`` differ in length.
    """
    if len(specs) != len(fits):
        msg = f"Got {len(fits)} fits for {len(specs)} specifications."
        raise ValueError(msg)

    rows: list[dict[str, str | float | int | None]] = []
    for spec, fit in zip(specs, fits, strict=True):
        ours = fit[spec.treatment]
        rows.append(
            {
                "group": spec.group,
                "label": spec.label,
                "published": spec.published,
                "ours": ours.coef,
                "difference": (
                    None if spec.published is None else ours.coef - spec.published
                ),
                "published_se": spec.published_se,
                "ours_se": ours.std_err,
                "n_obs": fit.n_obs,
            }
        )
    return pd.DataFrame(rows)


def event_panel() -> pd.DataFrame:
    """Build the monthly panel of the paper's event study, Figure 2.

    Returns
    -------
    pandas.DataFrame
        One row per start-up and month, for the start-ups that switch A/B
        testing on or off exactly once in the panel, with ``months_from_event``:
        months since the switch, counted so that positive means with an A/B
        tool, for adopters and for start-ups that stop alike, and ``stopper``,
        true for the start-ups that stop rather than adopt.

    Notes
    -----
    Follows lines 217 to 256 of the authors' do file step by step. A switch is
    a week whose A/B status differs from the next week's; Stata compares the
    last week with a missing value and counts it too, so "exactly once" is
    two switches there and two here, where pandas compares with ``NaN`` the
    same way. Weeks collapse to calendar months: A/B use and the stack control
    by their maximum, log visits by their mean.
    """
    weekly = load(
        PANEL,
        columns=[
            "firm_id",
            "week_id",
            "week_date",
            TREATMENT,
            "log1p_stack2",
            "log1p_pageviews",
        ],
    ).sort_values(["firm_id", "week_id"])
    by_firm = weekly.groupby("firm_id")[TREATMENT]
    weekly = weekly[by_firm.transform("max") > by_firm.transform("min")]
    use = weekly[TREATMENT]
    switches = (
        (use != weekly.groupby("firm_id")[TREATMENT].shift(-1))
        .groupby(weekly["firm_id"])
        .transform("sum")
    )
    weekly = weekly[switches == 2]

    dates = pd.to_datetime(weekly["week_date"])
    monthly = (
        weekly.assign(month=dates.dt.year * 12 + dates.dt.month - 1)
        .groupby(["firm_id", "month"], as_index=False)
        .agg(
            using=(TREATMENT, "max"),
            log1p_stack2=("log1p_stack2", "max"),
            log1p_pageviews=("log1p_pageviews", "mean"),
        )
        .sort_values(["firm_id", "month"])
    )
    by_month = monthly.groupby("firm_id")["using"]
    on = (monthly["using"] == 1) & (by_month.shift(1) == 0)
    off = (monthly["using"] == 1) & (by_month.shift(-1) == 0)
    adopter = on.groupby(monthly["firm_id"]).transform("max")
    stopper = off.groupby(monthly["firm_id"]).transform("max")
    event = (monthly["month"] * (on | off)).groupby(monthly["firm_id"]).transform("max")
    monthly = monthly.assign(
        months_from_event=(monthly["month"] - event).where(
            adopter, event - monthly["month"]
        ),
        stopper=stopper & ~adopter,
    )
    keep = adopter | stopper
    monthly = monthly[keep].reset_index(drop=True)
    monthly["firm_id"] = monthly["firm_id"].astype("int32")
    monthly["months_from_event"] = monthly["months_from_event"].astype("int32")
    return monthly


def _event_term(month: int) -> str:
    """Name the dummy for a month relative to the event, ``pre3`` or ``post0``."""
    return f"pre{-month}" if month < 0 else f"post{month}"


def event_study(monthly: pd.DataFrame, window: int) -> pd.DataFrame:
    """Estimate the paper's lead-lag model, Figure 2, on :func:`event_panel`.

    Parameters
    ----------
    monthly
        The panel :func:`event_panel` returns.
    window
        Months before and after the switch with a dummy of their own: 18 for
        panel A of Figure 2, 36 for panel B. Months further out are binned
        into the first and the last dummy, ``eventdd``'s ``accum``.

    Returns
    -------
    pandas.DataFrame
        One row per month from ``-window`` to ``window``, with ``coef``,
        ``std_err``, ``ci_low`` and ``ci_high``; the month before the switch is
        the baseline and has zeros.

    Notes
    -----
    The authors' ``eventdd`` line: ``log1p_pageviews`` on the dummies and the
    stack control, absorbing month fixed effects and a linear trend per
    start-up (``absorb(month_date firm_id##c.month_date)``), clustered by
    start-up.
    """
    months = [m for m in range(-window, window + 1) if m != -1]
    binned = monthly["months_from_event"].clip(-window, window)
    dummies = pd.DataFrame(
        {_event_term(m): (binned == m).astype("float64") for m in months},
        index=monthly.index,
    )
    data = pd.concat([monthly, dummies], axis=1)
    terms = " + ".join(dummies.columns)
    fit = feols(
        f"log1p_pageviews ~ {terms} + log1p_stack2 | month + firm_id",
        data,
        cluster="firm_id",
        trend=("firm_id", "month"),
    )
    rows = [
        (m, 0.0, 0.0, 0.0, 0.0)
        if m == -1
        else (
            m,
            fit[_event_term(m)].coef,
            fit[_event_term(m)].std_err,
            fit[_event_term(m)].ci_low,
            fit[_event_term(m)].ci_high,
        )
        for m in range(-window, window + 1)
    ]
    return pd.DataFrame(rows, columns=["month", "coef", "std_err", "ci_low", "ci_high"])
