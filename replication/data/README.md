# Replication data

The paper's data. **Not committed**: it comes from the paper's replication package, it is not ours to redistribute, and the replication package is public.

## Getting it

The package is the authors' data and code for Koning, Hasan and Chatterji (2022), published by INFORMS with the article: <https://services.informs.org/dataset/download.php?doi=mnsc.2021.4209>. The link only works in a browser, because INFORMS turns away scripted downloads. It is a 360 MB zip, 2.15 GB unpacked.

Unpack the files of its folder `replication_package_MS-ENI-19-02875/` directly into this directory, without the folder itself, the `__MACOSX` entries, `.DS_Store` and `.Rhistory`.

## What is in it

| File | Size | What it holds | Used in |
| --- | ---: | --- | --- |
| `ab_data.dta` | 1.4 GB | The firm-week panel: 35,262 start-ups over 208 weeks, 2015 to 2019 | `koning.panel()`, the regressions in `replication/main.py` |
| `ab_product_metrics.dta` | 249 MB | Alternative performance and product launch measures | Paper: Table A13, Figure 4 |
| `ab_wayback.dta` | 5 MB | Code changes on the start-ups' websites, from the Wayback Machine | Paper: Table A12, Figure 4 |
| `google_360_data.dta` | 231 MB | Google Optimize 360 adoption, for the IV and synthetic control | `koning.google_panel()`, the IV estimates; paper: Tables 3, A7 to A9 |
| `google_360_data_for_r.csv` | 266 MB | The same for the authors' R code | Paper: Table 3, Figures 3 and A5 |
| `analysis_of_ab_data_public.do` | 37 KB | The authors' Stata code for every table and figure except Table 3, Figure 3 and Figure A5 | The source of every specification in `src/em_project/koning.py` |
| `analysis_synthetic_controls_public.R` | 4 KB | The authors' R code for the synthetic control | Not used |
| `README.txt` | 2 KB | The authors' description of the package | |

The firm identifiers are anonymised and the raw data behind the panel is not included, because the authors' data licences forbid it (see `README.txt`). The replication therefore starts from their processed panel.

## Loading

```python
from em_project import koning

# The columns the regressions use, plus the leads and the top-1 % flag.
panel = koning.panel()
```

For anything else, load a file with its repository-relative path:

```python
from em_project import load

df = load("replication/data/ab_wayback.dta")
```

If a file is missing, the loader says so and points back to this README.
