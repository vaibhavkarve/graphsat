# Performance

This page is for people who are changing graphsat.

The `benchmarks/` folder holds [pytest-benchmark](https://pytest-benchmark.readthedocs.io/)
benchmarks. They exist to answer one question: **did this change make anything faster or
slower?** Nothing is stored between runs, so there is no history of results. Instead, each
comparison times two versions on the same machine: the *base* (the version you compare against)
and your change.

## Running the benchmarks

```shell
just bench                 # time everything once (about 40 seconds)
just bench "-k decompose"  # only the benchmarks whose names match
just bench-compare         # compare the working tree against origin/main
just bench-compare 0.2.0 --threshold 0.1   # against another ref, flag changes over 10%
```

`just bench-compare` works in four steps:

1. It checks out the base ref in a temporary git worktree.
2. It runs the working tree's benchmarks against the base's library code.
3. It runs the same benchmarks against the working tree's library code.
4. It prints a Markdown table that compares the two.

Uncommitted changes are included on the working-tree side. Both sides run the same benchmark
files, so if a benchmark uses a function that the base lacks, it is reported as *new*.

Each benchmark is compared by its fastest round, because that number is the least affected by
other programs on the machine. A change counts as *slower* or *faster* only when it is more
than the threshold (default 20%). Anything smaller is treated as noise.

The iteration order of a set depends on Python's string hashing, and some reductions take very
different times for different orders. So both recipes set `PYTHONHASHSEED=0`. If you
run `pytest benchmarks --benchmark-enable` by hand, set it too.

## In CI

The ordinary tests run every benchmark once, without timing it. So a benchmark that stops working
fails the tests.

The *Benchmarks* workflow runs `just bench-compare` on every pull request that touches the
library, the benchmarks or the dependencies. It writes the table to the job summary and adds a
warning for each regression. Shared GitHub runners are noisy, so the job never fails a pull
request. If you see a warning, run the comparison again on your own machine.

## What is measured

| File | Benchmarks |
| --- | --- |
| `test_bench_mhgraph.py` ([`mhgraph`](mhgraph.md)) | building a graph, its weight, vertex degrees, and the link and sphere of a vertex |
| `test_bench_translation.py` ([`translation`](translation.md)) | listing the CNFs on a graph, the brute-force, PySAT, disjoint and MiniSat satcheckers side by side, and simplifying a path |
| `test_bench_morphism.py` ([`morphism`](morphism.md)) | searching for a subgraph or an isomorphism, and removing isomorphic copies |
| `test_bench_operations.py` ([`operations`](operations.md), [`graph_collapse`](graph_collapse.md)) | the disjunction of two graphs, comparing and grouping CNFs, and applying the reduction rules |
| `test_bench_graph_rewrite.py` ([`graph_rewrite`](graph_rewrite.md)) | `decompose` and `local_rewrite` |
| `test_bench_minimal_unsat.py` ([`minimal_unsat`](minimal_unsat.md)) | checking whether a graph is minimally unsatisfiable, saturated or witness-saturated |

The graphs are small, well-known ones, such as the [butterfly](theory.md), and random ones. A
seeded generator in `benchmarks/instances.py` makes the random graphs, so every run times the
same graphs. Some functions remember their results. The benchmarks clear those before each
call, so that every round does the full work.

## Adding a benchmark

Add a `test_*` function to a file in `benchmarks/`. The function takes the `benchmark` fixture,
and it should build its input outside the timed call:

```python
@pytest.mark.benchmark(group="my_function")
@pytest.mark.parametrize("m", [10, 50])
def test_my_function(benchmark: BenchmarkFixture, m: int) -> None:
    benchmark(my_function, random_mhgraph(5, m, 3))
```

A comparison runs the whole suite twice. To keep comparisons quick, keep the suite under about
a minute.
