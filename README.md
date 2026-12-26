<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://github.com/vaibhavkarve/graphsat/raw/main/docs/assets/brand/banner-dark.svg">
    <img src="https://github.com/vaibhavkarve/graphsat/raw/main/docs/assets/brand/banner-light.svg" width="720" alt="graphsat: Graph satisfiability in Python">
  </picture>
</h1>

<!-- --8<-- [start:docs] -->
<p>
  <a href="https://pypi.org/project/graphsat/"><img src="https://img.shields.io/pypi/v/graphsat?color=2a9d8f" alt="PyPI version"></a>
  <a href="https://pypi.org/project/graphsat/"><img src="https://img.shields.io/pypi/pyversions/graphsat" alt="Supported Python versions"></a>
  <a href="https://github.com/vaibhavkarve/graphsat/actions/workflows/ci.yml"><img src="https://github.com/vaibhavkarve/graphsat/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
  <a href="https://github.com/vaibhavkarve/graphsat/actions/workflows/ci.yml"><img src="https://img.shields.io/badge/coverage-100%25-2a9d8f" alt="Test coverage: 100%"></a>
  <a href="https://vaibhavkarve.github.io/graphsat/"><img src="https://img.shields.io/badge/docs-mkdocs-3a7bd5" alt="Documentation"></a>
  <a href="https://github.com/vaibhavkarve/graphsat/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-6c5ce7" alt="License: GPL-3.0-or-later"></a>
  <a href="https://zenodo.org/record/4662169"><img src="https://zenodo.org/badge/doi/10.5281/zenodo.4662169.svg" alt="DOI: 10.5281/zenodo.4662169"></a>
  <br>
  <a href="https://peps.python.org/pep-0561/"><img src="https://img.shields.io/badge/types-typed-2a9d8f" alt="Typed (PEP 561)"></a>
  <a href="https://github.com/astral-sh/ty"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ty/main/assets/badge/v0.json" alt="Checked with ty"></a>
  <a href="https://github.com/astral-sh/ruff"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json" alt="Linted with Ruff"></a>
  <a href="https://github.com/astral-sh/uv"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json" alt="Managed with uv"></a>
  <a href="https://0rwx.com/"><img src="https://github.com/vaibhavkarve/graphsat/raw/main/docs/assets/ai-w.png" width="20" height="20" alt="AI:W, AI collaboration"></a>
</p>

<div align="center">
<table>
  <tr>
    <td align="center" width="96">
      <a href="https://0rwx.com/"><img src="https://github.com/vaibhavkarve/graphsat/raw/main/docs/assets/ai-w.png" width="80" height="80" alt="AI:W, AI collaboration"></a>
    </td>
    <td>
      <b>Written by a human, now maintained with AI.</b><br>
      The original library was written by hand. Every new feature and idea is still chosen and shaped by a person.<br>
      AI now writes most new code, and a person reviews every line before it is merged.
    </td>
  </tr>
</table>
</div>

This Python package is brought to you by [Vaibhav Karve](https://vaibhavkarve.github.io) and
[Anil N. Hirani](https://faculty.math.illinois.edu/~hirani/), Department of Mathematics,
University of Illinois at Urbana-Champaign.

`graphsat` recognizes graphs, hypergraphs, and multi-hypergraphs. The package implements local
graph-rewriting, graph-satchecking, calculation of graph disjunctions, as well as checking of
new reduction rules.

**What is graph satisfiability?** Take a Boolean formula in conjunctive normal form (a CNF).
Make a vertex of each variable and an edge of each clause, and ignore the negations. The result
is a graph, and many CNFs share the same graph. The graph is satisfiable if *every* CNF on it is
satisfiable. The [theory page](https://vaibhavkarve.github.io/graphsat/theory/) explains this with
pictures.

**What is the equation in the banner?** It is the
[local rewriting theorem](https://vaibhavkarve.github.io/graphsat/theory/#splitting-at-a-vertex).
It removes a vertex *v* from a graph *g*, and what is left is satisfiable exactly if *g* is. The
graph next to it is the bowtie, one of the four minimal unsatisfiable simple graphs.

The CNFs themselves come from [normal-form](https://vaibhavkarve.github.io/normal-form/), which
`graphsat` depends on. If you only need Boolean formulas, you only need `normal-form`.

This package supports Python 3.11 and newer, and is publicly available under the
[GNU General Public License, version 3 or (at your option) any later version](https://github.com/vaibhavkarve/graphsat/blob/main/LICENSE)
(GPL-3.0-or-later). We wrote it in a functional style with docstrings and property-based tests,
with the goal of reproducible computational research.

## Installation and usage

To get started on using this package,

1. Install Python 3.11 or higher.
2. `python3 -m pip install graphsat`
3. Use it in a Python script (or interactive REPL) as follows.

   ```python
   from normal_form.cnf import cnf
   from graphsat.mhgraph import MHGraph, mhgraph
   from graphsat.translation import mhgraph_from_cnf, mhgraph_pysat_satcheck

   # The graph of the CNF (a ∨ b) ∧ (¬b ∨ c).
   print(mhgraph_from_cnf(cnf([[1, 2], [-2, 3]])))  # prints: (1, 2)¹,(2, 3)¹

   # A graph is satisfiable if every CNF on it is satisfiable.
   triangle: MHGraph = mhgraph([[1, 2], [1, 3], [2, 3]])
   k4: MHGraph = mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]])
   print(mhgraph_pysat_satcheck(triangle))  # prints: True
   print(mhgraph_pysat_satcheck(k4))  # prints: False
   ```

The small raised numbers are multiplicities: how many times each edge occurs.

`translation.mhgraph_minisat_satcheck` also needs the `minisat` executable on your `PATH` (for
example, `sudo apt-get install minisat` or `brew install minisat`).

## Documentation

- [User guide](https://vaibhavkarve.github.io/graphsat/user-guide/): build graphs, translate them
  to CNFs and back, check whether they are satisfiable, and rewrite them.
- [Theory](https://vaibhavkarve.github.io/graphsat/theory/): what graph satisfiability means, which
  small graphs are unsatisfiable, and why the rewriting rules are safe.
- [Searching](https://vaibhavkarve.github.io/graphsat/search/): find all unsatisfiable graphs of a
  given size with the `graphsat` command.
- [Changelog](https://vaibhavkarve.github.io/graphsat/changelog/): what changed in each version.

## Overview of modules

The package consists of the following modules.

| Module | Contents |
| --- | --- |
| **Modules that act only on graphs** | |
| [`graph.py`](https://vaibhavkarve.github.io/graphsat/graph/) | Constructors and functions for simple graphs |
| [`mhgraph.py`](https://vaibhavkarve.github.io/graphsat/mhgraph/) | Constructors and functions for Loopless-Multi-Hyper-Graphs |
| [`morphism.py`](https://vaibhavkarve.github.io/graphsat/morphism/) | Searches for subgraphs and isomorphisms of MHGraphs |
| **Modules concerning GraphSAT** | |
| [`translation.py`](https://vaibhavkarve.github.io/graphsat/translation/) | Functions for translating between Cnfs and MHGraphs, and for sat-checking MHGraphs |
| [`sxpr.py`](https://vaibhavkarve.github.io/graphsat/sxpr/) | Functions for working with s-expressions |
| [`operations.py`](https://vaibhavkarve.github.io/graphsat/operations/) | Functions for working with graph-satisfiability, and the reduction rules |
| **Modules for local graph rewriting** | |
| [`graph_collapse.py`](https://vaibhavkarve.github.io/graphsat/graph_collapse/) | Functions for collapsing a set of Cnfs into a compact graph representation |
| [`graph_rewrite.py`](https://vaibhavkarve.github.io/graphsat/graph_rewrite/) | An implementation of the local graph rewriting algorithm |
| **Modules that search for unsatisfiable graphs** | |
| [`suspects.py`](https://vaibhavkarve.github.io/graphsat/suspects/) | Listing the graphs that a search checks, with nauty |
| [`criminals.py`](https://vaibhavkarve.github.io/graphsat/criminals/) | Finding the unsatisfiable graphs among them, and making those smaller |
| [`triangulations.py`](https://vaibhavkarve.github.io/graphsat/triangulations/) | Sat-checking triangulations of surfaces |
| [`shapes.py`](https://vaibhavkarve.github.io/graphsat/shapes/) | Naming the triangles, tetrahedra and other shapes in a graph |
| [`dat_files.py`](https://vaibhavkarve.github.io/graphsat/dat_files/) | Reading and writing files with one graph per line |
| [`__main__.py`](https://vaibhavkarve.github.io/graphsat/search/) | The `graphsat` command, which runs the searches |
| **Outside the package** | |
| `tests/` | Unit- and property-based tests for each module |
| `benchmarks/` | Benchmarks, which compare the speed of two versions |
| `data/` | The unsatisfiable graphs that the searches found |

## Algorithms

Currently, `graphsat` implements the following algorithms.

- For graph theory, the package includes graphs with self-loops, edge-multiplicities, hyperedges,
  and multi-hyperedges. It includes an API for reading, parsing and defining new instances.
- It translates between CNFs and multi-hypergraphs. The CNFs themselves come from `normal-form`.
- For satisfiability of graphs, it contains a bruteforce algorithm, an implementation that uses
  the open-source sat-solver [PySAT](https://pysathq.github.io/), and an implementation using the
  [MiniSat](http://minisat.se/) solver.
- The graphs, the maps between them, and the searches for subgraphs and isomorphisms come from
  [multihypergraph](https://vaibhavkarve.github.io/multihypergraph/). On top of these, `graphsat`
  encodes local rewriting rules, and searches in parallel for forbidden structures.
- Finally, `graphsat` has a tree-based recursive reduction algorithm that uses known local-rewrite
  rules, as well as algorithms for checking satisfiability invariance of proposed reduction rules.

## Principles

`graphsat` has been written in the functional-programming style with the following principles in
mind.

- Avoid classes as much as possible. Prefer defining functions instead.
- Write small functions and then compose/map/filter them to create more complex functions (using
  the [functools](https://docs.python.org/3/library/functools.html) library).
- Use lazy evaluation strategy whenever possible (using the
  [itertools](https://docs.python.org/3/library/itertools.html) library).
- Add type hints wherever possible (checked using the [ty](https://docs.astral.sh/ty/) static
  type-checker).
- Lint and format code with [ruff](https://docs.astral.sh/ruff/).
- Add unit-tests for each function (checked using the
  [pytest](https://docs.pytest.org/en/latest/) framework). Further, add property-based testing
  wherever possible (using the [hypothesis](https://hypothesis.readthedocs.io) framework).

## Thesis, papers and software

- **Thesis:** Vaibhav Karve,
  [*Graphical structure of unsatisfiable boolean formulae*](https://hdl.handle.net/2142/110504),
  PhD thesis, University of Illinois at Urbana-Champaign, 2021.
- **Paper:** Vaibhav Karve and Anil N. Hirani,
  [*The complete set of minimal simple graphs that support unsatisfiable 2-CNFs*](https://doi.org/10.1016/j.dam.2019.12.017),
  Discrete Applied Mathematics. Also on [arXiv](https://arxiv.org/abs/1812.10849) (2018).
- **Paper:** Vaibhav Karve and Anil N. Hirani,
  [*GraphSAT – a decision problem connecting satisfiability and graph theory*](https://arxiv.org/abs/2105.11390),
  arXiv, 2021.
- **Software:** graphsat, [doi:10.5281/zenodo.4662169](https://zenodo.org/record/4662169).

## Contributing

Bug reports and feature requests are welcome as
[issues](https://github.com/vaibhavkarve/graphsat/issues/new/choose). See
[CONTRIBUTING.md](https://github.com/vaibhavkarve/graphsat/blob/main/CONTRIBUTING.md) for details.
<!-- --8<-- [end:docs] -->
