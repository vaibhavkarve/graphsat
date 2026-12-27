# Theory

This page explains the ideas behind graphsat: which graphs it works with, what it means for a graph
to be satisfiable, and how rewriting a graph helps to find out.

## From CNFs to graphs

A formula in [conjunctive normal form](https://mathworld.wolfram.com/ConjunctiveNormalForm.html),
or a **CNF**, is an "and" of clauses. Each clause is an "or" of variables and negated variables. The
[theory page of normal-form](https://vaibhavkarve.github.io/normal-form/theory/) explains these
terms.

To get the graph of a CNF, make a vertex of each variable and an edge of each clause. The edge joins
the variables of the clause, and ignores which of them were negated. So many CNFs share the same
graph.

We write $\pi$ for this map, so $\pi(x)$ is the graph of the CNF $x$. In the other direction,
$\pi^{-1}(G)$ is the set of all CNFs on a graph $G$:

$$\pi^{-1}(G) = \{x : \text{CNF} \mid \pi(x) = G\}$$

<figure class="fig">
--8<-- "docs/assets/figures/cnf-to-graph.svg"
<figcaption><strong>Figure 1. Two CNFs, one graph.</strong> The negations are ignored, so both CNFs give the same triangle.</figcaption>
</figure>

Here are [plots](https://vaibhavkarve.github.io/normal-form/plots/) of the two CNFs, with variables 1
to 3 as the letters a to c:

<figure class="fig">
<div class="plots">
<div>
<p>First CNF</p>
--8<-- "docs/assets/figures/plot-triangle-1.svg"
</div>
<div>
<p>Second CNF</p>
--8<-- "docs/assets/figures/plot-triangle-2.svg"
</div>
</div>
<figcaption><strong>Figure 2. Same places, different signs.</strong> Each row has tiles in the columns of the two vertices that its edge joins.</figcaption>
</figure>

## Multi-hypergraphs

A clause can have one variable, or more than two. Two clauses can have the same variables with
different negations. So the graphs of CNFs are more general than simple graphs. They are
**multi-hypergraphs**:

- An edge can join any number of vertices. It is then called a **hyperedge**. An edge on one vertex
  is a **loop**.
- An edge can occur more than once. The number of times is its **multiplicity**.
- An edge can't contain the same vertex twice.

<figure class="fig">
--8<-- "docs/assets/figures/multi-hypergraph.svg"
<figcaption><strong>Figure 3. A multi-hypergraph.</strong> It has a loop, an edge of multiplicity two, and a hyperedge on the vertices 2, 3 and 4.</figcaption>
</figure>

graphsat calls a multi-hypergraph a [`MHGraph`][graphsat.mhgraph.MHGraph], and each of its edges a
`HEdge`. These are the `Graph` and `Edge` of
[multihypergraph](https://vaibhavkarve.github.io/multihypergraph/) with integer vertices. graphsat
prints an edge with its multiplicity as a small raised number:

```pycon
>>> from graphsat.mhgraph import mhgraph
>>> mhgraph([[1], [1, 2], [1, 2], [2, 3, 4]])
(1)¹,(1, 2)²,(2, 3, 4)¹

```

## Satisfiable graphs

A CNF is **satisfiable** if some choice of true and false for its variables makes it true. A graph $G$
is **satisfiable** if

- there is at least one CNF on it, so $\pi^{-1}(G)$ is not empty, and
- *every* CNF in $\pi^{-1}(G)$ is satisfiable.

So one unsatisfiable CNF is enough to make a graph unsatisfiable. Deciding whether a graph is
satisfiable is the **GraphSAT** problem.

An edge on $n$ vertices has $2^n$ choices of negations, and so $2^n$ possible clauses. An edge of
multiplicity $m$ stands for $m$ different clauses. If $m$ is more than $2^n$, there is no CNF on the
graph. Such a graph is called **over-saturated**, and it is unsatisfiable. In total, a graph has

$$\prod_{\text{edges}} \binom{2^n}{m}$$

CNFs. This number grows fast, so trying them all is only possible for small graphs.

### The smallest unsatisfiable graphs

The triangle is satisfiable, but the complete graph on four vertices is not. Here is an
unsatisfiable CNF on it:

<figure class="fig">
--8<-- "docs/assets/figures/plot-k4.svg"
<figcaption><strong>Figure 4. An unsatisfiable CNF on the complete graph.</strong> One of a and b must be true, and one of c and d must be true. But the other four clauses forbid every such pair.</figcaption>
</figure>

The complete graph has 4096 CNFs, and only 48 of them are unsatisfiable:

```pycon
>>> from normal_form.sat import cnf_pysat_satcheck
>>> from graphsat.mhgraph import MHGraph
>>> from graphsat.translation import cnfs_from_mhgraph
>>> complete: MHGraph = mhgraph([[1, 2], [1, 3], [1, 4], [2, 3], [2, 4], [3, 4]])
>>> answers: list[bool] = [bool(cnf_pysat_satcheck(x)) for x in cnfs_from_mhgraph(complete)]
>>> len(answers), answers.count(False)
(4096, 48)

```

Four small graphs decide the matter for all simple graphs. A simple graph is unsatisfiable exactly
if it contains one of them as a
[topological minor](https://en.wikipedia.org/wiki/Graph_minor#Topological_minors), which means that
some edges may be replaced with longer paths. This is the main result of our
[paper on 2-CNFs](https://doi.org/10.1016/j.dam.2019.12.017).

<figure class="fig">
--8<-- "docs/assets/figures/unsat-graphs.svg"
<figcaption><strong>Figure 5. The four minimal unsatisfiable simple graphs.</strong> In the book, three triangles share the edge between 1 and 2.</figcaption>
</figure>

This result is about simple graphs only. The [`graphsat` command](search.md)
searches for unsatisfiable graphs with hyperedges on three vertices.

## Minimal unsatisfiable CNFs and graphs

A CNF is **minimally unsatisfiable** if the CNF is unsatisfiable, and removing any one clause makes
it satisfiable. In the same way, a graph is a **minimal unsatisfiable graph** if the graph is
unsatisfiable, and removing any one edge makes it satisfiable. For an edge of multiplicity two or
more, removing the edge means removing one copy of it.

The two notions of minimality are related by the following theorem.

!!! abstract "Theorem"
    A graph $G$ is a minimal unsatisfiable graph exactly if some CNF on $G$ is unsatisfiable, and
    **every** unsatisfiable CNF on $G$ is minimally unsatisfiable.

So every minimal unsatisfiable graph is the $\pi$-image of a minimally unsatisfiable CNF. But one
such CNF is not enough to make a graph minimal.

### Proof

First, let $G$ be a minimal unsatisfiable graph. A minimal unsatisfiable graph is never
over-saturated, because an over-saturated graph stays unsatisfiable after we remove one copy of its
most repeated edge. So some CNF on $G$ is unsatisfiable. Take any such CNF $x$, and suppose that
$x$ stays unsatisfiable after we remove one of its clauses. The remaining clauses form a CNF whose
graph is $G$ with one edge removed. That smaller graph is then unsatisfiable, so $G$ was not
minimal. Hence $x$ is minimally unsatisfiable.

Second, suppose that some CNF on $G$ is unsatisfiable, but $G$ is not minimal. Then we can remove
one edge $e$ from $G$, and the smaller graph is still unsatisfiable. Take an unsatisfiable CNF $y$
on the smaller graph. $G$ has room for one more clause on $e$, so we can add to $y$ a clause on $e$
that $y$ does not have. The result is a CNF on $G$ that is unsatisfiable, but not minimally
unsatisfiable.

The proof uses only one fact about unsatisfiability: adding clauses to an unsatisfiable CNF leaves
the CNF unsatisfiable. So the theorem also holds for any other property of CNFs that adding clauses
keeps, with "minimal" defined in the same way.

### Three kinds of unsatisfiable graphs

The theorem sorts unsatisfiable graphs by how many of their unsatisfiable CNFs are minimally
unsatisfiable:

| Unsatisfiable CNFs that are minimal | The graph is | Example |
| --- | --- | --- |
| All of them | A minimal unsatisfiable graph | $(a)^2$ |
| Some of them | Not minimal | $(ab)\,(ac)^2\,(bc)^2$ |
| None of them | Not minimal | $(ab)\,(abc)^7$ |

Here $(ac)^2$ is an edge between $a$ and $c$ of multiplicity two.

#### Some of them

This minimally unsatisfiable CNF has the graph $(ab)\,(ac)^2\,(bc)^2$:

$$x = (a \vee b) \wedge (\neg a \vee c) \wedge (\neg b \vee c) \wedge (\neg a \vee \neg c) \wedge (\neg b \vee \neg c)$$

The graph is still not minimal. If we remove the edge between $a$ and $b$, then the graph stays
unsatisfiable. This CNF on the smaller graph shows why, since both values of $c$ lead to a
contradiction:

$$(a \vee c) \wedge (\neg a \vee c) \wedge (b \vee \neg c) \wedge (\neg b \vee \neg c)$$

<figure class="fig">
--8<-- "docs/assets/figures/not-minimal.svg"
<figcaption><strong>Figure 6. An edge to spare.</strong> Vertices 1, 2 and 3 stand for a, b and c.</figcaption>
</figure>

The same facts in Python, with the variables 1, 2 and 3:

```pycon
>>> from normal_form.cnf import Cnf, cnf
>>> from graphsat.translation import mhgraph_from_cnf, mhgraph_pysat_satcheck
>>> x: Cnf = cnf([[1, 2], [-1, 3], [-2, 3], [-1, -3], [-2, -3]])
>>> bool(cnf_pysat_satcheck(x))
False
>>> all(cnf_pysat_satcheck(cnf(x - {clause})) for clause in x)
True
>>> mhgraph_from_cnf(x)
(1, 2)¹,(1, 3)²,(2, 3)²

>>> bool(mhgraph_pysat_satcheck(mhgraph([[1, 3], [1, 3], [2, 3], [2, 3]])))
False

```

#### None of them

A CNF on $(ab)\,(abc)^7$ has seven of the eight clauses on $a$, $b$ and $c$, so only one
assignment satisfies those seven. The CNF is unsatisfiable if the clause on $ab$ is false under that
assignment. The clause on $ab$ then also rules out a second assignment, which differs only in $c$.
So one of the seven clauses can be removed, and no unsatisfiable CNF on this graph is minimal:

```pycon
>>> from graphsat.translation import cnfs_from_mhgraph
>>> seven: MHGraph = mhgraph([[1, 2]] + [[1, 2, 3]] * 7)
>>> unsat: list[Cnf] = [y for y in cnfs_from_mhgraph(seven) if not cnf_pysat_satcheck(y)]
>>> len(unsat)
8
>>> any(all(cnf_pysat_satcheck(cnf(y - {clause})) for clause in y) for y in unsat)
False

```

## Rewriting a graph

Some parts of a graph can be made smaller without changing whether it is satisfiable. For example,
take a vertex 1 that is only in the edges (1, 2) and (1, 3). Its two clauses contain 1 or its
negation:

- If both clauses have the same sign for 1, then one value of 1 makes both true.
- If the signs differ, the clauses are $(1 \vee x) \wedge (\neg 1 \vee y)$. Some value of 1 makes
  both true exactly if $x \vee y$ is true.

So vertex 1 is not needed. An edge between 2 and 3 can replace it. This is called **smoothing**.

<figure class="fig">
--8<-- "docs/assets/figures/smoothing.svg"
<figcaption><strong>Figure 7. Smoothing.</strong> The rest of the graph, which may touch vertices 2 and 3 but not 1, stays the same.</figcaption>
</figure>

graphsat knows a list of such [reduction rules][graphsat.operations.KNOWN_RULES]. A rule can give more
than one graph. Then the original is satisfiable exactly if all of them are. Each rule removes vertex
1, and applies if no other edge contains it:

```pycon
>>> from graphsat.operations import KNOWN_RULES
>>> for rule in KNOWN_RULES:
...     print(rule.graph, "becomes", " and ".join(str(child.graph) for child in rule.children))
(1, 2)¹,(1, 3)¹ becomes (2, 3)¹
(1, 2, 3)¹,(1, 2, 4)¹ becomes (2, 3, 4)¹
(1, 2)¹,(1, 2, 3)¹ becomes (2, 3)¹
(1, 2)¹,(1, 3)¹,(1, 2, 3)¹ becomes (2)¹ and (3)¹
(1, 2, 3)¹,(1, 2, 4)¹,(1, 3, 4)¹ becomes (2, 3)¹ and (2, 4)¹ and (3, 4)¹
(1, 4)¹,(1, 2, 3)¹ becomes (2, 3, 4)¹
(1, 2)¹,(1, 3)¹,(1, 2, 3)² becomes (2, 3)³
(1, 2)² becomes (2)¹
(1, 2)³ becomes (2)¹
(1, 2)⁴ becomes (2)²
(1, 2, 3)² becomes (2, 3)¹
(1, 2, 3)³ becomes (2, 3)¹
(1, 2, 3)⁴ becomes (2, 3)²
(1, 2, 3)⁵ becomes (2, 3)²
(1, 2, 3)⁶ becomes (2, 3)³
(1, 2, 3)⁷ becomes (2, 3)³
(1, 2, 3)⁸ becomes (2, 3)⁴

```

The tests of graphsat check each rule: they add random edges around it, and compare the graphs before
and after by brute force.

### The butterfly, step by step

The rules are enough to show that the butterfly is unsatisfiable. They turn it into two loops at one
vertex. Two loops stand for the clauses $3$ and $\neg 3$, which can't both be true.

<figure class="fig">
--8<-- "docs/assets/figures/butterfly-reduction.svg"
<figcaption><strong>Figure 8. Reducing the butterfly.</strong> Two smoothing steps each leave a double edge. Then each double edge becomes a loop.</figcaption>
</figure>

[`make_tree`][graphsat.operations.make_tree] does this, and shows every step:

```pycon
>>> from graphsat.operations import make_tree
>>> print(make_tree(mhgraph([[1, 2], [1, 3], [2, 3], [3, 4], [3, 5], [4, 5]])).leaves[0].graph)
(3)²

```

The rules don't reduce every graph. None of them applies to the complete graph on four vertices,
because each of its vertices is in three edges.

### Splitting at a vertex

[`decompose`][graphsat.graph_rewrite.decompose] works on every graph. It picks a vertex $v$ and
splits the other ends of its edges into two parts in every possible way: those where $v$ occurs
as it is, and those where it is negated. For $v$ to have a value that works, all clauses of at least one part must be
true without it. So the question about the graph becomes questions about smaller graphs, without $v$.

This is the **local rewriting theorem** of our [paper on GraphSAT](https://arxiv.org/abs/2105.11390).
For a graph $g$ and a vertex $v$ in at least two edges, it says

$$g \;\sim \bigcup_{h_1 \wedge h_2 \,=\, \mathrm{link}(g, v)} (h_1 \vee h_2) \wedge \mathrm{rest}(g, v)$$

The parts of this equation are:

- $\sim$ means that both sides are satisfiable, or neither is.
- $\mathrm{link}(g, v)$ has the edges at $v$, with $v$ taken out of each
  ([`link`][graphsat.mhgraph.link]).
- $\mathrm{rest}(g, v)$ has the edges that don't touch $v$ ([`sphr`][graphsat.mhgraph.sphr]).
- $h_1$ and $h_2$ are the two parts of the link. Neither is empty, and the union runs over every way
  to choose them.
- $h_1 \vee h_2$ is the set of all CNFs that are the "or" of a CNF on $h_1$ and a CNF on $h_2$. In the
  same way, $\wedge$ joins two CNFs with "and".

Smoothing is the smallest case. If vertex 1 is only in the edges 12 and 13, then its link has the two
loops 2 and 3. There is one way to split them, and the "or" of a loop at 2 and a loop at 3 is the edge
23.
