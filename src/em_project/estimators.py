"""Typed wrappers around the estimators the course uses.

statsmodels and pyfixest ship no usable type information, so every result they
return is opaque to a strict type checker and every attribute access on it would
silently be untyped. Rather than scatter escapes across the notebooks, the
untyped surface is crossed only here, where a model is built and fitted, against
protocols that spell out the attributes we rely on. Everything above this module
is fully typed.

The formula strings are R formulas (``"y ~ x + z"``), which is what makes
R code translate almost mechanically. Fixed effects go after a bar
(``"y ~ x | firm + week"``), as in R's ``fixest``, and are absorbed rather than
estimated, as Stata's ``reghdfe`` does.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, Literal, Protocol, cast

import numpy as np
import numpy.typing as npt
import pandas as pd
import pyfixest as pf
import statsmodels.formula.api as smf

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

__all__ = ["Estimate", "Fit", "SeType", "feols", "fepois", "ols"]

SeType = Literal["nonrobust", "HC0", "HC1", "HC2", "HC3", "cluster"]
"""Covariance estimator. ``HC1`` matches Stata's ``robust`` and is the default."""


class _RegressionResults(Protocol):
    """The part of a statsmodels results object this module reads."""

    @property
    def params(self) -> pd.Series[float]: ...
    @property
    def bse(self) -> pd.Series[float]: ...
    @property
    def tvalues(self) -> pd.Series[float]: ...
    @property
    def pvalues(self) -> pd.Series[float]: ...
    @property
    def nobs(self) -> float: ...
    @property
    def rsquared(self) -> float: ...
    def conf_int(self, alpha: float = ...) -> pd.DataFrame: ...


class _Model(Protocol):
    """The part of a statsmodels model object this module reads."""

    def fit(self, **kwargs: object) -> _RegressionResults: ...


class _FixestResults(Protocol):
    """The part of a pyfixest results object this module reads.

    pyfixest exposes the sample size and the R-squared only as underscore
    attributes, which is the one reason they appear here.
    """

    _N: int
    _r2: float

    def coef(self) -> pd.Series[float]: ...
    def se(self) -> pd.Series[float]: ...
    def tstat(self) -> pd.Series[float]: ...
    def pvalue(self) -> pd.Series[float]: ...
    def confint(self, alpha: float = ...) -> pd.DataFrame: ...


class _PoissonResults(_FixestResults, Protocol):
    """A pyfixest Poisson fit: no R-squared, but a pseudo R-squared and a flag."""

    _pseudo_r2: float
    _convergence: bool


# The boundary crossings. `smf.ols`, `pf.feols` and `pf.fepois` are untyped;
# naming their signatures here keeps the Unknown out of the functions below.
_ols_model: Final[Callable[..., _Model]] = cast("Callable[..., _Model]", smf.ols)
_feols_model: Final[Callable[..., _FixestResults]] = cast(
    "Callable[..., _FixestResults]", pf.feols
)
_fepois_model: Final[Callable[..., _PoissonResults]] = cast(
    "Callable[..., _PoissonResults]", pf.fepois
)


@dataclass(frozen=True, slots=True)
class Estimate:
    """One coefficient with the inference a replication reports for it."""

    term: str
    coef: float
    std_err: float
    t_stat: float
    p_value: float
    ci_low: float
    ci_high: float

    @property
    def stars(self) -> str:
        """Significance markers at the 10, 5 and 1 percent levels.

        Returns
        -------
        str
            ``"***"``, ``"**"``, ``"*"`` or the empty string.
        """
        if self.p_value < 0.01:
            return "***"
        if self.p_value < 0.05:
            return "**"
        if self.p_value < 0.10:
            return "*"
        return ""

    def __str__(self) -> str:
        """Render as ``coef (se)`` with significance markers."""
        return f"{self.coef:.4f}{self.stars} ({self.std_err:.4f})"


@dataclass(frozen=True, slots=True)
class Fit:
    """A fitted linear model, reduced to what gets written down."""

    formula: str
    estimates: tuple[Estimate, ...]
    n_obs: int
    r_squared: float
    se_label: str

    def __getitem__(self, term: str) -> Estimate:
        """Return the estimate for ``term``.

        Parameters
        ----------
        term
            Coefficient name as it appears in the formula, for example
            ``"Intercept"`` or ``"educ"``.

        Returns
        -------
        Estimate
            The matching estimate.

        Raises
        ------
        KeyError
            No coefficient of that name was estimated.
        """
        for estimate in self.estimates:
            if estimate.term == term:
                return estimate
        known = ", ".join(e.term for e in self.estimates)
        msg = f"No coefficient {term!r}. Estimated terms: {known}."
        raise KeyError(msg)

    def __iter__(self) -> Iterator[Estimate]:
        """Iterate over the estimates in formula order."""
        return iter(self.estimates)

    def to_frame(self) -> pd.DataFrame:
        """Return the estimates as a tidy frame, one row per coefficient.

        Returns
        -------
        pandas.DataFrame
            Columns ``term``, ``coef``, ``std_err``, ``t_stat``, ``p_value``,
            ``ci_low`` and ``ci_high``.
        """
        return pd.DataFrame(
            {
                "term": [e.term for e in self.estimates],
                "coef": [e.coef for e in self.estimates],
                "std_err": [e.std_err for e in self.estimates],
                "t_stat": [e.t_stat for e in self.estimates],
                "p_value": [e.p_value for e in self.estimates],
                "ci_low": [e.ci_low for e in self.estimates],
                "ci_high": [e.ci_high for e in self.estimates],
            }
        )


def _by_term(series: pd.Series[float]) -> dict[str, float]:
    """Convert a series indexed by coefficient name into a plain mapping.

    Parameters
    ----------
    series
        One of the results series statsmodels indexes by coefficient name.

    Returns
    -------
    dict of str to float
        The same values under string keys.

    Notes
    -----
    pandas indexes are ``Hashable``, not ``str``, so reading a value straight
    off one lands back in untyped territory. Converting each series once, here,
    is what keeps the rest of the module typed.
    """
    return {str(name): float(value) for name, value in series.items()}


def ols(
    formula: str,
    data: pd.DataFrame,
    *,
    se: SeType = "HC1",
    cluster: str | None = None,
    alpha: float = 0.05,
) -> Fit:
    """Estimate a linear model by ordinary least squares.

    Parameters
    ----------
    formula
        R-style formula, for example ``"lwage ~ educ + exper"``.
    data
        Frame holding every variable named in the formula.
    se
        Covariance estimator. Defaults to ``"HC1"``, which is what Stata reports
        under ``robust`` and what the lecture examples use.
    cluster
        Column to cluster standard errors on. Setting it implies
        ``se="cluster"``.
    alpha
        Significance level for the reported confidence interval.

    Returns
    -------
    Fit
        The estimates plus sample size, R-squared and the covariance label.

    Raises
    ------
    ValueError
        ``se="cluster"`` was requested without a ``cluster`` column, or the
        named column is absent from ``data``.

    Examples
    --------
    >>> fit = ols("y ~ x", df)  # doctest: +SKIP
    >>> fit["x"].coef  # doctest: +SKIP
    """
    if cluster is not None:
        if cluster not in data.columns:
            msg = f"Cluster column {cluster!r} is not in the data."
            raise ValueError(msg)
        cov_type: str = "cluster"
        fit_kwargs: dict[str, object] = {
            "cov_type": cov_type,
            "cov_kwds": {"groups": data[cluster]},
        }
        se_label = f"clustered by {cluster}"
    elif se == "cluster":
        msg = 'se="cluster" needs a cluster column; pass cluster="<column>".'
        raise ValueError(msg)
    else:
        fit_kwargs = {"cov_type": se}
        se_label = "homoskedastic" if se == "nonrobust" else f"robust ({se})"

    results = _ols_model(formula, data=data).fit(**fit_kwargs)
    estimates = _estimates(
        results.params,
        results.bse,
        results.tvalues,
        results.pvalues,
        results.conf_int(alpha=alpha),
    )

    return Fit(
        formula=formula,
        estimates=estimates,
        n_obs=int(results.nobs),
        r_squared=float(results.rsquared),
        se_label=se_label,
    )


def feols(
    formula: str,
    data: pd.DataFrame,
    *,
    cluster: str | None = None,
    alpha: float = 0.05,
    trend: tuple[str, str] | None = None,
) -> Fit:
    """Estimate a linear model with absorbed fixed effects.

    Parameters
    ----------
    formula
        R-style formula with the fixed effects after a bar, for example
        ``"log1p_pageviews ~ using_ab_only | firm_id + week_id"``. Without a
        bar it is plain OLS.
    data
        Frame holding every variable named in the formula.
    cluster
        Column to cluster standard errors on. Without it they are
        heteroskedasticity-robust (HC1), which is Stata's ``robust``.
    alpha
        Significance level for the reported confidence interval.
    trend
        ``(unit, time)`` to absorb a linear trend in ``time`` for every level of
        ``unit`` as well, Stata's ``absorb(c.time##unit)``. ``unit`` must be one
        of the fixed effects in the formula, and the formula may then name only
        plain columns.

    Returns
    -------
    Fit
        The estimates on the regressors, plus sample size, the R-squared
        including the fixed effects, and the covariance label. The fixed effects
        themselves are absorbed, not estimated, so they have no rows. With
        ``trend`` the R-squared is the within R-squared, net of every absorbed
        term.

    Raises
    ------
    ValueError
        The named cluster column is absent from ``data``, or ``trend`` is given
        with a formula it cannot take apart.

    Notes
    -----
    Absorbing is what makes the paper's panel feasible at all: a dummy per firm
    would turn 7.3 million rows into a design matrix with 35,000 columns. When
    pyfixest corrects clustered standard errors for degrees of freedom, it
    follows R's ``fixest`` and, like Stata's ``reghdfe``, does not count fixed
    effects that are nested in the clusters.

    Examples
    --------
    >>> fit = feols("y ~ x | firm + week", df, cluster="firm")  # doctest: +SKIP
    >>> fit["x"].coef  # doctest: +SKIP
    """
    vcov, se_label = _fixest_vcov(data, cluster)
    if trend is not None:
        data = _detrended(formula, data, *trend)
    results = _feols_model(formula, data=data, vcov=vcov)
    estimates = _estimates(
        results.coef(),
        results.se(),
        results.tstat(),
        results.pvalue(),
        results.confint(alpha=alpha),
    )

    return Fit(
        formula=formula,
        estimates=estimates,
        n_obs=results._N,  # pyright: ignore[reportPrivateUsage]
        r_squared=results._r2,  # pyright: ignore[reportPrivateUsage]
        se_label=se_label,
    )


def fepois(
    formula: str,
    data: pd.DataFrame,
    *,
    cluster: str | None = None,
    alpha: float = 0.05,
) -> Fit:
    """Estimate a Poisson regression with absorbed fixed effects (PPML).

    Parameters
    ----------
    formula
        R-style formula on the outcome in levels, with the fixed effects after a
        bar, for example ``"pageviews ~ using_ab_only | firm_id + week_id"``.
    data
        Frame holding every variable named in the formula.
    cluster
        Column to cluster standard errors on. Without it they are
        heteroskedasticity-robust.
    alpha
        Significance level for the reported confidence interval.

    Returns
    -------
    Fit
        The estimates, sample size, pyfixest's pseudo R-squared in place of the
        R-squared, and the covariance label. A coefficient ``b`` on a dummy
        means the outcome's mean is ``exp(b) - 1`` higher, in percent of it.

    Raises
    ------
    ValueError
        The named cluster column is absent from ``data``.
    RuntimeError
        The iteratively reweighted least squares did not converge, in which
        case the estimates are not worth reporting.

    Notes
    -----
    Poisson pseudo-maximum likelihood needs no count data and no Poisson
    distribution: it is consistent whenever the conditional mean is
    exponential in the regressors. Unlike a regression of ``log(y + 1)``, it
    keeps zeros as they are and its coefficients do not depend on the unit
    ``y`` is measured in.
    """
    vcov, se_label = _fixest_vcov(data, cluster)
    results = _fepois_model(formula, data=data, vcov=vcov, iwls_maxiter=200)
    if not results._convergence:  # pyright: ignore[reportPrivateUsage]
        msg = f"Poisson regression did not converge: {formula}"
        raise RuntimeError(msg)
    estimates = _estimates(
        results.coef(),
        results.se(),
        results.tstat(),
        results.pvalue(),
        results.confint(alpha=alpha),
    )

    return Fit(
        formula=formula,
        estimates=estimates,
        n_obs=results._N,  # pyright: ignore[reportPrivateUsage]
        r_squared=results._pseudo_r2,  # pyright: ignore[reportPrivateUsage]
        se_label=se_label,
    )


_Vector = npt.NDArray[np.float64]
_Codes = npt.NDArray[np.intp]
_TOLERANCE: Final = 1e-10


def _codes(column: pd.Series[float]) -> _Codes:
    """Return the levels of a fixed effect as 0, 1, 2, ... in order of appearance."""
    codes, _ = pd.factorize(column)
    return np.asarray(codes, dtype=np.intp)


def _sums(codes: _Codes, weights: _Vector | None = None, length: int = 0) -> _Vector:
    """Sum ``weights`` within each level of ``codes``, or count the rows."""
    return np.asarray(np.bincount(codes, weights, length), dtype=np.float64)


def _detrended(formula: str, data: pd.DataFrame, unit: str, time: str) -> pd.DataFrame:
    """Partial every absorbed term, unit trends included, out of the model's variables.

    Parameters
    ----------
    formula
        ``"y ~ x1 + x2 | fe1 + fe2"`` with plain column names only.
    data
        The frame the model is fitted on.
    unit, time
        A linear trend in ``time`` is absorbed for every level of ``unit``.

    Returns
    -------
    pandas.DataFrame
        The fixed-effect and cluster columns unchanged, the outcome and the
        regressors replaced by their residuals on all fixed effects and trends.

    Raises
    ------
    ValueError
        The formula has no fixed effects, names something that is not a
        column, or does not absorb ``unit``.

    Notes
    -----
    This is the Frisch-Waugh-Lovell theorem, applied twice. Regressing the
    residualised outcome on the residualised regressors gives the coefficients
    of the regression with every dummy and every trend in it. Unit intercepts
    and unit trends come out in closed form, one simple regression per unit.
    The other fixed effects, crossed with them, are then partialled out of
    that remainder through their own normal equations, whose Gram matrix is
    only as large as their levels: 208 weeks, not 35,000 firms. That is exact,
    where alternating projections stop at a tolerance. pyfixest absorbs the
    formula's fixed effects once more on the result, which changes nothing but
    keeps its degrees-of-freedom correction, since unit intercepts and trends
    nested in the clusters are not counted, as in ``reghdfe``.
    """
    lhs, _, rest = formula.partition("~")
    right, bar, fixed_part = rest.partition("|")
    regressors = [term.strip() for term in right.split("+")]
    fixed = [term.strip() for term in fixed_part.split("+")]
    names = [lhs.strip(), *regressors]
    if not bar or "|" in fixed_part:
        msg = f"trend needs a formula with one bar of fixed effects, got {formula!r}."
        raise ValueError(msg)
    missing = [name for name in [*names, *fixed, time] if name not in data.columns]
    if missing:
        msg = f"trend takes plain column names only; not columns: {missing}."
        raise ValueError(msg)
    if unit not in fixed:
        msg = f"The trend's unit {unit!r} must be one of the fixed effects {fixed}."
        raise ValueError(msg)

    unit_codes = _codes(data[unit])
    units = int(unit_codes.max()) + 1
    t: _Vector = data[time].to_numpy(dtype=np.float64)
    count = _sums(unit_codes)
    t_centred = t - (_sums(unit_codes, t) / count)[unit_codes]
    t_var = _sums(unit_codes, t_centred * t_centred)
    t_var[t_var < _TOLERANCE] = np.inf  # a single period: the intercept is all

    def remove_trends(v: _Vector) -> _Vector:
        mean = _sums(unit_codes, v) / count
        slope = _sums(unit_codes, t_centred * v) / t_var
        return v - mean[unit_codes] - slope[unit_codes] * t_centred

    # The other fixed effects as one block of dummies D, one column per level,
    # each level numbered after the levels of the fixed effects before it.
    blocks: list[_Codes] = []
    offset = 0
    for name in fixed:
        if name != unit:
            codes = _codes(data[name])
            blocks.append(codes + offset)
            offset += int(codes.max()) + 1
    levels = offset

    # Gram matrix of D net of unit intercepts and trends: D'D minus the part
    # each unit's two-column projection explains, A'A + B'B, with A and B the
    # dummies summed within unit and scaled by the unit's basis vectors.
    gram = np.zeros((levels, levels))
    for first in blocks:
        for second in blocks:
            gram += _sums(first * levels + second, None, levels * levels).reshape(
                levels, levels
            )
        cell = unit_codes * levels + first
        a = _sums(cell, None, units * levels).reshape(units, levels)
        b = _sums(cell, t_centred, units * levels).reshape(units, levels)
        a /= np.sqrt(count)[:, None]
        b /= np.sqrt(t_var)[:, None]
        gram -= a.T @ a + b.T @ b
    inverse = np.linalg.pinv(gram, rcond=1e-10, hermitian=True)

    def residualise(v: _Vector) -> _Vector:
        net = remove_trends(v)
        if not blocks:
            return net
        weights = inverse @ sum(_sums(codes, net, levels) for codes in blocks)
        fitted = sum(weights[codes] for codes in blocks)
        return net - remove_trends(np.asarray(fitted, dtype=np.float64))

    out = data.copy()
    for name in names:
        out[name] = residualise(data[name].to_numpy(dtype=np.float64))
    return out


def _fixest_vcov(
    data: pd.DataFrame, cluster: str | None
) -> tuple[str | dict[str, str], str]:
    """Translate a cluster column into pyfixest's ``vcov`` and our label.

    Parameters
    ----------
    data
        The frame the model is fitted on.
    cluster
        Column to cluster on, or ``None`` for robust standard errors.

    Returns
    -------
    tuple
        pyfixest's ``vcov`` argument and the label :class:`Fit` carries.

    Raises
    ------
    ValueError
        The named cluster column is absent from ``data``.
    """
    if cluster is None:
        return "hetero", "robust (HC1)"
    if cluster not in data.columns:
        msg = f"Cluster column {cluster!r} is not in the data."
        raise ValueError(msg)
    return {"CRV1": cluster}, f"clustered by {cluster}"


def _estimates(
    params: pd.Series[float],
    std_errors: pd.Series[float],
    t_statistics: pd.Series[float],
    p_values: pd.Series[float],
    intervals: pd.DataFrame,
) -> tuple[Estimate, ...]:
    """Combine the per-coefficient results into estimates, in formula order.

    Parameters
    ----------
    params, std_errors, t_statistics, p_values
        Series indexed by coefficient name, as both libraries return them.
    intervals
        Confidence bounds, lower bound in the first column.

    Returns
    -------
    tuple of Estimate
        One estimate per coefficient in ``params``.
    """
    coefficients = _by_term(params)
    std_error = _by_term(std_errors)
    t_stat = _by_term(t_statistics)
    p_value = _by_term(p_values)
    ci_low = _by_term(intervals.iloc[:, 0])
    ci_high = _by_term(intervals.iloc[:, 1])

    return tuple(
        Estimate(
            term=term,
            coef=coef,
            std_err=std_error[term],
            t_stat=t_stat[term],
            p_value=p_value[term],
            ci_low=ci_low[term],
            ci_high=ci_high[term],
        )
        for term, coef in coefficients.items()
    )
