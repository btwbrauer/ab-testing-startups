"""PS3: replicating Koning, Hasan and Chatterji (2022).

Open it with `just replicate main`. Run as a script, `uv run python
replication/main.py`, it fits every model and writes the report's tables and
figures to report/generated/, together with numbers.tex, a LaTeX macro for
every number the report quotes. A full run takes about six minutes.
"""

import marimo

__generated_with = "0.25.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _(mo):
    mo.md(r"""
    # Replicating Koning, Hasan and Chatterji (2022)

    *Experimentation and Start-up Performance: Evidence from A/B Testing*,
    Management Science 68(9). The data is the authors' replication package,
    see `replication/data/README.md`: 35,262 start-ups observed weekly from
    2015 to 2019, 7,334,496 start-up weeks.

    Every regression is defined once, in `src/em_project/koning.py`, as the
    authors ran it in their Stata file and next to the number the paper
    prints for it. This notebook fits them, sets ours against theirs, and
    writes the tables and figures the report includes.
    """)
    return


@app.cell
def _():
    import pandas as pd

    from em_project import koning, repo_root
    from em_project.report import coefficient_figure, event_figure, tabular

    out = repo_root() / "report" / "generated"
    out.mkdir(parents=True, exist_ok=True)
    panel = koning.panel()
    return coefficient_figure, event_figure, koning, out, panel, pd, tabular


@app.cell
def _(mo):
    mo.md(r"""
    ## Table 2: the main result

    The dependent variable is $\log(\text{visits} + 1)$ in a start-up week,
    the regressor of interest a dummy for using an A/B testing tool that
    week. Standard errors are clustered by start-up. Column 4 is the paper's
    preferred estimate.
    """)
    return


@app.cell
def _(koning, panel):
    table2_specs = (*koning.TABLE_2, koning.AS_LABELLED)
    table2_fits = [spec.fit(panel) for spec in table2_specs]
    table2 = koning.compare(table2_specs, table2_fits)
    table2
    return table2, table2_fits


@app.cell
def _(mo, table2):
    labelled = table2.set_index("label").loc["(2) as labelled", "ours"]
    printed = table2.set_index("label").loc["(2)", "published"]
    largest_gap = table2["difference"].abs().max()
    mo.md(
        rf"""
        All four columns match the printed coefficients and standard errors to
        three decimals; the largest gap is {largest_gap:.4f}.

        Column 2 needs a remark. The paper labels it with week fixed effects and
        no firm fixed effects, but the authors' code absorbs `firm_id` instead,
        and only that reproduces the printed {printed:.3f}. Estimated as
        labelled, with week fixed effects and the technology stack control,
        the coefficient is {labelled:.3f}.
        """
    )
    return


@app.cell
def _(koning, out, pd, table2_fits, tabular):
    def _cells(fit, spec):
        estimate = fit[koning.TREATMENT]
        absorbed = spec.formula.split("|")[1]
        return [
            f"{estimate.coef:.3f}{estimate.stars}",
            f"({estimate.std_err:.3f})",
            f"{spec.published:.3f}",
            f"({spec.published_se:.3f})",
            f"{fit.n_obs:,}",
            "Y" if "week_id" in absorbed else "",
            "Y" if "firm_id" in absorbed else "",
            "Y" if "log1p_stack2" in spec.formula else "",
        ]

    table2_latex = pd.DataFrame(
        {
            spec.label: _cells(fit, spec)
            for spec, fit in zip(
                koning.TABLE_2, table2_fits[: len(koning.TABLE_2)], strict=True
            )
        },
        index=[
            "Using an A/B testing tool",
            "",
            "As printed in the paper",
            " ",
            "Observations",
            "Week fixed effects",
            "Firm fixed effects",
            "Technology stack control",
        ],
    )
    (out / "table2.tex").write_text(
        tabular(table2_latex, midrules=[2, 4]), encoding="utf-8"
    )
    table2_latex
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Figure 1: how robust is the main result?

    The paper's specification chart re-estimates column 4 with other
    transformations of visits (inverse hyperbolic sine, dropping weeks
    without visits), on the start-ups that switch tools (the event study
    sample), and as simple two-period comparisons of week 1 with a later
    week. The growth-FE groups add a linear trend per start-up, which
    `feols(..., trend=...)` absorbs exactly, see `FIGURE_1` in `koning.py`.
    """)
    return


@app.cell
def _(coefficient_figure, koning, mo, out, panel):
    figure1_fits = [spec.fit(panel) for spec in koning.FIGURE_1]
    figure1 = koning.compare(koning.FIGURE_1, figure1_fits)
    _plot = figure1.assign(label=figure1["group"] + ": " + figure1["label"])
    for _suffix in ("pdf", "png"):
        coefficient_figure(
            _plot,
            out / f"figure1.{_suffix}",
            xlabel="Coefficient on using an A/B testing tool",
        )
    mo.vstack([mo.image(src=str(out / "figure1.png")), figure1])
    return (figure1,)


@app.cell
def _(figure1, mo):
    _ihs = figure1.query("group == 'Event study sample' and label == 'IHS'").iloc[0]
    _ihs_growth = figure1.query(
        "group == 'Event study growth FE' and label == 'IHS'"
    ).iloc[0]
    _others = figure1.drop(_ihs.name)
    mo.md(
        rf"""
        {len(_others)} of the {len(figure1)} points match the printed numbers
        to within {_others["difference"].abs().max():.3f}. The exception is the
        IHS marker on the event study sample: we estimate {_ihs["ours"]:.3f},
        the paper prints {_ihs["published"]:.3f}. The authors' line for this
        marker absorbs a trend per start-up, the growth-FE model, which we
        estimate at {_ihs_growth["ours"]:.3f}: that is why the paper prints the
        same number twice.
        """
    )
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Figure 5: scale or fail

    The same model with five dummies as outcomes, one per visits bracket.
    Each week falls in exactly one bracket, so the five coefficients must sum
    to zero, a check that comes for free.
    """)
    return


@app.cell
def _(coefficient_figure, koning, mo, out, panel):
    figure5_fits = [spec.fit(panel) for spec in koning.FIGURE_5]
    figure5 = koning.compare(koning.FIGURE_5, figure5_fits)
    for _suffix in ("pdf", "png"):
        coefficient_figure(
            figure5,
            out / f"figure5.{_suffix}",
            xlabel="Change in the probability of a week in this bracket",
        )
    mo.vstack(
        [
            mo.image(src=str(out / "figure5.png")),
            figure5,
            mo.md(f"Sum of the five coefficients: {figure5['ours'].sum():.2e}."),
        ]
    )
    return (figure5,)


@app.cell
def _(mo):
    mo.md(r"""
    ## Omitted variable bias, in numbers

    Column 3 of Table 2 leaves out the technology stack control that column 4
    includes. The formula from class, $\hat\beta_{\text{short}} =
    \hat\beta_{\text{long}} + \hat\gamma \hat\delta$, holds exactly in
    the sample when both regressions absorb the same fixed effects:
    $\hat\gamma$ is the stack's coefficient in column 4, $\hat\delta$ the
    coefficient of an auxiliary regression of the stack on A/B testing.
    """)
    return


@app.cell
def _(koning, mo, panel, table2_fits):
    _short, _long = table2_fits[2], table2_fits[3]
    _auxiliary = koning.OVB_AUXILIARY.fit(panel)
    ovb = {
        "short": _short[koning.TREATMENT].coef,
        "long": _long[koning.TREATMENT].coef,
        "gamma": _long["log1p_stack2"].coef,
        "delta": _auxiliary[koning.TREATMENT].coef,
    }
    ovb["product"] = ovb["gamma"] * ovb["delta"]
    mo.md(
        rf"""
        $\hat\gamma$ = {ovb["gamma"]:.3f}, $\hat\delta$ = {ovb["delta"]:.3f},
        so $\hat\gamma \hat\delta$ = {ovb["product"]:.3f}, against
        $\hat\beta_3 - \hat\beta_4$ = {ovb["short"] - ovb["long"]:.3f}.
        """
    )
    return (ovb,)


@app.cell
def _(mo):
    mo.md(r"""
    ## Figure 2: the event study

    The authors' lead-lag model (do file, lines 217 to 292): start-ups that
    switch A/B testing on or off exactly once, aggregated to months, with a
    dummy for each month from 18 before to 18 after the switch, months
    further out binned into the end points, the month before as the baseline,
    month fixed effects and a linear trend per start-up. For start-ups that
    stop, months count backwards, so positive months are always months with
    an A/B tool. The paper prints only the plot. We split the sample into
    start-ups that adopt and start-ups that stop, which the paper pools.
    """)
    return


@app.cell
def _(event_figure, koning, mo, out):
    _monthly = koning.event_panel()
    _stops = _monthly["stopper"]
    event = {
        "all": koning.event_study(_monthly, 18),
        "adopters": koning.event_study(_monthly[~_stops], 18),
        "stoppers": koning.event_study(_monthly[_stops], 18),
        "long": koning.event_study(_monthly, 36),
    }
    event_firms = {
        "all": _monthly["firm_id"].nunique(),
        "stoppers": _monthly.loc[_stops, "firm_id"].nunique(),
    }
    for _suffix in ("pdf", "png"):
        event_figure(
            {
                "All switchers, as in the paper": event["all"],
                "Start-ups that adopt": event["adopters"],
                "Start-ups that stop": event["stoppers"],
            },
            out / f"figure2.{_suffix}",
            xlabel="Months from the switch (negative: months without an A/B tool)",
            ylabel="Coefficient, log(visits + 1)",
        )
    mo.vstack([mo.image(src=str(out / "figure2.png")), event_firms])
    return event, event_firms


@app.cell
def _(mo):
    mo.md(r"""
    ## The IV design (Tables A7 and A8)

    In its appendix the paper instruments the use of Google Optimize, launched
    free on 30 March 2017, with having used Google Tag Manager before, after
    against before the launch. It runs on a separate panel of 20,958
    start-ups. With one instrument, the first-stage F statistic is the squared
    t statistic of the first stage.
    """)
    return


@app.cell
def _(koning):
    _google = koning.google_panel()
    iv_fits = [spec.fit(_google) for spec in koning.IV]
    iv = koning.compare(koning.IV, iv_fits)
    iv_firms = _google["firm_id"].nunique()
    iv
    return iv, iv_firms


@app.cell
def _(mo):
    mo.md(r"""
    ## Extension: a test of strict exogeneity

    If tool use is strictly exogenous, using a tool half a year (or a year)
    from now should not predict visits today, given today's tool use. We add
    those leads to column 4 of Table 2 and test their coefficients against
    zero.
    """)
    return


@app.cell
def _(koning, mo, out, panel, pd, tabular):
    lead_fits = [spec.fit(panel) for spec in koning.LEADS]

    def _cells(fit, term):
        try:
            estimate = fit[term]
        except KeyError:
            return ["", ""]
        return [
            f"{estimate.coef:.3f}{estimate.stars}".replace("-", "\N{MINUS SIGN}"),
            f"({estimate.std_err:.3f})",
        ]

    _terms = (koning.TREATMENT, "lead26", "lead52")
    leads_latex = pd.DataFrame(
        {
            f"({i})": [c for term in _terms for c in _cells(fit, term)]
            + [f"{fit.n_obs:,}"]
            for i, fit in enumerate(lead_fits, start=1)
        },
        index=[
            "A/B testing in week t",
            "",
            "A/B testing in week t + 26",
            " ",
            "A/B testing in week t + 52",
            "  ",
            "Observations",
        ],
    )
    (out / "leads.tex").write_text(tabular(leads_latex, midrules=[6]), encoding="utf-8")
    leads = {
        "base": lead_fits[0][koning.TREATMENT],
        "current": lead_fits[1][koning.TREATMENT],
        "lead26": lead_fits[1]["lead26"],
        "both26": lead_fits[2]["lead26"],
        "both52": lead_fits[2]["lead52"],
        "nobs": lead_fits[1].n_obs,
    }
    mo.vstack([leads_latex])
    return (leads,)


@app.cell
def _(
    event,
    event_firms,
    figure1,
    figure5,
    iv,
    iv_firms,
    koning,
    leads,
    out,
    ovb,
    panel,
    table2,
):
    import math as _math

    def _number(value, digits=3):
        return f"{value:.{digits}f}".replace("-", "$-$")

    def _percent(value):
        return f"{100 * value:,.1f}\\,\\%".replace("-", "$-$")

    _t2 = table2.set_index("label")
    _ihs = figure1.query("group == 'Event study sample' and label == 'IHS'").iloc[0]
    _numbers = {
        "Nobs": f"{len(panel):,}",
        "Nfirms": f"{panel['firm_id'].nunique():,}",
        "Nweeks": f"{panel['week_id'].nunique()}",
        "Adopters": f"{int(panel.groupby('firm_id')[koning.TREATMENT].max().sum()):,}",
        "ZeroShare": _percent((panel["pageviews"] == 0).mean()),
        "TabTwoGap": _number(_t2["difference"].abs().max(), 4),
        "TabTwoTwoLabelled": _number(_t2.loc["(2) as labelled", "ours"]),
        "IhsEventOurs": _number(_ihs["ours"]),
        "IhsEventPrinted": _number(_ihs["published"]),
        "FigOneGap": _number(figure1.drop(_ihs.name)["difference"].abs().max()),
        "FigFiveSum": f"{figure5['ours'].sum():.5f}".replace("-", "$-$"),
        "FigOnePoints": f"{len(figure1)}",
        "OvbGamma": _number(ovb["gamma"]),
        "OvbDelta": _number(ovb["delta"]),
        "OvbProduct": _number(ovb["product"]),
        "OvbGap": _number(ovb["short"] - ovb["long"]),
        "EsFirms": f"{event_firms['all']:,}",
        "EsStoppers": f"{event_firms['stoppers']:,}",
        "EsAdopters": f"{event_firms['all'] - event_firms['stoppers']:,}",
    }
    _growth = figure1.set_index(["group", "label"])
    for _name, _group in (("Twfe", "TWFE growth FE"), ("Es", "Event study growth FE")):
        _row = _growth.loc[(_group, "log(visits + 1)")]
        _numbers[f"Growth{_name}"] = _number(_row["ours"])
        _numbers[f"Growth{_name}SE"] = _number(_row["ours_se"])
    for _curve, _prefix in (
        ("all", "Es"),
        ("adopters", "EsAdopt"),
        ("stoppers", "EsStop"),
    ):
        _by_month = event[_curve].set_index("month")
        for _month, _word in (
            (-12, "PreTwelve"),
            (-6, "PreSix"),
            (0, "PostZero"),
            (12, "PostTwelve"),
        ):
            _numbers[f"{_prefix}{_word}"] = _number(_by_month.loc[_month, "coef"])
            _numbers[f"{_prefix}{_word}SE"] = _number(_by_month.loc[_month, "std_err"])
    _long = event["long"].set_index("month").loc[35]
    _numbers["EsLongThirtyFive"] = _number(_long["coef"])
    _numbers["EsLongThirtyFivePct"] = _percent(_math.expm1(_long["coef"]))
    for _name, _label in zip(
        ("One", "Two", "Three", "Four"), ("(1)", "(2)", "(3)", "(4)"), strict=True
    ):
        _numbers[f"TabTwo{_name}"] = _number(_t2.loc[_label, "ours"])
        _numbers[f"TabTwo{_name}SE"] = _number(_t2.loc[_label, "ours_se"])
        _numbers[f"TabTwo{_name}Pct"] = _percent(_math.expm1(_t2.loc[_label, "ours"]))
    _iv = iv.set_index("label")
    _first = _iv.loc["first stage"]
    _numbers["IvFirst"] = _number(_first["ours"])
    _numbers["IvFirstSE"] = _number(_first["ours_se"])
    _numbers["IvF"] = _number((_first["ours"] / _first["ours_se"]) ** 2, 1)
    _numbers["IvTwo"] = _number(_iv.loc["2SLS", "ours"])
    _numbers["IvTwoSE"] = _number(_iv.loc["2SLS", "ours_se"])
    _numbers["IvTwoFactor"] = f"{_math.exp(_iv.loc['2SLS', 'ours']):,.0f}"
    _numbers["IvNfirms"] = f"{iv_firms:,}"
    for _name, _key in (
        ("Base", "base"),
        ("Current", "current"),
        ("TwentySix", "lead26"),
        ("BothTwentySix", "both26"),
        ("BothFiftyTwo", "both52"),
    ):
        _numbers[f"Lead{_name}"] = _number(leads[_key].coef)
        _numbers[f"Lead{_name}SE"] = _number(leads[_key].std_err)
    _numbers["LeadT"] = _number(leads["lead26"].coef / leads["lead26"].std_err, 1)
    _numbers["LeadTwentySixPct"] = _percent(_math.expm1(leads["lead26"].coef))
    _numbers["LeadNobs"] = f"{leads['nobs']:,}"
    (out / "numbers.tex").write_text(
        "".join(
            f"\\newcommand{{\\{_name}}}{{{_value}}}\n"
            for _name, _value in _numbers.items()
        ),
        encoding="utf-8",
    )
    _numbers
    return


if __name__ == "__main__":
    app.run()
