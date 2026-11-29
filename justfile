# Task runner. Every line of a recipe is a plain command that also runs on its
# own, without `just`.

# just runs recipes through `sh`, which a plain Windows install does not have on
# PATH. PowerShell is always there, and every recipe here is one command it runs.
set windows-shell := ["powershell.exe", "-NoLogo", "-Command"]

default:
    @just --list

# install the environment exactly as pinned in uv.lock
sync:
    uv sync --locked

# format, lint, type-check and test
check:
    uv run ruff format --check .
    uv run ruff check .
    uv run basedpyright
    uv run pytest

# run the test suite
test:
    uv run pytest

# fit every model and write the report's tables, figures and numbers
replicate-all:
    uv run python replication/main.py

# build the report into report/out/ps3.pdf (needs tectonic)
report: replicate-all
    uv run python -c "import pathlib, shutil; r = pathlib.Path('report'); (r / 'out').mkdir(exist_ok=True); a = r / 'authors.tex'; a.exists() or shutil.copy(r / 'authors.example.tex', a)"
    tectonic --outdir report/out report/ps3.tex

# open a replication notebook interactively, e.g. `just replicate main`
replicate name:
    uv run marimo edit replication/{{name}}.py

# precompute the result files the website reads (needs the data)
site-data:
    uv run python scripts/build_site_data.py

# build the website into a static bundle in dist/
site-build:
    uv run marimo export html-wasm site/app.py -o dist --mode run

# serve the built website on http://localhost:8000
site-serve: site-build
    uv run python -m http.server 8000 --directory dist

# edit the website interactively
site:
    uv run marimo edit site/app.py
