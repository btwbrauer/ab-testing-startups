# The report

`ps3.tex` is the report, on the course's LaTeX template. Its tables, figures and numbers are not typed in: `replication/main.py` writes them to `generated/`, and the text reads every number through a macro from `generated/numbers.tex`, so the report cannot drift from the code.

## Building

From the repository root, after the data is in place (see the main `README.md`):

```sh
uv run python replication/main.py
cp report/authors.example.tex report/authors.tex
mkdir -p report/out
tectonic --outdir report/out report/ps3.tex
```

or `just report` for all three. `authors.tex` holds the author block and is not committed; the example has placeholders.

To build on Overleaf instead, run the replication and upload `ps3.tex`, `authors.tex` and the `generated/` folder.
