# Agent instructions

How to work on `graphsat`. These rules apply to every change, whoever or
whatever makes it.

`graphsat` is an application: people run the `graphsat` command more often than they import
it. Lead with the command in the README and the docs.

## Workflow

- One pull request per change.
- After every change, run these three in this order, and fix each before moving on:

  ```shell
  just lint       # ruff check (docstring and annotation rules), ruff format --check,
                  # and the variable-annotation check
  just typecheck  # ty only
  just test       # pytest on Python 3.11 and 3.14, fails below 100% coverage
  ```

  Keep `lint` and `typecheck` as separate recipes. If `just` is missing, install
  it with `uv tool install rust-just`. `just fmt` applies ruff's fixes and
  formatting. Tests need the `minisat` and `nauty` programs (`sudo apt-get install minisat nauty`).
- Test only the oldest and newest supported Python versions (3.11 and 3.14),
  locally and in CI.
- To run a subset of tests, pass `--no-cov`, for example
  `uv run pytest tests/test_graph.py --no-cov`.
- If a change matters to people who use the package, add an entry under "Unreleased" in
  `CHANGELOG.md`, in the same pull request. Write it for a reader who doesn't know the code.
- Every merge to `main` releases a new patch version automatically, unless it only changes
  `data/`. The release moves the "Unreleased" entries to a section for the new version
  (`scripts/changelog.py`). For a minor or major release, run `just bump minor` (or `major`) and
  merge that PR.
- `normal-form` is always installed from PyPI. Never point it at a git commit or a local path,
  not even for a short time. If a change needs an unreleased version, wait for the release.
- Each kind of file has one place. All code follows the same rules, so don't add a folder for
  experiments or old code, and don't exclude a file from a check.
  - `src/graphsat/` is the package, with all code that works on graphs. That includes the searches
    for unsatisfiable graphs, which `src/graphsat/__main__.py` runs.
  - `data/` holds the results of the searches. It has no code, and is not published on PyPI.
  - `tests/` has one test file per module.
  - `benchmarks/` times the package.
  - `docs/` is the website.
  - `scripts/` helps with releases, and `stubs/` has types for packages that lack them.
- For a change that may affect speed, run `just bench-compare` and put its table in the pull
  request. Add a benchmark to `benchmarks/` for new code that is likely to be slow. See
  `docs/performance.md`.

## Code

- Every module, class and function outside `tests/` has a
  Google-style docstring. ruff enforces this for public names only.
- Prefer small functions composed with `map`, `filter` and `itertools` over
  classes, as the README's Principles section describes.
- Avoid boolean blindness: a bare `True` or `False` at a call site must say
  what it means.
  - Every `bool` parameter is keyword-only (after `*`), in public and private
    functions alike, so calls read `decompose(g, hyperbolic_only=True)`, never
    `decompose(g, True)`. ruff's `FBT` rules enforce this. Tests may take positional bools (pytest passes
    parametrized values by name) and may pass them to check that they are refused.
    Add a test that a new public `bool` option is keyword-only.
  - When a value has more than two cases, or a `bool` would hide what it stands
    for, use an `Enum`, a `Literal` or a named type instead.
  - Where the bool is the data itself, such as a known sat status passed to
    `operations.satg`, silence `FBT001` on that line with a `noqa` that says why.
- Annotate every variable, parameter and return type, everywhere: the library,
  tests, benchmarks, scripts and docs. This is enforced, and ty checks the types:
  - ruff's `ANN` rules require annotated parameters and return types (tests
    return `-> None`).
  - `Any` is banned outside `stubs/`, also inside types such as `list[Any]` (ruff's
    `TID251`). Name the type, or use `object` for "anything".
  - `tests/test_variable_annotations.py` (run by `just lint` and
    `just test`) requires every name bound by `=` to be annotated where it is
    first assigned in its scope: `x: int = 1`. For tuple unpacking, declare the
    names first (`head: str` and `rest: list[str]` on their own lines, then
    `head, *rest = ...`). Type aliases use `X: TypeAlias = ...`.
  - Exempt, because Python can't annotate them where they are bound: `for`
    targets, comprehension variables, `with ... as`, `except ... as`, `:=`,
    `match` captures, lambda parameters and `_`. Also exempt: Enum members,
    which must not be annotated, and `NewType`/`TypeVar` definitions.
- No new `# pragma: no cover` to reach coverage. `if __name__ == "__main__":`
  blocks are excluded from coverage already.

## Spelling

- Use American spelling in code, comments and docs: "color", "behavior", "center".

## Tests

- Test public behavior and invariants.
- 100% line and branch coverage is enforced on every run, for all Python code in the
  repository: the package, the scripts, the benchmarks, the docs' figures and the tests
  themselves. New code needs a test for every branch. The tests also run each benchmark once,
  without timing it.
- Tests never write to `data/`. Pass a temporary folder instead: `main(["--data", str(tmp_path), ...])`.
  The `threads` fixture lets coverage see what a process pool runs.
- Consider a [Hypothesis](https://hypothesis.readthedocs.io/) property first
  for every new test. Use fixed examples only when a property doesn't fit:
  too slow per example, or a fixed table that reads better.
- `tests/conftest.py` registers the `st.from_type` strategies for `Graph`, `HGraph` and
  `MHGraph`, and the Hypothesis profiles. `st.from_type` can't draw positive vertices or
  simple edges, so import `vertex_strategy` and `edge_strategy` instead.
- To test anything about satisfiability, draw from `small_mhgraphs` and compare with
  `is_satisfiable`, both in `tests/conftest.py`. It shares no code with graphsat's satcheckers
  and calls no solver.
- A new rule in `operations.KNOWN_RULES` is tested by itself: the tests glue every rule to
  random graphs, and check that rewriting keeps satisfiability.
- Cap a slow property at a share of the profile's examples, such as
  `settings(max_examples=max(10, settings().max_examples // 10))`, not at a
  fixed number. A fixed number would also cap the thorough profile.
- Search harder with `uv run pytest --no-cov --hypothesis-profile=thorough`
  (5,000 examples per property).
- Warnings are errors in tests (`filterwarnings = ["error"]`).

## Docs

- `README.md` is the single source for the docs home page (`docs/index.md` includes it, except
  the banner, which it replaces with one that follows the site's light or dark switch), and
  `CHANGELOG.md` for the changelog page.
- Write simple, modest sentences that stay true over time. Don't compare the package with
  others or quote download counts.
- A new module needs a page: run `just _write_md` and add it to the API Reference in
  `mkdocs.yml`. CI builds the docs with `mkdocs build --strict`, which fails on a link to a
  heading or a function that doesn't exist.
- Examples in the README and the guide pages are tested by `tests/test_docs.py`: `python` blocks
  are run, and `pycon` blocks (with `>>>`) also have their output checked. Add a new page with
  examples to `PAGES` there. Annotate variables in them too.
- `docs/assets/figures/generate.py` draws the figures. After you change it, run `just figures`
  and commit the SVG files. A test fails if they are out of date. Math in figures uses the
  glyphs in `tex-glyphs.json`, and the colors of `docs/stylesheets/figures.css` work in both
  light and dark mode.
- A plot of an unsatisfiable CNF always has its unsatisfiable core highlighted. `generate.py`
  does this by itself for the CNFs in `PLOTS`.

## Contributions

Outside contributions come as issues only. See [CONTRIBUTING.md](CONTRIBUTING.md).
