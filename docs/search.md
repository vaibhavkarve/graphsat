# Searching for unsatisfiable graphs

graphsat can look at every graph of a given size, and keep the ones that are unsatisfiable. This page
shows how to run such a search with the `graphsat` command, and what is in the
[`data/` folder](https://github.com/vaibhavkarve/graphsat/tree/main/data) of the repository. For what
unsatisfiable means here, see [Theory](theory.md#satisfiable-graphs).

## Two words

- A **suspect** is a graph that might be unsatisfiable, so the search checks it.
- A **criminal** is a graph that is unsatisfiable, and that has none of the
  [known criminals][graphsat.criminals.KNOWN_CRIMINALS] as a subgraph.

## Install

graphsat needs Python 3.11 or newer. Install the command with [uv](https://docs.astral.sh/uv/):

```shell
uv tool install graphsat
```

`pipx install graphsat` works too. To run it once without installing it, write `uvx graphsat` in
place of `graphsat`.

## Run a search

The first step needs [nauty](https://pallini.di.uniroma1.it/), a program that lists graphs. Install it
with `sudo apt-get install nauty` or `brew install nauty`. Then this command runs a whole search:

```shell
graphsat all 5 3 8 Mixed Uni
```

It checks the graphs with 5 vertices and with 3 to 7 edges. The five arguments are:

| Argument | Meaning |
| --- | --- |
| `5` | The number of vertices |
| `3 8` | The range of the number of edges. The upper end is not included. |
| `Mixed` or `Pure` | Edges of size 2 and 3, or of size 3 only |
| `Uni` or `Multi` | Whether an edge may occur more than once: no, or yes |

The results go to the folder `data/5_3_8_Mixed_Uni/`, inside the folder where you run the command. To
put them somewhere else, write `graphsat --data FOLDER all ...`. There is also a command for each step,
with the same arguments:

| Command | What it does | File |
| --- | --- | --- |
| `suspects` | Lists the graphs to check, one of each kind [up to isomorphism](user-guide.md#compare-graphs) | `suspects.dat` |
| `criminals` | Keeps the criminals | `criminals.dat` |
| `reduce-criminals` | Makes them smaller with the [reduction rules](theory.md#rewriting-a-graph) | `criminals_reduced.dat` |
| `readable-criminals` | Names the triangles, tetrahedra and other shapes in them | `criminals_reduced_human.dat` |

A step reads the file of the step before it, and stops if that file is empty.

No file holds a graph that has no CNF on it, such as one edge five times: an edge between two vertices
has only four distinct clauses.

Two more commands work on the whole `data/` folder. `triangulations` reads a file that is in the
repository and not in the installed program, so run it in a copy of the repository, or point `--data`
at its `data/` folder.

- `graphsat combine-criminals` merges the results of all searches into `criminals_combined.dat`.
- `graphsat triangulations` checks the triangulations of surfaces in `triangulations.dat`. One of them
  can take more than a minute.

## Search from Python

The same steps are functions. A suspect is connected, and each of its vertices is in at least two
edges. This gives the suspects on three vertices with three edges of size 2 or 3:

```pycon
>>> from graphsat.suspects import Search, generate_suspects
>>> search: Search = Search(3, min_edges=3, max_edges=4, sizes="Mixed", repeats="Uni")
>>> for suspect in generate_suspects(search):
...     print(suspect)
(1, 2)¹,(1, 3)¹,(2, 3)¹
(1, 2)¹,(1, 3)¹,(1, 2, 3)¹

```

[`criminal_status`][graphsat.criminals.criminal_status] checks one suspect, and
[`find_criminals`][graphsat.criminals.find_criminals] checks many in parallel.
[`reduce_criminal`][graphsat.criminals.reduce_criminal] makes a criminal smaller:

```pycon
>>> from graphsat.criminals import criminal_status, reduce_criminal
>>> from graphsat.mhgraph import MHGraph, mhgraph
>>> butterfly: MHGraph = mhgraph([[1, 2], [1, 3], [2, 3], [3, 4], [3, 5], [4, 5]])
>>> criminal_status(butterfly)
'criminal'
>>> [len(g) for g in reduce_criminal(butterfly)]  # A single edge, which occurs twice.
[1]

```

[`has_unsat_subgraph`][graphsat.criminals.has_unsat_subgraph] shows which known criminal is inside a
graph, and where. Here it is two loops at one vertex, and vertex 1 of the criminal is vertex 2 of the
graph:

```pycon
>>> from graphsat.criminals import KNOWN_CRIMINALS, UnsatSubgraph, has_unsat_subgraph
>>> two_loops: MHGraph = mhgraph([[2], [2], [2, 3]])
>>> found: UnsatSubgraph | None = has_unsat_subgraph(two_loops, KNOWN_CRIMINALS)
>>> print(found.criminal, found.morphism)
(1)² {1: 2}

```

[`readable`][graphsat.shapes.readable] names the shapes in a graph:

```pycon
>>> from graphsat.shapes import readable
>>> readable(butterfly)
'Tri(1, 2, 3) + Tri(3, 4, 5)'

```

## Some criminals

These graphs are unsatisfiable. An edge is written as its vertices, so 12 is the edge between 1 and 2.

| Graph | Edges |
| --- | --- |
| Four copies of one edge | 12, 12, 12, 12 |
| Two double edges | 12, 12, 23, 23 |
| Complete graph | 12, 13, 14, 23, 24, 34 |
| Butterfly | 12, 13, 23, 34, 35, 45 |
| Bowtie | 12, 13, 23, 34, 45, 46, 56 |
| Book | 12, 13, 14, 15, 23, 24, 25 |
| Four tetrahedra that share a face | 123, 124, 134, 234, 125, 135, 235, 126, 136, 236, 127, 137, 237 |
| A graph on six vertices | 123, 124, 126, 135, 145, 156, 235, 245, 256, 346 |
