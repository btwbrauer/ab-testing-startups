# 🧪 Does A/B testing help start-ups grow? Koning, Hasan and Chatterji (2022), <br><sub>replicated by Brauer Björn, Frey Xaver and Helmus Noé </sub>

[![CI](https://github.com/btwbrauer/ab-testing-startups/actions/workflows/ci.yml/badge.svg)](https://github.com/btwbrauer/ab-testing-startups/actions/workflows/ci.yml)

Our replication of Koning, Hasan and Chatterji (2022), "Experimentation and Start-up Performance: Evidence from A/B Testing", *Management Science* 68(9), 6434–6453, [doi:10.1287/mnsc.2021.4209](https://doi.org/10.1287/mnsc.2021.4209). It was written for Problem Sets 3 and 4 of *Empirical Methods*, University of Zurich, autumn semester 2026: a replication report and a website for a general audience.

**Website:** <https://ab-testing-startups.btwbrauer.dev>

**Result.** The paper's main estimate replicates exactly: in weeks with an A/B testing tool, a start-up has 13.9 % more website visits. Its causal reading does not hold up as well. A/B testing half a year ahead already predicts visits today, so the strict exogeneity the estimate relies on fails, and we read the 13.9 % as an upper bound.

The authors' Stata code is rebuilt in Python with [pyfixest](https://github.com/py-econometrics/pyfixest), whose formula syntax mirrors R's `fixest`. One script fits every model and writes every table, figure and number the report quotes; the report is LaTeX and takes those numbers from the script's output instead of typing them.

## 🌐 The website

[`site/app.py`](site/app.py) is a [marimo](https://marimo.io) notebook that runs entirely in the browser through WebAssembly: a summary of the paper, interactive charts with switches that change the comparison and the group of start-ups shown, the regression tables, an estimate builder that places the reader's choices among all 24 specifications we ran, a simulation of start-ups whose adoption follows momentum, and three exam-style questions with answers. The estimation cannot run in the browser, so [`scripts/build_site_data.py`](scripts/build_site_data.py) computes every number on the page from the authors' data and writes small CSV files to [`site/public/`](site/public/), which are committed. Building the site therefore needs no data:

```sh
uv sync --locked
uv run marimo export html-wasm site/app.py -o dist --mode run
uv run python -m http.server 8000 --directory dist
```

Then open <http://localhost:8000>. `dist/` is a static bundle that any web host serves as it is. With the data in place (step 2 below), `uv run python scripts/build_site_data.py` recomputes the CSV files in about three minutes.

## 🧰 Requirements

- [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs Python 3.13 and the exact package versions pinned in [`uv.lock`](uv.lock). Nothing else needs to be installed for the analysis.
- The authors' data, which is not part of this repository (see below).
- About 8 GB of free memory: the firm-week panel has 7.3 million rows.
- For the PDF only: [tectonic](https://tectonic-typesetting.github.io/), which fetches the LaTeX packages it needs on first use. Any other LaTeX distribution works as well.

Tested on Linux; the test suite also runs on Windows and macOS in CI.

## 🔁 Reproducing the results

1. Clone this repository and enter it:

   ```sh
   git clone https://github.com/btwbrauer/ab-testing-startups.git
   cd ab-testing-startups
   ```

2. Download the authors' replication package from INFORMS, <https://services.informs.org/dataset/download.php?doi=mnsc.2021.4209> (a 360 MB zip; the link works in a browser only). Unpack the files of its folder `replication_package_MS-ENI-19-02875/` directly into [`replication/data/`](replication/data/). [`replication/data/README.md`](replication/data/README.md) lists the files and which of them we use.

3. Install the environment:

   ```sh
   uv sync --locked
   ```

4. Run the replication:

   ```sh
   uv run python replication/main.py
   ```

   It fits every model and writes the tables (`table2.tex`, `leads.tex`), the figures (`figure1.pdf`, `figure2.pdf`, `figure5.pdf`, each with a PNG copy) and `numbers.tex` to `report/generated/`. `numbers.tex` defines a LaTeX macro for every number in the report, for example `\TabTwoFour` for the main coefficient (0.131). A run takes about six minutes.

5. Build the report:

   ```sh
   cp report/authors.example.tex report/authors.tex
   mkdir -p report/out
   tectonic --outdir report/out report/ps3.tex
   ```

   The PDF is `report/out/ps3.pdf`. `authors.tex` holds the author block; the example has placeholders.

With [just](https://github.com/casey/just) installed, `just report` runs steps 4 and 5 together (it creates `authors.tex` from the example if it is missing), `just replicate main` opens the script as an interactive [marimo](https://marimo.io) notebook, and `just site-data`, `just site-build` and `just site-serve` do the same for the website. Every line of a recipe in the [`justfile`](justfile) is a plain command that also runs on its own.

## 📊 What produces what

| In the report | In the paper | Code |
| --- | --- | --- |
| Table 1 | Table 2 | `koning.TABLE_2`, written to `generated/table2.tex` |
| Figure 1 | Figure 1, Tables A1 to A4 | `koning.FIGURE_1`, `generated/figure1.pdf` |
| Figure 2 | Figure 5 | `koning.FIGURE_5`, `generated/figure5.pdf` |
| Figure 3 | Figure 2, panel A | `koning.event_study`, `generated/figure2.pdf` |
| Table 2 | Our extension | `koning.LEADS`, `generated/leads.tex` |
| IV estimates in the text | Tables A7 and A8 | `koning.IV` |

Every specification in [`src/em_project/koning.py`](src/em_project/koning.py) follows a line of the authors' `analysis_of_ab_data_public.do`, and the comments say where our reading of that line differs from the paper's tables.

## 🗂️ Layout

| Path | Contents |
| --- | --- |
| `replication/main.py` | The master script: every model, table, figure and number. A marimo notebook that also runs as a plain script. |
| `replication/data/` | The authors' data, after step 2. Not committed. |
| `src/em_project/` | Data loading, estimator wrappers, the paper's specifications (`koning.py`), tables and figures. |
| `tests/` | pytest tests of `src/`. They need no data. |
| `report/` | The report source, `ps3.tex`. |
| `site/` | The website, `app.py`, and the result files it reads in `public/`. |
| `scripts/build_site_data.py` | Computes the website's result files from the data. |

## ✅ Checks

```sh
uv run pytest
uv run ruff format --check .
uv run ruff check .
uv run basedpyright
```

## ⚖️ Data and licence

The data belongs to Koning, Hasan and Chatterji and keeps the terms of their replication package; it is not redistributed here. The firm identifiers in it are anonymised, and the raw data behind the panel is not public because of the authors' data licences, so the replication starts from their processed panel.

Our code is under the MIT licence, see [`LICENSE`](LICENSE).
