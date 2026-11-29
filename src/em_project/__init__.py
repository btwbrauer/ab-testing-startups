"""Shared code for the replication of Koning, Hasan and Chatterji (2022).

The replication lives in ``replication/`` as a marimo notebook. Anything it
would otherwise copy-paste belongs here instead, where it is typed and tested.
"""

from em_project.data import DataFileMissingError, load, repo_root
from em_project.estimators import Estimate, Fit, feols, fepois, ols
from em_project.tables import regression_table

__all__ = [
    "DataFileMissingError",
    "Estimate",
    "Fit",
    "feols",
    "fepois",
    "load",
    "ols",
    "regression_table",
    "repo_root",
]
