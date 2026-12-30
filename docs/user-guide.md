# Python guide

graphsat is mostly run as a [command](search.md). Its functions also work from Python. This guide
shows how to build graphs, translate them to CNFs and back, check whether they are satisfiable, and
rewrite them. For the ideas behind it, see [Theory](theory.md).

## Install

graphsat needs Python 3.11 or newer.

```shell
python3 -m pip install graphsat  # or, in a uv project: uv add graphsat
```

This also installs [normal-form](https://vaibhavkarve.github.io/normal-form/), which provides the CNFs.
[`mhgraph_minisat_satcheck`][graphsat.translation.mhgraph_minisat_satcheck] also needs the `minisat`
program on your `PATH`: `sudo apt-get install minisat` or `brew install minisat`.

## Quickstart

Write a graph as a list of edges, and each edge as a list of vertices. A vertex is a positive integer.
A graph is [satisfiable](theory.md#satisfiable-graphs) if every CNF on it is satisfiable. A triangle
is, and the complete graph on four vertices is not:

```pycon
>>> from graphsat.mhgraph import MHGraph, mhgraph
>>> from normal_form.sat import cnf_bruteforce_satcheck
>>> from graphsat.translation import MHGraphSatResult, mhgraph_pysat_satcheck
>>> triangle: MHGraph = mhgraph([[1, 2], [2, 3], [1, 3]])
>>> mhgraph_pysat_satcheck(triangle)
SatMHGraph()
>>> complete: MHGraph = mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]])
>>> bool(mhgraph_pysat_satcheck(complete))
False

```

## Check a result

The result of a sat-check counts as true or false, so you can use it in an `if` statement. For an
unsatisfiable graph, it also holds the proof: a CNF on the graph that no assignment satisfies.

```pycon
>>> from graphsat.translation import UnsatMHGraph, mhgraph_from_cnf
>>> result: MHGraphSatResult = mhgraph_pysat_satcheck(complete)
>>> isinstance(result, UnsatMHGraph)
True
>>> mhgraph_from_cnf(result.unsat_cnf.cnf) == complete
True
>>> bool(cnf_bruteforce_satcheck(result.unsat_cnf.cnf))
False

```

`result.unsat_cnf.unsat_core()` gives the clauses of that CNF that clash. A graph with an edge that
occurs more often than there are clauses on it has no CNF at all. It is unsatisfiable too, and the
result names the edge.

```pycon
>>> mhgraph_pysat_satcheck(mhgraph([[1], [1], [1]]))
OversaturatedMHGraph(hedge=(1))

```

## Build graphs

[`mhgraph`][graphsat.mhgraph.mhgraph] builds a [multi-hypergraph](theory.md#multi-hypergraphs). An edge
can have any number of vertices, and can occur more than once. The small raised numbers are
multiplicities:

```pycon
>>> mhgraph([[1], [1, 2], [2, 1], [2, 3, 4]])
(1)¹,(1, 2)²,(2, 3, 4)¹

```

There are also two simpler kinds of graph, without multiplicities:

| Constructor | Edges |
| --- | --- |
| [`graph.graph`][graphsat.graph.graph] | One or two vertices each |
| [`mhgraph.hgraph`][graphsat.mhgraph.hgraph] | Any number of vertices each |
| [`mhgraph.mhgraph`][graphsat.mhgraph.mhgraph] | Any number of vertices each, with multiplicities |

An invalid vertex or an empty edge raises a `ValueError`:

```pycon
>>> mhgraph([[0, 1]])
Traceback (most recent call last):
...
ValueError: Vertices should be positive integers.

```

These functions look at the parts of a graph around a vertex:

```pycon
>>> from graphsat.graph import Vertex, vertex
>>> from graphsat.mhgraph import degree, link, sphr, star
>>> house: MHGraph = mhgraph([[1, 2], [2, 3], [3, 4], [1, 4], [1, 2, 5]])
>>> one: Vertex = vertex(1)
>>> degree(one, house)  # How many edges contain vertex 1.
3
>>> star(house, one)  # The edges that contain it,
((1, 2), (1, 4), (1, 2, 5))
>>> link(house, one)  # the same edges without it,
((2), (4), (2, 5))
>>> sphr(house, one)  # and the edges that don't contain it.
((2, 3), (3, 4))

```

## Translate between graphs and CNFs

[`mhgraph_from_cnf`][graphsat.translation.mhgraph_from_cnf] gives the graph of a CNF. Each clause becomes
an edge on its variables. In normal-form, `-2` is the negation of variable 2:

```pycon
>>> from normal_form.cnf import cnf
>>> from graphsat.translation import mhgraph_from_cnf
>>> mhgraph_from_cnf(cnf([[1, 2], [-1, 2], [-2, 3]]))
(1, 2)²,(2, 3)¹

```

[`cnfs_from_mhgraph`][graphsat.translation.cnfs_from_mhgraph] goes the other way, and gives every CNF on a
graph. [`number_of_cnfs`][graphsat.translation.number_of_cnfs] counts them without making them, which is
useful before you ask for all of them:

```pycon
>>> from graphsat.translation import cnfs_from_mhgraph, number_of_cnfs
>>> for x in sorted(cnfs_from_mhgraph(mhgraph([[1, 2]])), key=str):
...     print(x)
Cnf({Clause({-1, 2})})
Cnf({Clause({-2, -1})})
Cnf({Clause({-2, 1})})
Cnf({Clause({1, 2})})
>>> number_of_cnfs(mhgraph([[1, 2, 3], [2, 3, 4], [3, 4, 5]]))
512

```

The CNFs come in random order, unless you pass `randomize=False`.

## Check satisfiability

| Function | How it works |
| --- | --- |
| [`graph_rewrite.decompose`][graphsat.graph_rewrite.decompose] | Splits the graph at a vertex into smaller graphs, again and again |
| [`translation.mhgraph_pysat_satcheck`][graphsat.translation.mhgraph_pysat_satcheck] | Solves every CNF on the graph with [PySAT](https://pysathq.github.io/), and shows a progress bar |
| [`translation.mhgraph_disjoint_satcheck`][graphsat.translation.mhgraph_disjoint_satcheck] | Joins all the CNFs on the graph into one big CNF, and solves it with PySAT |
| [`translation.mhgraph_minisat_satcheck`][graphsat.translation.mhgraph_minisat_satcheck] | Solves every CNF on the graph with the `minisat` program |
| [`translation.mhgraph_bruteforce_satcheck`][graphsat.translation.mhgraph_bruteforce_satcheck] | Tries every assignment for every CNF on the graph |

All five give the same answer. The last four make every CNF, so use them only for small graphs.
`decompose` can often avoid that, because the graphs get smaller first:

```python
from graphsat.graph_rewrite import decompose

chain: MHGraph = mhgraph([[1, 2, 3], [2, 3, 4], [3, 4, 5], [4, 5, 6], [5, 6, 1], [6, 1, 2]])
assert decompose(chain)
```

## Solve all the CNFs together

[`mhgraph_disjoint_satcheck`][graphsat.translation.mhgraph_disjoint_satcheck] solves many CNFs with
one call to the solver. First it renames the variables, so that no two CNFs share a variable. Take
the CNFs (1 or 2) and (not 1 or 2) on a graph with two vertices. The first keeps the variables 1 and
2. The second moves to 3 and 4, and becomes (not 3 or 4). The big CNF is (1 or 2) and (not 3 or 4).

No variable links one part of the big CNF to another. So the big CNF is satisfiable exactly if every
CNF in it is, which means that the graph is satisfiable.

```pycon
>>> from graphsat.translation import mhgraph_disjoint_satcheck
>>> mhgraph_disjoint_satcheck(triangle)
SatMHGraph()
>>> bool(mhgraph_disjoint_satcheck(complete, batch_size=64))
False

```

By default, one big CNF holds all the CNFs on the graph. With `batch_size=64`, each big CNF holds 64
of them. Pass a `batch_size` for any graph with more than a few thousand CNFs. Small batches use much
less memory, and the check stops at the first batch that is unsatisfiable.

### Is it faster?

In timings on small graphs:

- [`decompose`][graphsat.graph_rewrite.decompose] was faster than every satchecker that makes all the
  CNFs. On the larger graphs it was faster by a factor of 100 or more.
- With `batch_size=64`, `mhgraph_disjoint_satcheck` was faster than `mhgraph_pysat_satcheck`.
- With one big CNF for the whole graph, `mhgraph_disjoint_satcheck` was faster than
  `mhgraph_pysat_satcheck` on some graphs and slower on others. It was slower on the unsatisfiable
  graphs, and on a satisfiable graph with 262,144 CNFs.

Part of the gain does not come from joining the CNFs. `mhgraph_disjoint_satcheck` also builds each
CNF as plain integers, which is quicker than building the CNF objects that `mhgraph_pysat_satcheck`
uses. [`benchmarks/`](performance.md) times the satcheckers side by side.

## Why is a graph unsatisfiable?

For an unsatisfiable graph, `decompose` returns a proof, which counts as false. In the complete
graph on four vertices, one way of splitting the edges at vertex 1 already fails:

```python
from graphsat.graph_rewrite import DecomposeResult, EntangledUnsat, UnsatPartition

k4: MHGraph = mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]])
proof: DecomposeResult = decompose(k4)
assert not proof
assert isinstance(proof, UnsatPartition)
assert proof.vertex == 1
assert len(proof.hyp1) + len(proof.hyp2) == 3  # The other ends of the edges at vertex 1.
assert isinstance(proof.reason, EntangledUnsat)
```

The `reason` here holds three CNFs: one on the edges away from vertex 1, and one on each part of the
split. The first clashes with each of the other two. A proof is one of these:

| Result | What it says |
| --- | --- |
| [`DoubleLoop`][graphsat.graph_rewrite.DoubleLoop] | Removing leaves and loops leaves two loops at one vertex |
| [`OversaturatedSphere`][graphsat.graph_rewrite.OversaturatedSphere] | An edge away from the splitting vertex occurs too often |
| [`UnsatPartition`][graphsat.graph_rewrite.UnsatPartition] | One way of splitting the edges at a vertex gives no satisfiable graph |

The `reason` of an `UnsatPartition` is an
[`EntangledUnsat`][graphsat.graph_rewrite.EntangledUnsat] or a
[`NeitherPart`][graphsat.graph_rewrite.NeitherPart], which holds a proof for each of the two parts.

## Minimal and saturated graphs

An unsatisfiable graph is *minimal* if deleting any one of its edges makes it satisfiable. It is
*saturated* if it is minimal, and adding one of its vertices to any edge that lacks the vertex
makes it satisfiable.

```pycon
>>> from graphsat.mhgraph import MHGraph, mhgraph
>>> from graphsat.minimal_unsat import is_minimally_unsat, is_saturated
>>> g: MHGraph = mhgraph([[1], [1, 2], [1, 2]])
>>> is_minimally_unsat(g), is_saturated(g)
(True, True)
>>> h: MHGraph = mhgraph([[1], [1, 2], [2]])
>>> is_minimally_unsat(h), is_saturated(h)
(True, False)

```

The graph `h` is not saturated, because adding vertex 2 to its edge `(1)` leaves it
unsatisfiable.

A graph is *witness-saturated* if some CNF on it is saturated: minimally unsatisfiable, and
satisfiable once a literal of one of its variables is added to any clause that lacks it. A saturated graph is always witness-saturated.
The other direction fails:

```pycon
>>> from graphsat.minimal_unsat import is_witness_saturated
>>> w: MHGraph = mhgraph(
...     [[1, 2], [3, 4], [3, 4], [1, 3, 4], [1, 3, 4], [1, 2, 3, 4], [1, 2, 3, 4]]
... )
>>> is_witness_saturated(w), is_saturated(w)
(True, False)

```

## Rewrite graphs

[`make_tree`][graphsat.operations.make_tree] applies the
[reduction rules](theory.md#rewriting-a-graph) until none fits. The root is satisfiable exactly if every
leaf is. Here the triangle becomes a double edge, and then a loop, which is satisfiable:

```pycon
>>> from graphsat.operations import make_tree
>>> tree: list[str] = str(make_tree(triangle)).splitlines()
>>> len(tree)
3
>>> [leaf.graph.total() for leaf in make_tree(triangle).leaves]
[1]

```

To check a rule of your own, compare two graphs with
[`graph_equisat_mod_sphr`][graphsat.operations.graph_equisat_mod_sphr]. If it returns `True`, you can
replace one with the other inside a larger graph:

```pycon
>>> from graphsat.operations import graph_equisat_mod_sphr, graph_or
>>> graph_equisat_mod_sphr(graph_or(mhgraph([[2]]), mhgraph([[3]])), mhgraph([[2, 3]]))
True

```

If the check fails, the result counts as false and says why. Here one copy of an edge is compared
with two copies:

```pycon
>>> from graphsat.operations import NotEquisat
>>> failure: NotEquisat = graph_equisat_mod_sphr(mhgraph([[2, 3]]), mhgraph([[2, 3], [2, 3]]))
>>> bool(failure)
False
>>> failure.side
<Side.GRAPH2: 'graph2'>

```

`failure.side` says that the problem is a CNF of the second graph. That CNF is
`failure.counterexample.cnf`, and no CNF of the first graph implies it. For each CNF of the first
graph, `failure.counterexample.assignments` gives an assignment that makes the CNF of the second
graph false, while the CNF of the first graph can still be true.

## Compare graphs

[`isomorphism_search`][graphsat.morphism.isomorphism_search] says whether two graphs are the same up to the
names of their vertices, and gives a renaming. [`subgraph_search`][graphsat.morphism.subgraph_search] looks
for one graph inside another. Both return a pair: the answer, and the renaming or `None`:

```pycon
>>> from graphsat.morphism import isomorphism_search, subgraph_search
>>> isomorphism_search(triangle, mhgraph([[4, 5], [5, 6], [4, 6]]))[0]
True
>>> subgraph_search(triangle, complete, return_all=False)[0]
True
>>> subgraph_search(complete, triangle, return_all=False)
(False, None)

```

[`unique_upto_isom`][graphsat.morphism.unique_upto_isom] keeps one graph of each kind:

```pycon
>>> from graphsat.morphism import unique_upto_isom
>>> list(unique_upto_isom([mhgraph([[1, 2]]), mhgraph([[3, 4]]), mhgraph([[1]])]))
[(1, 2)¹, (1)¹]

```

These searches try every renaming, so they are slow for graphs with many vertices.
