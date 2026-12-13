#!/usr/bin/env python3
"""Precompute the artifacts the PS4 website loads.

The website runs entirely in the browser through WebAssembly, where an
econometrics stack is neither available nor fast, and the paper's panel is
1.4 GB. So the estimation happens here, offline, through the same
specifications as the replication in `src/em_project/koning.py`, and the site
reads a few small result files. Every number on the page traces back to this
script rather than to something typed into a chart.

Output is CSV rather than Parquet on purpose: reading Parquet in Pyodide pulls
in pyarrow, and these files are a few kilobytes. A run takes a few
minutes, most of it the event studies and the fixed effects with a trend per
start-up.

    scripts/build_site_data.py
"""

from __future__ import annotations

import math
import sys
from itertools import product
from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd

from em_project import koning, load

if TYPE_CHECKING:
    from em_project.estimators import Fit

PUBLIC: Path = Path(__file__).resolve().parent.parent / "site" / "public"

Row = dict[str, str | bool | int | float]


def _row(fit: Fit, *, term: str = koning.TREATMENT, **labels: str | bool) -> Row:
    """Reduce a fit to one coefficient, its interval and its percent.

    Parameters
    ----------
    fit
        A fitted specification from `em_project.koning`.
    term
        The coefficient to keep, the A/B testing dummy unless named.
    **labels
        Columns that say which specification the row belongs to.

    Returns
    -------
    dict
        The labels plus ``coef``, ``std_err``, ``ci_low``, ``ci_high`` and
        ``percent``, the change in visits the coefficient implies,
        ``exp(coef) - 1``.
    """
    estimate = fit[term]
    return {
        **labels,
        "coef": estimate.coef,
        "std_err": estimate.std_err,
        "ci_low": estimate.ci_low,
        "ci_high": estimate.ci_high,
        "percent": math.expm1(estimate.coef),
    }


def comparisons(panel: pd.DataFrame) -> pd.DataFrame:
    """Estimate the A/B effect with and without firm FE and the stack control.

    The four corners of Table 2, every one with week fixed effects. The paper's
    own column 2 absorbs firm instead of week fixed effects, so it is replaced
    here by the specification its label describes, which completes the grid.
    """
    specs = {
        (False, False): koning.TABLE_2[0],
        (False, True): koning.AS_LABELLED,
        (True, False): koning.TABLE_2[2],
        (True, True): koning.TABLE_2[3],
    }
    return pd.DataFrame(
        [
            _row(spec.fit(panel), firm_fe=firm_fe, stack=stack)
            for (firm_fe, stack), spec in specs.items()
        ]
    )


def specifications(panel: pd.DataFrame) -> pd.DataFrame:
    """Estimate the A/B effect under every combination of four choices.

    The site's "build your own estimate" section: how start-ups are compared
    (across start-ups, each with itself, each on its own growth path), whether
    the other tools on the site are held fixed, whether A/B testing half a year
    ahead is held fixed, and whether only start-ups that switch at some point
    count. Twenty-four regressions, every one with week fixed effects and
    standard errors clustered by start-up. Holding the lead fixed drops the
    last half year of the panel, where the lead is missing.
    """
    absorb = {"across": "week_id", "itself": koning.TWFE, "growth": koning.TWFE}
    rows: list[Row] = []
    choices = product(absorb, (False, True), (False, True), (False, True))
    for comparison, stack, lead, switchers in choices:
        regressors = [koning.TREATMENT]
        conditions: list[str] = []
        if stack:
            regressors.append("log1p_stack2")
        if lead:
            regressors.append("lead26")
            conditions.append("lead26 == lead26")
        if switchers:
            conditions.append("ab_switcher == 1")
        spec = koning.Spec(
            "Specifications",
            comparison,
            f"log1p_pageviews ~ {' + '.join(regressors)} | {absorb[comparison]}",
            sample=" and ".join(conditions) or None,
            growth=comparison == "growth",
        )
        fit = spec.fit(panel)
        row = _row(
            fit, comparison=comparison, stack=stack, lead=lead, switchers=switchers
        )
        rows.append({**row, "n_obs": fit.n_obs})
    return pd.DataFrame(rows)


def adoption() -> pd.DataFrame:
    """Share of start-ups using an A/B testing tool, week by week."""
    weekly = load(koning.PANEL, columns=["week_date", koning.TREATMENT])
    share = weekly.groupby("week_date", as_index=False)[koning.TREATMENT].mean()
    return pd.DataFrame(
        {
            "week": share["week_date"].dt.strftime("%Y-%m-%d"),
            "share": share[koning.TREATMENT].round(5),
        }
    )


def brackets(panel: pd.DataFrame) -> pd.DataFrame:
    """Figure 5: the change in the chance of a week in each visits bracket."""
    return pd.DataFrame(
        [_row(spec.fit(panel), bracket=spec.label) for spec in koning.FIGURE_5]
    )


def instrument() -> pd.DataFrame:
    """Estimate the paper's IV design: first stage and two-stage least squares."""
    google = koning.google_panel()
    return pd.DataFrame(
        [
            _row(spec.fit(google), term=spec.treatment, stage=spec.label)
            for spec in koning.IV
        ]
    ).assign(t_squared=lambda frame: (frame["coef"] / frame["std_err"]) ** 2)


def doubts(panel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Estimate how much of the main estimate survives our two checks.

    The checks are the paper's growth fixed effects, a linear trend per
    start-up, and our extension, the lead of A/B testing 26 weeks ahead. The
    lead is missing in the last half year, so the main estimate is repeated on
    the weeks the lead uses (``sample`` "lead") as its reference.

    Returns
    -------
    tuple of pandas.DataFrame
        First, one row per check with the coefficient on current A/B testing.
        Second, the lead table: one row per column of the extension and term,
        with the number of observations of the column.
    """
    main_fit = koning.TABLE_2[3].fit(panel)
    growth = next(
        spec
        for spec in koning.FIGURE_1
        if spec.group == "TWFE growth FE" and spec.label == "log(visits + 1)"
    )
    growth_fit = growth.fit(panel)
    lead_fits = [spec.fit(panel) for spec in koning.LEADS]
    checks = pd.DataFrame(
        [
            _row(main_fit, check="the paper's comparison", sample="all"),
            _row(
                growth_fit, check="each start-up on its own growth path", sample="all"
            ),
            _row(lead_fits[0], check="the paper's comparison", sample="lead"),
            _row(
                lead_fits[1], check="testing in half a year held fixed", sample="lead"
            ),
        ]
    )
    rows: list[Row] = []
    for column, fit in enumerate(lead_fits, start=1):
        for term in (koning.TREATMENT, "lead26", "lead52"):
            try:
                row = _row(fit, term=term, column=str(column), variable=term)
            except KeyError:
                continue
            rows.append({**row, "n_obs": fit.n_obs})
    return checks, pd.DataFrame(rows)


def omitted(panel: pd.DataFrame) -> pd.DataFrame:
    """Decompose the drop from column 3 to 4 of Table 2 by the OVB formula.

    One row per part: the A/B coefficient without and with the stack control,
    the stack's coefficient in column 4 (``gamma``) and the slope of the stack
    on A/B testing (``delta``). Least squares makes the first exactly the
    second plus ``gamma * delta``.
    """
    short = koning.TABLE_2[2].fit(panel)
    long = koning.TABLE_2[3].fit(panel)
    auxiliary = koning.OVB_AUXILIARY.fit(panel)
    return pd.DataFrame(
        [
            _row(short, part="without the stack"),
            _row(long, part="with the stack"),
            _row(long, term="log1p_stack2", part="gamma"),
            _row(auxiliary, part="delta"),
        ]
    )


def events() -> pd.DataFrame:
    """Figure 2, the event study, for all switchers, adopters and stoppers."""
    monthly = koning.event_panel()
    stops = monthly["stopper"]
    groups = {
        "all": monthly,
        "adopters": monthly[~stops],
        "stoppers": monthly[stops],
    }
    return pd.concat(
        [
            koning.event_study(frame, 18).assign(
                group=group, firms=frame["firm_id"].nunique()
            )
            for group, frame in groups.items()
        ],
        ignore_index=True,
    )


def facts(panel: pd.DataFrame) -> pd.DataFrame:
    """Collect the single numbers the site's text quotes.

    The sample counts, and the coefficient the authors' code estimates for
    column 2 of Table 2, which the site names next to the specification the
    column's label describes.
    """
    ever_tested = panel.groupby("firm_id")[koning.TREATMENT].max()
    values = {
        "start_ups": float(panel["firm_id"].nunique()),
        "weeks": float(panel["week_id"].nunique()),
        "ever_tested_share": float(ever_tested.mean()),
        "table_2_column_2": koning.TABLE_2[1].fit(panel)[koning.TREATMENT].coef,
    }
    return pd.DataFrame({"fact": list(values), "value": list(values.values())})


def main() -> int:
    """Write every site artifact and report what was written."""
    PUBLIC.mkdir(parents=True, exist_ok=True)
    panel = koning.panel()
    checks, leads = doubts(panel)
    artifacts = {
        "comparisons.csv": comparisons(panel),
        "adoption.csv": adoption(),
        "brackets.csv": brackets(panel),
        "facts.csv": facts(panel),
        "iv.csv": instrument(),
        "checks.csv": checks,
        "leads.csv": leads,
        "events.csv": events(),
        "specifications.csv": specifications(panel),
        "omitted.csv": omitted(panel),
    }
    repo = PUBLIC.parent.parent
    for name, frame in artifacts.items():
        path = PUBLIC / name
        frame.to_csv(path, index=False, float_format="%.6g")
        print(f"wrote {path.relative_to(repo)} ({path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
