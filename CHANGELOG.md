# Changelog

This page lists the changes that matter to people who use graphsat. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

## 0.4.16 (2026-12-31)

No changes to how the package behaves.

## 0.4.15 (2026-12-31)

### Added

- `mhgraph.weight` gives the weight of a graph, the sum of `2 ** -len(e)` over its edges `e`, as
  an exact fraction. A graph with a CNF on it and a weight below 1 is satisfiable.

## 0.4.14 (2026-12-31)

No changes to how the package behaves.

## 0.4.13 (2026-12-31)

### Changed

- `is_witness_saturated` is much faster. It asks a SAT solver for a saturated CNF on the
  graph, instead of trying the CNFs on it one at a time.

## 0.4.12 (2026-12-31)

### Changed

- `is_minimally_unsat` and `is_saturated` are much faster. They ask a SAT solver for an
  unsatisfiable CNF on the graph, instead of checking the CNFs on it one batch at a time.

## 0.4.11 (2026-12-30)

No changes to how the package behaves.

## 0.4.10 (2026-12-30)

No changes to how the package behaves.

## 0.4.9 (2026-12-30)

### Added

- Added `graphsat.minimal_unsat`, with `is_minimally_unsat`, `is_saturated` and
  `is_witness_saturated`. They check whether an unsatisfiable graph becomes satisfiable when any
  edge is deleted, whether it does when any edge gets one more vertex, and whether some CNF on it
  is saturated.

## 0.4.8 (2026-12-30)

### Removed

- graphsat no longer depends on `anytree` or `multipledispatch`, so installing it brings in two
  packages fewer. `GraphNode` still has `parent`, `children`, `leaves` and `depth`, and prints the
  same tree, but it is no longer an `anytree` node, so the rest of `anytree`'s methods are gone.

## 0.4.7 (2026-12-28)

### Fixed

- The searches no longer list graphs that have no CNF on them, in which an edge occurs more often
  than there are distinct clauses on it. `reduce-criminals` and searches with repeated edges could
  write such graphs. `criminal_status` now reports them as `"no-cnf"`.

## 0.4.6 (2026-12-28)

### Added

- Added `mhgraph_disjoint_satcheck`, which sat-checks a graph by joining the CNFs on it into one big
  CNF with no shared variables, and solving that. Its `batch_size` option joins them a few at a time,
  which is faster on most graphs and uses less memory.

## 0.4.5 (2026-12-28)

### Added

- `graphsat.morphism.isomorphism_invariant` and `group_by_invariant`, which split graphs into
  groups that cannot share isomorphic copies.

### Changed

- Removing isomorphic copies is much faster, in `unique_upto_isom` and so in the
  `reduce-criminals` and `combine-criminals` commands. `reduce-criminals` also does it in
  parallel.

## 0.4.4 (2026-12-28)

### Changed

- When `graphs_equisat_a_bot` or `graph_equisat_mod_sphr` fails, it now says why. The first
  returns a `Counterexample`: a CNF of the first set that no CNF of the second set implies, with
  an assignment for each CNF of the second set. The second returns a `NotEquisat`, which also
  says which side the CNF is on. Both count as false, but no longer compare equal to `False`.
  Use `bool(result)` for that.

### Fixed

- `graphs_equisat_a_bot` no longer raises an `AssertionError` or gives an answer that varies
  from run to run when the CNFs of the first set use different variables.

## 0.4.3 (2026-12-27)

No changes to how the package behaves.

## 0.4.2 (2026-12-27)

### Changed

- American spelling throughout. In `graphsat.shapes`, the `colour` argument of `readable`,
  `find_shapes` and `take_out_shape` is now `color`, and so is the `colour` field of `Shape`.
  Code that uses the old name has to be updated.

## 0.4.1 (2026-12-26)

### Changed

- `decompose` now says why a graph is unsatisfiable. A satisfiable graph gives a `SatMHGraph`. An
  unsatisfiable one gives a proof: a `DoubleLoop`, an `OversaturatedSphere`, or an `UnsatPartition`
  that names the vertex, the split of its edges that fails, and the reason. `decompose_at_vertex`,
  `decompose_pair`, `satcheck_partition`, `satcheck_independent` and `satcheck_entangled` also
  return such results. They count as true and false as before, but no longer compare equal to
  `True` or `False`. Use `bool(result)` for that.

## 0.4.0 (2026-12-26)

### Changed

- The sat-checks `mhgraph_pysat_satcheck`, `mhgraph_minisat_satcheck` and
  `mhgraph_bruteforce_satcheck` now return evidence instead of `True` or `False`. A satisfiable
  graph gives a `SatMHGraph`. An unsatisfiable one gives an `UnsatMHGraph`, which holds a CNF on
  the graph that no assignment satisfies, or an `OversaturatedMHGraph`, which names the edge that
  occurs too often. They count as true and false as before, but no longer compare equal to `True`
  or `False`. Use `bool(result)` for that.

## 0.3.1 (2026-12-26)

### Added

- `graphsat --version`.

### Changed

- graphsat is now packaged as an application, to be run as the `graphsat` command. It no longer
  ships type information (`py.typed`), so type checkers don't check code that imports it. Importing
  it still works.

## 0.3.0 (2026-12-26)

### Changed

- graphsat is now built on [multihypergraph](https://pypi.org/project/multihypergraph/).
  A `MHGraph` is a multihypergraph `Graph`, and a `HEdge` is an `Edge`. An `HEdge` is therefore a
  counter of its vertices, and no longer a `frozenset`. `mhg[hedge([1])]` works as before, but
  `frozenset([1]) in mhg` is now false.
- `Vertex` is now another name for `int`. `vertex()` still refuses numbers that aren't positive.
- A `Morphism` is now a dictionary from vertices to vertices. Use `morphism[v]` instead of
  `morphism.translation[v]`.
- `graph_image` takes such a dictionary.

### Removed

- From `graphsat.morphism`: `vertexmap`, `injective_vertexmap`, `morphism`, `generate_vertexmaps`,
  `VertexMap`, `InjectiveVertexMap` and `Translation`. Use `is_morphism`, `generate_vertexmaps`
  and the other functions of `multihypergraph.morphisms`.

## 0.2.9 (2026-12-26)

### Changed

- `graph_collapse.missing_cnf` replaces `is_complete_cnf_set`. It returns the first Cnf on the
  graph that is missing from the set, or `None` if the set is complete. So
  `is_complete_cnf_set(cnfs, graph)` becomes `missing_cnf(cnfs, graph) is None`.

## 0.2.8 (2026-12-26)

### Changed

- `translation.is_oversaturated` returns the first HEdge that occurs too often, or `None` if there
  is none, instead of `True` or `False`. Truth tests such as `if is_oversaturated(g):` work as
  before, but comparisons such as `is_oversaturated(g) == True` don't.

## 0.2.7 (2026-12-26)

### Changed

- `translation.has_double_loop` returns a vertex that has two or more loops, or `None` if there is
  none, instead of `True` or `False`. Truth tests such as `if has_double_loop(g)` work as before.

## 0.2.6 (2026-12-26)

### Changed

- `criminals.has_unsat_subgraph` returns the known criminal it finds, and a morphism that shows where
  it is in the graph, instead of `True`. It returns `None` instead of `False`.

## 0.2.5 (2026-12-26)

No changes to how the package behaves.

## 0.2.4 (2026-12-26)

### Added

- The `graphsat` command, which finds all unsatisfiable graphs of a given size. See
  [Searching](https://vaibhavkarve.github.io/graphsat/search/).
- The modules behind it: `suspects`, `criminals`, `triangulations`, `shapes` and `dat_files`.
- `translation.mhgraph_hyperbolic_satcheck`, which checks only the CNFs that are most likely to be
  unsatisfiable.

### Changed

- `graph_rewrite.decompose` no longer prints what it finds. It still logs it, at the level `TRACE`.

## 0.2.3 (2026-12-26)

No changes to how the package behaves.

## 0.2.2 (2026-12-26)

No changes to how the package behaves.

## 0.2.1 (2026-12-26)

### Added

- The theory page states the local rewriting theorem, which is also in the new banner.

## 0.2.0 (2026-12-26)

The first version on the Python Package Index: `python3 -m pip install graphsat`.

### Added

- A documentation site with a user guide, a theory page and an API reference.
- `graph_collapse.grouping_table`, which formats a grouping of Cnfs by MHGraph as a table.
- `graphsat.__version__`.
- Type information (`py.typed`), which type checkers use.

### Changed

- The modules `cnf`, `cnf_simplify`, `prop` and `sat` now live in
  [normal-form](https://vaibhavkarve.github.io/normal-form/), which graphsat depends on. Replace
  `graphsat.cnf` with `normal_form.cnf`, and so on.
- The functions that translate between Cnfs and MHGraphs, and that satcheck MHGraphs, are in the
  new module `graphsat.translation`.
- Python 3.11 or newer is required.
- Every `bool` parameter is keyword-only, such as `decompose(mhg, hyperbolic_only=True)`.

### Fixed

- `graph_rewrite.local_rewrite` reports complete groups of Cnfs as complete. It used to list every
  group as incomplete.
- The tables of `local_rewrite` and `print_grouping_table` show "Complete" as one word. They used
  to spread its letters over several rows.
- A MHGraph always prints its HEdges in the same order.

## 0.1.1 (2021-10-31)

Available from [GitHub](https://github.com/vaibhavkarve/graphsat/tree/v0.1.1) only.

## 0.1.0 (2021-04-04)

The first release, archived as [doi:10.5281/zenodo.4662169](https://zenodo.org/record/4662169).
