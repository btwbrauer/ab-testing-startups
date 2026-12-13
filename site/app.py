"""The website about Koning, Hasan and Chatterji (2022).

Runs entirely in the browser. `just site-build` exports this notebook to a
static WebAssembly bundle with no server behind it, which is what makes it
publishable as a portfolio piece and free to host.

Two rules keep it that way:

* Data is read from `site/public/`, never from the filesystem, and always
  through `mo.notebook_location()` -- that resolves to a path when editing and
  to a URL in the browser. `scripts/build_site_data.py` produces those files,
  and every number on the page comes from them. In the browser they are
  fetched with `pyodide.http.pyfetch`, the browser's own fetch: pandas would
  go through Pyodide's `urllib` shim, which breaks on the gzipped, chunked
  responses every real host sends.
* Nothing heavy is imported. pandas and altair exist in Pyodide; the
  econometrics does not, so estimation happens offline in the build script.
"""

import marimo

__generated_with = "0.25.1"
app = marimo.App(
    width="medium",
    app_title="Does A/B testing help start-ups grow?",
    # Relative to the working directory, not to this file: `marimo export`
    # hands the template the bare file name. Run the export from the root.
    html_head_file="site/head.html",
)


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
async def _(mo):
    import io
    import sys

    import altair as alt
    import pandas as pd

    base = mo.notebook_location() / "public"

    async def _read(name):
        location = str(base / name)
        if sys.platform != "emscripten":
            return pd.read_csv(location)
        from pyodide.http import pyfetch

        response = await pyfetch(location)
        if not response.ok:
            raise OSError(f"{location}: HTTP {response.status}")
        return pd.read_csv(io.StringIO(await response.string()))

    comparisons = await _read("comparisons.csv")
    adoption = await _read("adoption.csv")
    brackets = await _read("brackets.csv")
    facts = (await _read("facts.csv")).set_index("fact")["value"]
    iv = (await _read("iv.csv")).set_index("stage")
    checks = await _read("checks.csv")
    leads = await _read("leads.csv")
    events = await _read("events.csv")
    specifications = await _read("specifications.csv")
    omitted = await _read("omitted.csv")

    def part(number, title):
        """Open one of the page's four parts with a rule and a small label."""
        return mo.md(
            "---\n\n"
            '<p style="margin:0;font-size:0.8rem;font-weight:600;'
            'letter-spacing:0.08em;text-transform:uppercase;opacity:0.7">'
            f"Part {number} of 4 \N{MIDDLE DOT} {title}</p>"
        )

    return (
        adoption,
        alt,
        brackets,
        checks,
        comparisons,
        events,
        facts,
        iv,
        leads,
        omitted,
        part,
        pd,
        specifications,
    )


@app.cell
def _(checks, comparisons, facts, leads, mo):
    _main = comparisons.query("firm_fe and stack").iloc[0]
    _naive = comparisons.query("not firm_fe and not stack").iloc[0]
    _lead = leads.query("column == 2 and variable == 'lead26'").iloc[0]
    _growth = checks.iloc[1]

    def _card(row, label, caption):
        return mo.stat(
            value=f"+{row['percent']:,.0%}",
            label=label,
            caption=caption,
            bordered=True,
        )

    _answer = (
        f"### Start-ups get about {_main['percent']:.0%} more website visits "
        "in the weeks they run A/B tests. But they start testing when they "
        "are already growing, so the tool itself probably adds less than half "
        "of that."
    )
    mo.vstack(
        [
            mo.md(
                f"""
                # Does A/B testing help start-ups grow?

                {_answer}

                *A replication of Rem Koning, Sharique Hasan and Aaron
                Chatterji (2022),
                [Experimentation and Start-up Performance: Evidence from A/B
                Testing](https://doi.org/10.1287/mnsc.2021.4209), Management
                Science 68(9).*

                **More visits in weeks with A/B testing, compared three ways:**
                """
            ),
            mo.hstack(
                [
                    _card(
                        _naive,
                        "Testers against all other start-ups",
                        "Unfair: testers are bigger to begin with",
                    ),
                    _card(
                        _main,
                        "Each start-up against itself",
                        "The paper's answer",
                    ),
                    _card(
                        _growth,
                        "Each start-up against its own trend",
                        "Our check: the trend explains half",
                    ),
                ],
                widths="equal",
                gap=1,
                wrap=True,
            ),
            mo.callout(
                mo.md(
                    f"""
                    **The paper in five lines**

                    - **The question.** Before changing their website, many
                      start-ups show two versions to different visitors and
                      keep the one that works better: an A/B test. Does this
                      habit make a young company grow faster?
                    - **The data.** {facts["start_ups"]:,.0f} start-ups,
                      followed week by week from 2015 to 2019: how many people
                      visited their website, and whether an A/B testing tool
                      was running on it. {facts["ever_tested_share"]:.0%} of
                      them tested at some point.
                    - **The method.** Compare each start-up with itself: its
                      weeks with a testing tool against its weeks without one.
                    - **The paper's answer.** About
                      **{_main["percent"]:.0%} more visits** in weeks with a
                      testing tool.
                    - **What we found.** Rerunning the authors' analysis on
                      their own data gives the same numbers, except for one
                      chart. But start-ups pick up a testing tool when they are
                      already on the way up: those that *will* test in half a
                      year already have {_lead["percent"]:.0%} more visits
                      today. Read the {_main["percent"]:.0%} as the most the
                      tool could do; the true effect is probably much smaller.
                    """
                ),
                kind="info",
            ),
            mo.md(
                """
                The page has four parts: what the paper finds, why the true
                effect is probably smaller, two tools to try it yourself, and
                three exam questions.
                """
            ),
        ]
    )
    return


@app.cell
def _(adoption, alt, mo, part, pd):
    _event = pd.DataFrame(
        {"week": ["2017-12-01"], "label": ["Optimizely ends its free plan"]}
    )
    _chart = (
        alt.Chart(adoption)
        .mark_line(color="#2166ac", strokeWidth=2)
        .encode(
            x=alt.X("week:T", title=None),
            y=alt.Y(
                "share:Q",
                title="Start-ups running an A/B test",
                axis=alt.Axis(format="%"),
            ),
            tooltip=[
                alt.Tooltip("week:T", title="Week of"),
                alt.Tooltip("share:Q", title="Share testing", format=".1%"),
            ],
        )
        + alt.Chart(_event)
        .mark_rule(color="#888", strokeDash=[4, 4])
        .encode(x="week:T")
        + alt.Chart(_event)
        .mark_text(align="right", dx=-6, color="#888")
        .encode(x="week:T", y=alt.value(150), text="label:N")
    ).properties(
        width="container",
        height=240,
        description=(
            "Line chart: the share of start-ups running an A/B testing "
            "tool each week, 2015 to 2019, mostly below one in ten. It "
            "drops after Optimizely ends its free plan in December 2017."
        ),
    )
    mo.vstack(
        [
            part(1, "What the paper finds"),
            mo.md(
                """
                ## How common is A/B testing?

                **Rare: in any given week, fewer than one start-up in ten
                runs a testing tool.**
                """
            ),
            _chart,
        ]
    )
    return


@app.cell
def _(comparisons, mo):
    _main = comparisons.query("firm_fe and stack").iloc[0]
    _naive = comparisons.query("not firm_fe and not stack").iloc[0]
    firm_fe = mo.ui.switch(value=False, label="Compare each start-up only with itself")
    stack = mo.ui.switch(
        value=False, label="Hold the rest of its website technology fixed"
    )
    mo.vstack(
        [
            mo.md(
                f"""
                ## Are testers simply better start-ups?

                **Mostly, yes: comparing like with like shrinks the gain from
                {_naive["percent"]:,.0%} to {_main["percent"]:.0%}.**

                Start-ups that test are bigger, better funded or better run to
                begin with. Switch on the two adjustments the paper makes and
                watch the estimate shrink.
                """
            ),
            mo.hstack([firm_fe, stack], justify="start", gap=2, wrap=True),
        ]
    )
    return firm_fe, stack


@app.cell
def _(alt, comparisons, facts, firm_fe, mo, stack):
    _names = {
        (False, False): "Testers against everyone",
        (False, True): "Testers against everyone, technology fixed",
        (True, False): "Each start-up against itself",
        (True, True): "Each start-up against itself, technology fixed",
    }
    _frame = comparisons.assign(
        comparison=[
            _names[(bool(f), bool(s))]
            for f, s in zip(comparisons["firm_fe"], comparisons["stack"], strict=True)
        ],
        selected=(comparisons["firm_fe"] == firm_fe.value)
        & (comparisons["stack"] == stack.value),
    )
    _chosen = _frame[_frame["selected"]].iloc[0]
    _bars = (
        alt.Chart(_frame)
        .mark_bar()
        .encode(
            x=alt.X(
                "percent:Q",
                title=["More visits in weeks", "with A/B testing"],
                axis=alt.Axis(format="%"),
            ),
            y=alt.Y(
                "comparison:N",
                sort=None,
                title=None,
                # The long names break after the comma instead of being cut.
                axis=alt.Axis(labelExpr="split(datum.label, ', ')", labelLimit=0),
            ),
            color=alt.condition(
                alt.datum.selected, alt.value("#b2182b"), alt.value("#d9d9d9")
            ),
            tooltip=[
                alt.Tooltip("comparison:N", title="Comparison"),
                alt.Tooltip("percent:Q", title="More visits", format="+,.0%"),
            ],
        )
    )
    _values = (
        alt.Chart(_frame)
        .mark_text(align="left", dx=5)
        .encode(
            x="percent:Q",
            y=alt.Y("comparison:N", sort=None),
            text=alt.Text("percent:Q", format="+,.0%"),
            color=alt.condition(
                alt.datum.selected, alt.value("#b2182b"), alt.value("#888")
            ),
        )
    )
    _bars = (_bars + _values).properties(
        width="container",
        height=180,
        # Room for the longest bar's label, which a phone would cut off.
        padding={"left": 5, "top": 5, "right": 35, "bottom": 5},
        description=(
            "Bar chart: the estimated gain in visits under four "
            "comparisons; the selected one is red."
        ),
    )

    def _name(row):
        return f"**{row.comparison}**" if row.selected else row.comparison

    _table = "\n".join(
        [
            "| Comparison | Estimate | Uncertainty | More visits |",
            "| --- | --: | --: | --: |",
            *(
                f"| {_name(row)} | {row.coef:.3f} "
                f"| ({row.std_err:.3f}) | {row.percent:+.0%} |"
                for row in _frame.itertuples()
            ),
            "",
            "Every comparison is between start-ups in the same calendar week. "
            "*Estimate* is the regression coefficient, on a logarithmic scale; "
            "*more visits* turns it into a percentage. *Uncertainty* is its "
            "standard error: the estimate is likely within about two of them "
            "of the truth. The second row is column 2 of the paper's Table 2 "
            "as its label describes it; the authors' code estimates a "
            f"different model there ({facts['table_2_column_2']:.3f}).",
        ]
    )
    mo.vstack(
        [
            mo.md(f"### {_chosen['percent']:,.0%} more visits"),
            mo.md(
                "This is the paper's main estimate. The next two sections "
                "ask how much of it is the tool."
                if _chosen["firm_fe"] and _chosen["stack"]
                else "Switch on both adjustments to get the paper's main estimate."
            ),
            _bars,
            mo.accordion({"The regression table": mo.md(_table)}),
        ]
    )
    return


@app.cell
def _(alt, brackets, mo):
    # Changes in a probability, so shown in percentage points.
    _points = brackets.assign(
        **{column: 100 * brackets[column] for column in ("coef", "ci_low", "ci_high")}
    )
    _base = alt.Chart(_points).encode(
        y=alt.Y("bracket:N", sort=None, title="Visits in a week"),
    )
    _chart = (
        _base.mark_rule(strokeWidth=2, color="#888").encode(
            x=alt.X(
                "ci_low:Q",
                title=["Change in the chance of such a week", "(percentage points)"],
                axis=alt.Axis(format="+.1f"),
            ),
            x2="ci_high:Q",
        )
        + _base.mark_point(filled=True, size=70, color="#d6604d").encode(
            x="coef:Q",
            tooltip=[
                alt.Tooltip("bracket:N", title="Visits"),
                alt.Tooltip("coef:Q", title="Percentage points", format="+.1f"),
            ],
        )
        + alt.Chart().mark_rule(color="#999", strokeDash=[4, 4]).encode(x=alt.datum(0))
    ).properties(
        width="container",
        height=220,
        description=(
            "Dot chart by weekly visits: testing weeks are more often weeks "
            "with no visits or with 5,000 or more, and less often in between."
        ),
    )
    mo.vstack(
        [
            mo.md(
                """
                ## What does testing change? More flops and more hits

                **Weeks with A/B testing are more often weeks with no visits
                at all, and more often weeks with 5,000 visits or more.**

                The middle thins out. The paper's reading: testing shows a
                start-up faster whether an idea works, so good ideas get scaled
                and bad ones get dropped.
                """
            ),
            _chart,
        ]
    )
    return


@app.cell
def _(mo, part):
    to_testing = mo.ui.radio(
        options={"test more often": 1, "test less often": -1},
        value="test more often",
        inline=True,
        label="Start-ups on a good stretch",
    )
    to_visits = mo.ui.radio(
        options={"more visits": 1, "fewer visits": -1},
        value="more visits",
        inline=True,
        label="A good stretch brings",
    )
    mo.vstack(
        [
            part(2, "Why the true effect is probably smaller"),
            mo.md(
                """
                ## Why a hidden factor inflates the estimate

                **When one thing drives both testing and visits, the comparison
                credits the tool with it.**

                Comparing a start-up with itself removes what never changes
                about it. What remains is anything that changes over time, such
                as momentum: a good stretch with more traffic, more money and
                more ideas to try. The data does not record it, but the
                direction of its effect follows from two arrows. Set them and
                see.
                """
            ),
            mo.hstack([to_testing, to_visits], justify="start", gap=2, wrap=True),
        ]
    )
    return to_testing, to_visits


@app.cell
def _(alt, mo, omitted, pd, to_testing, to_visits):
    _red, _blue = "#b2182b", "#2166ac"

    def _badge(x, y, sign):
        color = _red if sign > 0 else _blue
        symbol = "+" if sign > 0 else "\N{MINUS SIGN}"
        return (
            f'<circle cx="{x}" cy="{y}" r="15" fill="{color}"/>'
            f'<text x="{x}" y="{y + 6}" text-anchor="middle" font-size="20" '
            f'font-weight="bold" fill="#fff">{symbol}</text>'
        )

    def _node(x, y, width, label, hidden=False):
        dash = ' stroke-dasharray="6 4"' if hidden else ""
        return (
            f'<rect x="{x - width / 2}" y="{y - 22}" width="{width}" height="44" '
            f'rx="8" fill="none" stroke="#888" stroke-width="2"{dash}/>'
            f'<text x="{x}" y="{y + 6}" text-anchor="middle" font-size="16" '
            f'fill="currentColor">{label}</text>'
        )

    _arrow = 'stroke="#888" stroke-width="2.5" marker-end="url(#dag-head)"'
    _diagram = mo.Html(
        f"""
        <svg viewBox="0 0 560 250" role="img" style="width:100%;max-width:560px"
             aria-label="Diagram: momentum, unseen, points to A/B testing and to
             website visits; A/B testing points to visits.">
          <defs>
            <marker id="dag-head" viewBox="0 0 10 10" refX="9" refY="5"
                    markerWidth="7" markerHeight="7" orient="auto-start-reverse">
              <path d="M0,0 L10,5 L0,10 z" fill="#888"/>
            </marker>
          </defs>
          {_node(280, 40, 230, "Momentum (unseen)", hidden=True)}
          {_node(110, 205, 190, "A/B testing tool")}
          {_node(450, 205, 190, "Website visits")}
          <line x1="225" y1="64" x2="135" y2="179" {_arrow}/>
          <line x1="335" y1="64" x2="425" y2="179" {_arrow}/>
          <line x1="207" y1="205" x2="351" y2="205" {_arrow}/>
          <text x="280" y="236" text-anchor="middle" font-size="13"
                fill="#888">the effect we want</text>
          {_badge(165, 120, to_testing.value)}
          {_badge(395, 120, to_visits.value)}
        </svg>
        """
    )
    _product = to_testing.value * to_visits.value
    _signs = " \N{MULTIPLICATION SIGN} ".join(
        "(+)" if sign > 0 else "(\N{MINUS SIGN})"
        for sign in (to_visits.value, to_testing.value)
    )
    if _product > 0:
        _reading = (
            "Both arrows point the same way, so the bias is positive: "
            "start-ups take up the tool when visits move up anyway, and the "
            "comparison **overstates** what the tool does."
        )
    else:
        _reading = (
            "The arrows point opposite ways, so the bias is negative: "
            "start-ups take up the tool when visits move down anyway, and the "
            "comparison **understates** what the tool does."
        )

    _ovb = omitted.set_index("part")["coef"]
    _short, _long = _ovb["without the stack"], _ovb["with the stack"]
    _carried = _ovb["gamma"] * _ovb["delta"]
    _parts = pd.DataFrame(
        {
            "row": [
                "The estimate",
                "Split by the formula",
                "Split by the formula",
            ],
            "part": [
                "Without the technology control",
                "The testing tool itself",
                "Other technology that comes along",
            ],
            "coef": [_short, _long, _carried],
            "order": [0, 0, 1],
        }
    )
    _chart = (
        alt.Chart(_parts)
        .mark_bar()
        .encode(
            x=alt.X("coef:Q", title="Regression estimate (log scale)", stack="zero"),
            y=alt.Y("row:N", sort=None, title=None),
            color=alt.Color(
                "part:N",
                scale=alt.Scale(
                    domain=[
                        "Without the technology control",
                        "The testing tool itself",
                        "Other technology that comes along",
                    ],
                    range=["#9e9e9e", _red, "#f4a582"],
                ),
                legend=alt.Legend(title=None, orient="bottom", columns=1),
            ),
            order=alt.Order("order:Q"),
            tooltip=[
                alt.Tooltip("part:N", title="Part"),
                alt.Tooltip("coef:Q", title="Estimate", format=".3f"),
            ],
        )
        .properties(
            width="container",
            height=110,
            description=(
                "Bar chart: the estimate without the technology control, and "
                "the same estimate split into the tool itself and the other "
                "technology that comes along, which is the larger part."
            ),
        )
    )
    mo.vstack(
        [
            _diagram,
            mo.md(
                f"""
                **Bias = (momentum on visits) \N{MULTIPLICATION SIGN} (momentum
                on testing) = {_signs}.** {_reading} Momentum most plausibly
                raises both, which is what the next two sections test.
                """
            ),
            mo.accordion(
                {
                    "Check the arithmetic on a factor the data does record": (
                        mo.vstack(
                            [
                                mo.md(
                                    f"""
                                    The rest of a start-up's website
                                    technology is in the data. Start-ups add a
                                    testing tool together with other tools, and
                                    more tools go with more visits. Leave that
                                    out, and the formula says how much of the
                                    estimate it carries: {_ovb["gamma"]:.3f}
                                    \N{MULTIPLICATION SIGN}
                                    {_ovb["delta"]:.3f} = {_carried:.3f}, or
                                    **{_carried / _short:.0%} of it**.
                                    """
                                ),
                                _chart,
                            ]
                        )
                    )
                }
            ),
        ]
    )
    return


@app.cell
def _(mo):
    switchers = mo.ui.radio(
        options={
            "All start-ups that switch, as in the paper": "all",
            "Only start-ups that start testing": "adopters",
            "Only start-ups that stop testing": "stoppers",
        },
        value="All start-ups that switch, as in the paper",
        label="Show",
    )
    mo.vstack(
        [
            mo.md(
                """
                ## Were testers already on the way up?

                **It looks like it: visits already climb in the year before
                the switch.**

                We follow start-ups month by month around the moment they
                switch, from no tool to a tool (or, for those that stop, the
                other way round). If the tool causes the growth, the line
                should stay flat on the left, without the tool, and rise only
                on the right.
                """
            ),
            switchers,
        ]
    )
    return (switchers,)


@app.cell
def _(alt, events, mo, pd, switchers):
    import math as _math

    _frame = events[events["group"] == switchers.value]
    _year_before = _frame.loc[_frame["month"] == -12, "coef"].iloc[0]
    _year_after = _frame.loc[_frame["month"] == 12, "coef"].iloc[0]

    def _signed(value, spec):
        return format(value, spec).replace("-", "\N{MINUS SIGN}")

    if switchers.value == "stoppers":
        _without = "A year after they stopped testing,"
        _reference = "the first month without the tool"
        _with = "before they stopped"
    else:
        _without = "A year before the switch,"
        _reference = "the last month before the switch"
        _with = "after it"

    _x = alt.X(
        "month:Q",
        title="Months from the switch",
        scale=alt.Scale(domain=[-18, 18], nice=False),
    )
    _y_scale = alt.Scale(domain=[-0.4, 0.5])
    _percent = _frame.assign(
        **{
            column: _frame[column].map(_math.expm1)
            for column in ("coef", "ci_low", "ci_high")
        }
    )
    _base = alt.Chart(_percent).encode(x=_x)
    _chart = (
        _base.mark_area(opacity=0.25, color="#2166ac").encode(
            y=alt.Y(
                "ci_low:Q",
                title="Visits against the month before the switch",
                axis=alt.Axis(format="%"),
                scale=_y_scale,
            ),
            y2="ci_high:Q",
        )
        + _base.mark_line(color="#2166ac", point=True).encode(
            y=alt.Y("coef:Q", scale=_y_scale),
            tooltip=[
                alt.Tooltip("month:Q", title="Month"),
                alt.Tooltip("coef:Q", title="Visits vs. month before", format="+.0%"),
                alt.Tooltip("ci_low:Q", title="Likely range from", format="+.0%"),
                alt.Tooltip("ci_high:Q", title="to", format="+.0%"),
            ],
        )
        + alt.Chart().mark_rule(color="#999", strokeDash=[4, 4]).encode(y=alt.datum(0))
        + alt.Chart().mark_rule(color="#b2182b").encode(x=alt.datum(-0.5))
        + alt.Chart(pd.DataFrame({"month": [-0.5], "label": ["no tool"]}))
        .mark_text(align="right", dx=-8, color="#888", fontWeight="bold")
        .encode(x="month:Q", y=alt.value(10), text="label:N")
        + alt.Chart(pd.DataFrame({"month": [-0.5], "label": ["tool running"]}))
        .mark_text(align="left", dx=8, color="#b2182b", fontWeight="bold")
        .encode(x="month:Q", y=alt.value(10), text="label:N")
    ).properties(
        width="container",
        height=280,
        description=(
            "Line chart with a shaded likely range: visits by month "
            "around the switch to or from a testing tool."
        ),
    )
    _verdicts = {
        "all": (
            "The line already climbs in the months without a tool, before "
            "the switch. Both groups contribute: adopters rise a little "
            "before they adopt, stoppers fall after they stop. Pick a group "
            "above to see each on its own."
        ),
        "adopters": (
            "Start-ups that adopt a tool show a small rise beforehand and "
            "hardly any gain afterwards."
        ),
        "stoppers": (
            "For start-ups that stop, the months *without* a tool are the "
            "months after they cancelled it, and they are clearly worse. One "
            "reading: start-ups in decline cut costs, and a testing "
            "subscription is an easy one to cut. The authors point out that "
            "many stopped when Optimizely ended its free plan, which has "
            "nothing to do with decline; but the slide continues long after "
            "the switch."
        ),
    }
    mo.vstack(
        [
            _chart,
            mo.md(
                f"""
                {_frame["firms"].iloc[0]:,} start-ups. {_without} visits were
                {_signed(_math.expm1(_year_before), "+.0%")} against
                {_reference}, a year {_with}
                {_signed(_math.expm1(_year_after), "+.0%")}.
                {_verdicts[switchers.value]}
                """
            ),
            mo.accordion(
                {
                    "How this chart differs from the paper's": mo.md(
                        """
                        The paper's own version of this chart stays flat
                        before the switch. Ours, built from the authors' code
                        and data, does not, and we could not find out why.
                        """
                    )
                }
            ),
        ]
    )
    return


@app.cell
def _(alt, checks, leads, mo):
    import math as _math

    _lead = leads.query("column == 2 and variable == 'lead26'").iloc[0]
    # Intervals in percent, like the points: exp(coef) - 1 at both ends. Two
    # samples: every week, and the weeks whose future half year is observed.
    _short = {
        ("the paper's comparison", "all"): "The paper, all weeks",
        ("each start-up on its own growth path", "all"): "Own growth path, all weeks",
        ("the paper's comparison", "lead"): "The paper, known future",
        ("testing in half a year held fixed", "lead"): "Future testing fixed",
    }
    _checks = checks.assign(
        check=[
            _short[(check, sample)]
            for check, sample in zip(checks["check"], checks["sample"], strict=True)
        ],
        pct_low=checks["ci_low"].map(_math.expm1),
        pct_high=checks["ci_high"].map(_math.expm1),
    )
    _same = checks.query("sample == 'lead'")
    _before = _same["percent"].iloc[0]
    _after = _same["percent"].iloc[1]
    _chart = (
        alt.Chart(_checks)
        .mark_rule(strokeWidth=3, color="#888")
        .encode(
            x=alt.X(
                "pct_low:Q",
                title="More visits while testing",
                axis=alt.Axis(format="%"),
            ),
            x2="pct_high:Q",
            y=alt.Y("check:N", sort=None, title=None, axis=alt.Axis(labelLimit=180)),
        )
        + alt.Chart(_checks)
        .mark_point(filled=True, size=90, color="#b2182b")
        .encode(
            x="percent:Q",
            y=alt.Y("check:N", sort=None),
            tooltip=[
                alt.Tooltip("check:N", title="Comparison"),
                alt.Tooltip("percent:Q", title="More visits", format="+.1%"),
            ],
        )
        + alt.Chart().mark_rule(color="#999", strokeDash=[4, 4]).encode(x=alt.datum(0))
    ).properties(
        width="container",
        height=190,
        description=(
            "Dot chart: the paper's estimate and the two checks, each with its "
            "likely range. Both checks give a much smaller effect."
        ),
    )
    _names = {
        "using_ab_only": "Testing this week",
        "lead26": "Testing in 26 weeks",
        "lead52": "Testing in 52 weeks",
    }
    _columns = ["1", "2", "3"]

    def _cell(column, variable):
        match = leads[
            (leads["column"] == int(column)) & (leads["variable"] == variable)
        ]
        if match.empty:
            return ""
        row = match.iloc[0]
        return f"{row.coef:.3f} ({row.std_err:.3f})"

    _n_obs = leads.groupby("column")["n_obs"].first()
    _table = "\n".join(
        [
            "| | (1) | (2) | (3) |",
            "| --- | --: | --: | --: |",
            *(
                f"| {label} | " + " | ".join(_cell(c, v) for c in _columns) + " |"
                for v, label in _names.items()
            ),
            "| Start-up weeks | "
            + " | ".join(f"{_n_obs[int(c)]:,.0f}" for c in _columns)
            + " |",
            "",
            "The paper's comparison (each start-up with itself, same calendar "
            "week, website technology held fixed), with future testing added. "
            "Estimates on a logarithmic scale, standard errors in "
            "parentheses. "
            "Column 1 repeats the paper's estimate on the weeks for which the "
            "future is observed, the *known future* rows of the chart: the last "
            "half year of the data has no future to look at.",
        ]
    )
    mo.vstack(
        [
            mo.md(
                f"""
                ## A tool cannot work before it is installed

                **Yet start-ups that will only test in half a year already
                have {_lead["percent"]:.0%} more visits today.**

                If the tool were the only thing that changes, testing in the
                future should tell us nothing about visits now. Once we hold it
                fixed, the estimate for the tool itself falls from
                {_before:.0%} to {_after:.0%} on the same weeks. Most likely,
                testing follows momentum, and part of the paper's estimate is
                that momentum.
                """
            ),
            _chart,
            mo.accordion(
                {
                    "Could something else explain this?": mo.md(
                        """
                        Two other stories give the same pattern: the tool is
                        recorded a little late, so future use stands in for
                        use today, or a start-up reworks its website before
                        the tool goes in. Neither explains why visits already
                        rise a year before the switch, as the chart above
                        shows.
                        """
                    ),
                    "The regression table": mo.md(_table),
                }
            ),
        ]
    )
    return


@app.cell
def _(checks, comparisons, mo):
    _naive = comparisons.query("not firm_fe and not stack").iloc[0]
    _firm = comparisons.query("firm_fe and not stack").iloc[0]
    _main = comparisons.query("firm_fe and stack").iloc[0]
    _growth = checks.iloc[1]
    _same_weeks = checks.iloc[2]
    _future = checks.iloc[3]
    _steps = [
        ("Testers against all other start-ups", "Nothing", _naive),
        (
            "Each start-up against itself",
            "Lasting differences between start-ups",
            _firm,
        ),
        (
            "... with its other website technology held fixed "
            "(**the paper's estimate**)",
            "Other tools added along with the testing tool",
            _main,
        ),
        (
            "... and against its own growth path",
            "Steady growth that was there anyway",
            _growth,
        ),
        (
            "... or with testing in half a year held fixed",
            "Momentum before the tool arrives",
            _future,
        ),
    ]
    _table = "\n".join(
        [
            "| Comparison | What it takes out | More visits while testing |",
            "| :-- | :-- | --: |",
            *(
                f"| {name} | {removes} | {row['percent']:+,.0%} |"
                for name, removes, row in _steps
            ),
        ]
    )
    _numbers = "\n".join(
        [
            "| Comparison | Estimate | Standard error |",
            "| :-- | --: | --: |",
            *(
                f"| {name.replace('**', '')} | {row['coef']:.3f} "
                f"| ({row['std_err']:.3f}) |"
                for name, _removes, row in _steps
            ),
            "",
            "Regression coefficients on a logarithmic scale; the table above "
            "turns them into percentages. Every comparison is between "
            "start-ups in the same calendar week, and the standard errors "
            "allow the weeks of one start-up to be related.",
        ]
    )
    mo.vstack(
        [
            mo.md(
                f"""
                ## The bottom line: what is left of the {_main["percent"]:.0%}?

                **Each step towards a fairer comparison shrinks the effect,
                from {_naive["percent"]:,.0%} down to about
                {_future["percent"]:.0%}.**
                """
            ),
            mo.md(_table),
            mo.md(
                f"""
                The last row can only use weeks whose following half year is in
                the data; on those weeks the paper's comparison gives
                {_same_weeks["percent"]:.0%}. Neither of the last two rows is
                proof, but both point the same way: read the paper's
                {_main["percent"]:.0%} as the most the tool could do.
                """
            ),
            mo.accordion({"The regression numbers behind this table": mo.md(_numbers)}),
        ]
    )
    return


@app.cell
def _(mo, part):
    comparison = mo.ui.radio(
        options={
            "Testers against everyone": "across",
            "Each start-up against itself, as in the paper": "itself",
            "Each start-up on its own growth path": "growth",
        },
        value="Each start-up against itself, as in the paper",
        label="Compare",
    )
    hold_stack = mo.ui.switch(
        value=True, label="Hold the rest of its website technology fixed"
    )
    hold_lead = mo.ui.switch(value=False, label="Hold testing in half a year fixed")
    only_switchers = mo.ui.switch(
        value=False, label="Only start-ups that switch at some point"
    )
    mo.vstack(
        [
            part(3, "Try it yourself"),
            mo.md(
                """
                ## Build your own estimate

                **The answer depends on the comparison. Choose yours and see
                where it lands among all 24 we ran.**

                Every estimate rests on choices: whom to compare with whom, and
                what to hold fixed.
                """
            ),
            comparison,
            mo.hstack(
                [hold_stack, hold_lead, only_switchers],
                justify="start",
                gap=2,
                wrap=True,
            ),
        ]
    )
    return comparison, hold_lead, hold_stack, only_switchers


@app.cell
def _(
    alt,
    comparison,
    hold_lead,
    hold_stack,
    mo,
    only_switchers,
    specifications,
):
    import math as _math

    _names = {
        "across": "testers against everyone",
        "itself": "each start-up against itself",
        "growth": "each start-up on its own growth path",
    }

    def _describe(row):
        parts = [_names[row.comparison]]
        if row.stack:
            parts.append("technology fixed")
        if row.lead:
            parts.append("future testing fixed")
        if row.switchers:
            parts.append("switchers only")
        return ", ".join(parts).capitalize()

    _frame = (
        specifications.assign(
            choices=lambda frame: [_describe(row) for row in frame.itertuples()],
            pct_low=lambda frame: frame["ci_low"].map(_math.expm1),
            pct_high=lambda frame: frame["ci_high"].map(_math.expm1),
            yours=lambda frame: (
                (frame["comparison"] == comparison.value)
                & (frame["stack"] == hold_stack.value)
                & (frame["lead"] == hold_lead.value)
                & (frame["switchers"] == only_switchers.value)
            ),
            paper=lambda frame: (
                (frame["comparison"] == "itself")
                & frame["stack"]
                & ~frame["lead"]
                & ~frame["switchers"]
            ),
        )
        .sort_values("percent", ignore_index=True)
        .assign(rank=lambda frame: frame.index + 1)
    )
    _frame["marker"] = [
        "Your choice" if yours else "The paper's" if paper else "Other choices"
        for yours, paper in zip(_frame["yours"], _frame["paper"], strict=True)
    ]
    _yours = _frame[_frame["yours"]].iloc[0]
    # The comparisons across start-ups reach +1,800%; drawn to scale they would
    # flatten everything else. The axis stops at +100%, and larger estimates sit
    # on its top edge as triangles; the text names them.
    _top, _bottom = 1.0, -0.4
    _frame["shown"] = _frame["percent"].clip(_bottom, _top)
    _frame["shown_low"] = _frame["pct_low"].clip(_bottom, _top)
    _frame["shown_high"] = _frame["pct_high"].clip(_bottom, _top)
    _frame["shape"] = [
        "triangle-up" if value > _top else "circle" for value in _frame["percent"]
    ]
    _capped = _frame.loc[_frame["percent"] > _top, "percent"]
    _colors = alt.Scale(
        domain=["Your choice", "The paper's", "Other choices"],
        range=["#b2182b", "#2166ac", "#9e9e9e"],
    )
    _legend = alt.Legend(title=None, orient="top")
    _x = alt.X(
        "rank:O",
        title="All 24 estimates, from smallest to largest",
        axis=alt.Axis(labels=False, ticks=False),
    )
    _tooltip = [
        alt.Tooltip("choices:N", title="Choices"),
        alt.Tooltip("percent:Q", title="More visits", format="+,.1%"),
        alt.Tooltip("pct_low:Q", title="Likely range from", format="+,.1%"),
        alt.Tooltip("pct_high:Q", title="to", format="+,.1%"),
    ]
    _chart = (
        alt.Chart(_frame)
        .mark_rule(strokeWidth=2)
        .encode(
            x=_x,
            y=alt.Y(
                "shown_low:Q",
                title="More visits while testing",
                axis=alt.Axis(format="%"),
                scale=alt.Scale(domain=[_bottom, _top], nice=False),
            ),
            y2="shown_high:Q",
            color=alt.Color("marker:N", scale=_colors, legend=_legend),
            tooltip=_tooltip,
        )
        + alt.Chart(_frame)
        .mark_point(filled=True, opacity=1)
        .encode(
            x=_x,
            y=alt.Y("shown:Q"),
            color=alt.Color("marker:N", scale=_colors, legend=_legend),
            shape=alt.Shape("shape:N", scale=None, legend=None),
            size=alt.condition(
                "datum.marker == 'Other choices'", alt.value(45), alt.value(150)
            ),
            tooltip=_tooltip,
        )
        + alt.Chart().mark_rule(color="#999", strokeDash=[4, 4]).encode(y=alt.datum(0))
    ).properties(
        width="container",
        height=300,
        description=(
            "Dot chart of all 24 estimates, sorted; your choice is red, "
            "the paper's blue. Estimates above +100% sit on the top edge."
        ),
    )
    _small = int((_frame["percent"] < _yours["percent"]).sum())

    def _signed(value):
        return format(value, "+.0%").replace("-", "\N{MINUS SIGN}")

    _within = _frame[_frame["comparison"] != "across"]
    _momentum = _within[
        _within["stack"] & ((_within["comparison"] == "growth") | _within["lead"])
    ]
    _paper = _frame[_frame["paper"]].iloc[0]
    _size = abs(_yours["percent"])
    _headline = (
        f"{_size:.0%} more visits"
        if _yours["percent"] >= 0
        else f"{_size:.0%} fewer visits"
    )
    mo.vstack(
        [
            mo.md(f"### {_headline}"),
            mo.md(
                f"""
                {_describe(_yours)}. Likely range {_signed(_yours["pct_low"])}
                to {_signed(_yours["pct_high"])}, from
                {_yours["n_obs"]:,.0f} start-up weeks. {_small} of the other 23
                estimates are smaller.
                """
            ),
            _chart,
            mo.md(
                f"""
                **What to look for.** Once the rest of the website technology
                is held fixed, every choice that takes momentum into account
                (the growth path or future testing) lands between
                {_signed(_momentum["percent"].min())} and
                {_signed(_momentum["percent"].max())}, well below the paper's
                {_signed(_paper["percent"])}. Comparing testers with everyone
                else gives mostly huge numbers: the {len(_capped)} triangles on
                the top edge are estimates above +100%, the largest
                {_capped.max():+,.0%}. Hover over a mark for its details.
                """
            ),
        ]
    )
    return


@app.cell
def _(mo):
    true_effect = mo.ui.slider(
        start=0,
        stop=20,
        step=1,
        value=0,
        label="What the tool really does: more visits, in %",
        show_value=True,
        full_width=True,
    )
    selection = mo.ui.slider(
        start=0,
        stop=0.9,
        step=0.1,
        value=0.6,
        label="How much growing start-ups are drawn to testing",
        show_value=True,
        full_width=True,
    )
    redraw = mo.ui.button(
        value=0, on_click=lambda count: count + 1, label="Draw new start-ups"
    )
    mo.vstack(
        [
            mo.md(
                """
                ## Try it: how momentum fools the comparison

                **A tool that does nothing can still look useful, if growing
                start-ups are the ones that pick it up.**

                Here you are in charge of the truth. Your browser invents 400
                start-ups and follows them for two years, with good and bad
                stretches. You set how much a testing tool really adds, and how
                much start-ups on a good stretch are drawn to it. The page then
                estimates the effect the way the paper does, and the way our
                check does.
                """
            ),
            true_effect,
            selection,
            redraw,
        ]
    )
    return redraw, selection, true_effect


@app.cell
def _(alt, mo, pd, redraw, selection, true_effect):
    import numpy as np

    def _simulate(effect, pull, seed, firms=400, weeks=104):
        rng = np.random.default_rng(seed)
        week = np.arange(weeks)
        # Visits without any tool: a level, a steady trend, and good and bad
        # stretches (a random walk), all on a log scale.
        baseline = (
            rng.normal(0, 1, (firms, 1))
            + rng.normal(0, 0.002, (firms, 1)) * week
            + np.cumsum(rng.normal(0, 0.01, (firms, weeks)), axis=1)
        )
        # Momentum: growth over the last eight weeks, standardised.
        momentum = np.zeros((firms, weeks))
        momentum[:, 8:] = baseline[:, 8:] - baseline[:, :-8]
        momentum = (momentum - momentum[:, 8:].mean()) / momentum[:, 8:].std()
        # A start-up adopts once the pull of its momentum plus chance is high
        # enough, and keeps the tool from then on.
        score = pull * momentum + np.sqrt(1 - pull**2) * rng.normal(
            0, 1, (firms, weeks)
        )
        score[:, :8] = -np.inf
        hit = score > 2.3
        start = np.where(hit.any(axis=1), hit.argmax(axis=1), weeks)
        tool = (week >= start[:, None]).astype(float)
        visits = baseline + np.log1p(effect) * tool + rng.normal(0, 0.1, (firms, weeks))
        return visits, tool, week

    def _slope(outcome, treatment):
        return float((outcome * treatment).sum() / (treatment * treatment).sum())

    def _each_with_itself(outcome, treatment):
        def _within(values):
            return (
                values
                - values.mean(axis=1, keepdims=True)
                - values.mean(axis=0, keepdims=True)
                + values.mean()
            )

        return _slope(_within(outcome), _within(treatment))

    def _own_growth_path(outcome, treatment, week):
        design = np.column_stack([np.ones(len(week)), week - week.mean()])
        projection = design @ np.linalg.pinv(design)

        def _residual(values):
            for _ in range(30):
                values = values - values.mean(axis=0, keepdims=True)
                values = values - values @ projection.T
            return values

        return _slope(_residual(outcome), _residual(treatment))

    _visits, _tool, _week = _simulate(
        true_effect.value / 100, selection.value, seed=2017 + redraw.value
    )
    _results = pd.DataFrame(
        {
            "estimate": [
                "The truth you set",
                "The paper's comparison",
                "Own growth path",
            ],
            "percent": [
                true_effect.value / 100,
                float(np.expm1(_each_with_itself(_visits, _tool))),
                float(np.expm1(_own_growth_path(_visits, _tool, _week))),
            ],
            "kind": ["truth", "estimate", "estimate"],
        }
    )
    # A fixed axis, so that moving a slider moves the bars, not the scale.
    _scale = alt.Scale(domain=[-0.1, 0.5], clamp=True, nice=False)
    _base = alt.Chart(_results).encode(
        y=alt.Y("estimate:N", sort=None, title=None),
        tooltip=[
            alt.Tooltip("estimate:N", title="Estimate"),
            alt.Tooltip("percent:Q", title="More visits", format="+.1%"),
        ],
    )
    _chart = (
        _base.mark_bar().encode(
            x=alt.X(
                "percent:Q",
                title="More visits while testing",
                axis=alt.Axis(format=".0%", values=[-0.1, 0, 0.1, 0.2, 0.3, 0.4, 0.5]),
                scale=_scale,
            ),
            color=alt.Color(
                "kind:N",
                scale=alt.Scale(
                    domain=["truth", "estimate"], range=["#9e9e9e", "#b2182b"]
                ),
                legend=None,
            ),
        )
        + _base.mark_text(align="left", dx=6, color="#9e9e9e").encode(
            x=alt.X("percent:Q", scale=_scale),
            text=alt.Text("percent:Q", format="+.0%"),
        )
    ).properties(
        width="container",
        height=140,
        description=(
            "Bar chart: the true effect you set against the two estimates"
            " from the invented start-ups."
        ),
    )
    _paper = _results["percent"].iloc[1]
    _gap = _paper - true_effect.value / 100

    def _points(value):
        return format(100 * value, "+.0f").replace("-", "\N{MINUS SIGN}")

    _testers = float((_tool[:, -1] > 0).mean())
    if selection.value == 0:
        _reading = (
            "With no pull, start-ups pick up a tool at random moments, and "
            "both comparisons find the truth up to chance."
        )
    else:
        _reading = (
            f"The paper's comparison misses the truth by {_points(_gap)} "
            "percentage points: start-ups adopt during a good stretch, and the "
            "comparison credits the tool with the stretch. Allowing each "
            "start-up its own growth path removes much of that, but not all, "
            "because good stretches come and go rather than following a "
            "straight line."
        )
    mo.vstack(
        [
            _chart,
            mo.md(
                f"""
                {_testers:.0%} of the invented start-ups use a tool by the end.
                {_reading} This is a made-up world, not the paper's data, but
                it is the pattern our checks found there.
                """
            ),
        ]
    )
    return


@app.cell
def _(checks, comparisons, iv, leads, mo, omitted, part):
    _ovb = omitted.set_index("part")["coef"]
    _main = comparisons.query("firm_fe and stack").iloc[0]
    _naive = comparisons.query("not firm_fe and not stack").iloc[0]
    _firm = comparisons.query("firm_fe and not stack").iloc[0]
    _lead = leads.query("column == 2 and variable == 'lead26'").iloc[0]
    _current = leads.query("column == 2 and variable == 'using_ab_only'").iloc[0]
    _growth = checks.iloc[1]
    _questions = [
        (
            f"""
            **Question 1 [8 points].** Without start-up fixed effects, the
            coefficient on A/B testing is {_naive["coef"]:.3f}: testers have
            about {_naive["percent"] + 1:.0f} times as many visits. With them,
            it falls to {_firm["coef"]:.3f}.

            (a) [3 points] Use the omitted variable bias formula to explain
            the direction of the bias in the first regression. Name one
            omitted variable and the signs it implies.

            (b) [2 points] With start-up fixed effects, adding the control
            for the rest of the website technology lowers the coefficient
            from {_ovb["without the stack"]:.3f} to {_ovb["with the stack"]:.3f}.
            In the longer regression the technology control has a coefficient
            of {_ovb["gamma"]:.3f}; regressing the control on A/B testing, with
            the same fixed effects, gives a slope of {_ovb["delta"]:.3f}. Show
            that these numbers account for the drop, up to rounding.

            (c) [1 point] True, False or Uncertain, with a brief explanation:
            *"Start-up fixed effects remove all omitted variable bias, so the
            remaining {_main["coef"]:.3f} in the paper's main specification is
            causal."*

            (d) [2 points] A friend who knows some econometrics says: *"You
            should estimate this by random effects instead. It uses the
            variation across start-ups too, so it is more efficient."* Do you
            agree? Name the assumption random effects adds and say whether the
            numbers above support it.
            """,
            rf"""
            (a) If the true model contains a start-up characteristic $w_i$
            that we leave out, $E(\hat\beta) = \beta + \gamma\,\delta$, where
            $\gamma$ is the effect of $w_i$ on visits and $\delta$ the slope of
            $w_i$ on A/B testing. Take the quality of the founding team: better
            teams attract more visits ($\gamma > 0$) and are more likely to run
            A/B tests ($\delta > 0$), so the bias is upwards. Fixed effects
            absorb every characteristic that does not change over time, which
            is why the estimate falls once they enter.

            (b) The formula holds exactly in the sample when both regressions
            have the same fixed effects: $\hat\beta_{{\text{{short}}}} =
            \hat\beta_{{\text{{long}}}} + \hat\gamma\,\hat\delta$, here
            ${_ovb["with the stack"]:.3f} + {_ovb["gamma"]:.3f} \times
            {_ovb["delta"]:.3f} = {_ovb["with the stack"]:.3f} +
            {_ovb["gamma"] * _ovb["delta"]:.3f} \approx
            {_ovb["with the stack"] + _ovb["gamma"] * _ovb["delta"]:.3f}$,
            the coefficient without the control.
            Start-ups add a testing tool together with other tools
            ($\hat\delta > 0$), and more tools go with more visits
            ($\hat\gamma > 0$), so leaving the control out inflates the
            estimate.

            (c) False. Fixed effects remove only what is constant within a
            start-up. Anything that changes over time and moves both tool use
            and visits, a funding round, a new marketing hire, a product
            launch, still biases the estimate.

            (d) Disagree. Random effects is more efficient only if its extra
            assumption holds: the start-up effect $\alpha_i$ is uncorrelated
            with the regressors, here with A/B testing in every week. The
            numbers reject that. Absorbing $\alpha_i$ moves the coefficient
            from {_naive["coef"]:.3f} to {_firm["coef"]:.3f}, so $\alpha_i$ is
            strongly correlated with testing, and random effects, which leans
            on the variation across start-ups, would be biased towards the
            pooled estimate. A Hausman test compares the two estimators
            formally. An efficient estimate of the wrong number is no gain.
            Whichever estimator, the standard errors must allow the errors of
            one start-up to be correlated over time, as the clustered ones on
            this page do.
            """,
        ),
        (
            rf"""
            **Question 2 [8 points].** The paper's main specification is
            $\log(\text{{visits}}_{{it}} + 1) = \beta\,AB_{{it}} + \theta\,
            \text{{stack}}_{{it}} + \alpha_i + \lambda_t + \varepsilon_{{it}}.$

            (a) [3 points] State the assumption on $\varepsilon_{{it}}$ under
            which the fixed effects estimator of $\beta$ is unbiased, and
            explain in words why it involves A/B testing in *all* weeks, not
            only in week $t$.

            (b) [3 points] We add $AB_{{i,t+26}}$, tool use half a year later,
            to the regression. Its coefficient is {_lead["coef"]:.3f}
            (standard error {_lead["std_err"]:.3f}), and the coefficient on
            $AB_{{it}}$ falls to {_current["coef"]:.3f}. What do you conclude
            about the assumption in (a)? Give an economic story that produces
            this pattern, and the direction of the bias it implies for
            $\hat\beta$.

            (c) [2 points] Adding a linear trend per start-up lowers the
            estimate to {_growth["coef"]:.3f}. Which kind of omitted variable
            does this absorb, and which kind would still be left?
            """,
            rf"""
            (a) Strict exogeneity: $E(\varepsilon_{{it}} \mid AB_{{i1}}, \dots,
            AB_{{iT}}, \text{{stack}}_{{i1}}, \dots, \alpha_i) = 0$ for every
            $t$. The within transformation subtracts the start-up's average
            over all weeks, so the transformed error of week $t$ contains the
            errors of every week. If a shock today changes tool use later, the
            transformed regressor and error are correlated.

            (b) Under strict exogeneity, future tool use is unrelated to
            today's error and its coefficient should be zero. A t statistic of
            about {_lead["coef"] / _lead["std_err"]:.0f} rejects that clearly.
            One story: a start-up on the rise gets more visits today and, with
            more traffic and money, subscribes to a testing tool a few months
            later; a start-up in decline loses visits and cancels its
            subscription. Tool use follows momentum (feedback from visits to
            treatment), which biases $\hat\beta$ upwards. Two other stories
            also give a positive lead: tool use recorded with a delay, so
            future use proxies for use today, or a website reworked before the
            tool goes in. Neither explains the rise in visits a year before
            adoption in the event study, so momentum is the likeliest reading,
            and we take the paper's estimate as an upper bound.

            (c) A trend per start-up absorbs differences in steady growth
            rates, for example that well-funded start-ups grow faster every
            week. It does not absorb shocks that come at a particular moment,
            such as a funding round that brings both a growth team and an A/B
            tool, nor reverse causality from visits to adoption.
            """,
        ),
        (
            f"""
            **Question 3 [10 points].** The paper also instruments the use of
            Google's A/B tool, Optimize, launched free in March 2017, with
            whether a start-up already used Google Tag Manager before the
            launch, after versus before the launch.

            (a) [3 points] State the two conditions the instrument must
            satisfy here. Which one can you test, and how?

            (b) [3 points] Give one reason the exclusion restriction might
            fail, and the direction of the bias it would cause.

            (c) [4 points] Our replication of this IV gives
            {iv.loc["2SLS", "coef"]:.2f}, with a first-stage F statistic of
            {iv.loc["first stage", "t_squared"]:.0f}, against
            {_main["coef"]:.3f} with fixed effects. Is the instrument weak?
            Offer two explanations for the gap, and say which estimate you
            would report to a start-up founder.
            """,
            rf"""
            (a) Relevance: start-ups that already used Tag Manager adopt
            Optimize more often after the launch. It is testable in the first
            stage, with an F statistic well above the usual threshold of 10
            (though below the stricter cut-off of about 104 that Lee et al.,
            2022, propose for a valid 5% t test). Exogeneity (exclusion):
            after the launch, prior Tag Manager use affects visits only through
            Optimize; without Optimize, Tag Manager users and other start-ups
            would have had parallel visits after March 2017. It cannot be
            tested.

            (b) Tag Manager users are start-ups that invest in Google's
            marketing tools. If they also took up other Google products after
            2017, such as advertising or analytics features, or if Google
            changed something that favours its own customers, the instrument
            moves visits directly. Those changes raise visits, so the IV
            estimate would be biased upwards.

            (c) With F of about {iv.loc["first stage", "t_squared"]:.0f}
            the instrument is not weak by the rule of thumb, even though the
            first stage itself is tiny: Tag Manager users become only about
            {100 * iv.loc["first stage", "coef"]:.0f} percentage points more
            likely to use Optimize. The two estimates also measure different
            things: the IV treatment is Google Optimize only, not any testing
            tool, on a different, smaller sample of start-ups. Beyond that,
            two explanations for the gap. First, IV estimates a local average
            treatment effect, the effect for start-ups that
            adopt *because* Optimize became free and easy, which need not be
            the average effect. Second, the exclusion restriction may fail as
            in (b), and a small first stage blows up any direct effect of the
            instrument on visits. Measurement error in the A/B indicator would
            push the fixed effects estimate towards zero and so explain some
            gap, but with a binary treatment misclassification biases IV
            upwards as well, and no plausible error turns
            {_main["percent"]:.0%} into a many-fold increase. For a founder,
            the fixed effects estimate, read as the most the tool could do, is
            the more useful guide.
            """,
        ),
    ]
    mo.vstack(
        [
            part(4, "Test yourself"),
            mo.md(
                """
                ## Three exam questions

                Three questions in the style of the Empirical Methods exam at
                the University of Zurich, from easier to harder. Each one
                questions an assumption the paper relies on. Try them first,
                then open an answer.
                """
            ),
            *[
                mo.vstack(
                    [mo.md(question), mo.accordion({"Show an answer": mo.md(answer)})]
                )
                for question, answer in _questions
            ],
        ]
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ---

    **About this page.** Made by Björn Brauer, Xaver Frey and Noé Helmus
    for Empirical Methods at the University of Zurich, autumn 2026. The code,
    the replication of every table and this website are on
    [GitHub](https://github.com/btwbrauer/ab-testing-startups).

    **Sources.** Koning, R., Hasan, S., and Chatterji, A. (2022).
    Experimentation and start-up performance: Evidence from A/B testing.
    *Management Science* 68(9), 6434-6453,
    [doi:10.1287/mnsc.2021.4209](https://doi.org/10.1287/mnsc.2021.4209).
    The data is the authors' replication package; website visits come from
    SimilarWeb and the technology data from BuiltWith. Every number on this
    page is computed from the authors' data by the code in the repository;
    nothing is typed in by hand.
    """)
    return


if __name__ == "__main__":
    app.run()
