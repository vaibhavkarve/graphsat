# Research code

This folder searches for graphs that are unsatisfiable, and for the smallest ones among them. It
is not part of the `graphsat` package. It was called `sio2/` before.

A graph is a **suspect** if it might be unsatisfiable. A **criminal** is an unsatisfiable graph
that has no smaller known criminal as a subgraph.

## Running a search

Run every command from the top folder of the repository. Each search has five parameters: the
number of vertices, the range of the number of edges, `Mixed` (edges of size 2 and 3) or `Pure`
(size 3 only), and `Uni` (no repeated edges) or `Multi`.

```shell
uv run python -m research --help                         # list all commands
uv run python -m research folder 5 3 8 Mixed Uni         # make data/5_3_8_Mixed_Uni/
uv run python -m research suspects 5 3 8 Mixed Uni       # list the graphs to check (needs Sage)
uv run python -m research criminals 5 3 8 Mixed Uni      # keep the unsatisfiable ones
uv run python -m research reduce-criminals 5 3 8 Mixed Uni    # make them smaller
uv run python -m research readable-criminals 5 3 8 Mixed Uni  # name the shapes in them
uv run python -m research combine-criminals              # merge the results of all searches
```

`suspects` runs `suspects.sage`, which calls [nauty](https://pallini.di.uniroma1.it/) through
[SageMath](https://www.sagemath.org/). A suspect is connected, has edges of size 2 or 3, and
has no vertex of degree 1. The other commands need only `uv sync`.

## Files

| File | Contents |
| --- | --- |
| `__main__.py` | The commands above |
| `config.py` | Parameters, and the names of the data files |
| `dat_management.py` | Reading and writing `.dat` files, which hold one graph per line |
| `suspects.sage` | Lists the suspects |
| `criminals.py` | Checks the suspects by rewriting them |
| `reduce_by_rules.py` | Applies the reduction rules of `graphsat.operations` to the criminals |
| `readable_criminals.py` | Names the triangles, tetrahedra and other shapes in a criminal |
| `combine_criminals.py` | Merges the results of all searches |
| `hyperbolic_guess.py` | Checks only the CNFs that are most likely to be unsatisfiable |
| `triangulations.py` | Checks triangulations of surfaces |
| `data/` | The results. Each search has its own folder. |
| `todos.org` | Ideas for later |
| `archive/` | Old files that nothing uses |

The tests are in `tests/research/`.

## Known criminals

| Description | Edges |
| --- | --- |
| Four copies of one edge | 12, 12, 12, 12 |
| Two double edges | 12, 12, 23, 23 |
| K₄ | 12, 13, 14, 23, 24, 34 |
| Butterfly | 12, 13, 23, 34, 35, 45 |
| Bowtie | 12, 13, 23, 34, 45, 46, 56 |
| K₁₁₃ (the book) | 12, 13, 14, 15, 23, 24, 25 |
| Four tetrahedra that share a face | 123, 124, 134, 234, 125, 135, 235, 126, 136, 236, 127, 137, 237 |
| A graph on 6 vertices | 123, 124, 126, 135, 145, 156, 235, 245, 256, 346 |
