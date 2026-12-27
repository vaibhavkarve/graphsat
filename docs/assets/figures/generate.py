"""Draw the figures of the docs' guide pages as SVG files, next to this script.

Run it with ``just figures``. The pages include the SVG files inline, so the figures take
their fonts from the site and their colors from ``docs/stylesheets/figures.css``, in light
and in dark mode. The building blocks are the same as those of normal-form's docs.

Every figure is 400 units wide, about the width of a phone. So text of 13.5 units is
still about 12 pixels tall there, and larger on a computer.
"""

import io
import json
import math
import re
from collections.abc import Callable, Mapping, Sequence
from functools import partial
from pathlib import Path
from typing import TypeAlias

import matplotlib
from normal_form import plotting, trace
from normal_form.cnf import Bool, Cnf, Lit, cnf
from normal_form.oracle import is_satisfiable
from normal_form.sat import UnsatCnf

HERE: Path = Path(__file__).resolve().parent
WIDTH: int = 400
Point: TypeAlias = tuple[float, float]


# Building Blocks
# ===============
def svg(height: int, label: str, *parts: str) -> str:
    """Wrap SVG elements in an ``<svg>`` with a description for screen readers."""
    body: str = "\n".join(parts)
    return (
        f'<svg viewBox="0 0 {WIDTH} {height}" role="img" aria-label="{label}" '
        f'xmlns="http://www.w3.org/2000/svg">\n{body}\n</svg>\n'
    )


def text(x: float, y: float, words: str, css: str = "", anchor: str = "middle") -> str:
    """Draw a line of text that is centered vertically on ``y``."""
    return f'<text x="{x:g}" y="{y + 5:g}" text-anchor="{anchor}" class="{css}">{words}</text>'


def rect(x: float, y: float, width: float, height: float, css: str, radius: int = 6) -> str:
    """Draw a rectangle with rounded corners."""
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" '
        f'rx="{radius}" class="{css}"/>'
    )


def path(points: Sequence[Point], css: str = "edge") -> str:
    """Draw straight lines from each point to the next."""
    steps: str = " L".join(f"{x:g} {y:g}" for x, y in points)
    return f'<path d="M{steps}" class="{css}"/>'


def circle(x: float, y: float, radius: float, css: str) -> str:
    """Draw a circle."""
    return f'<circle cx="{x:g}" cy="{y:g}" r="{radius:g}" class="{css}"/>'


def arrow(*points: Point) -> str:
    """Draw straight lines through the points, with a solid arrowhead at the last one."""
    before: Point
    end: Point
    *_, before, end = points
    angle: float = math.atan2(end[1] - before[1], end[0] - before[0])
    corners: list[str] = [
        f"{end[0] - 9 * math.cos(angle + turn):.1f} {end[1] - 9 * math.sin(angle + turn):.1f}"
        for turn in (0.42, -0.42)
    ]
    neck: Point = (end[0] - 7 * math.cos(angle), end[1] - 7 * math.sin(angle))
    head: str = f"M{end[0]:g} {end[1]:g} L{corners[0]} L{corners[1]} Z"
    return path([*points[:-1], neck]) + f'<path d="{head}" class="head"/>'


# Formulas
# ========
# Formulas are drawn with the glyphs that MathJax uses on the pages, as outlines. So they look
# the same as the math in the text, on every device.
Glyphs: TypeAlias = dict[str, tuple[int, str]]
GLYPHS: dict[str, Glyphs] = {
    weight: {symbol: (width, outline) for symbol, (width, outline) in glyphs.items()}
    for weight, glyphs in json.loads((HERE / "tex-glyphs.json").read_text()).items()
    if weight != "about"
}
SYMBOLS: dict[str, str] = {"|": "∨", "&": "∧", "-": "¬", "~": "≡"}
SPACE: dict[str, int] = {"|": 222, "&": 222, "=": 278, "~": 278}
"""TeX's space on each side of a symbol, in thousandths of an em."""


def layout(symbols: str, css: str = "") -> tuple[float, float, list[tuple[float, str]]]:
    """Return the font size and width of a formula, and the position and outline of glyphs."""
    size: float = 14 if "small" in css else 17
    glyphs: Glyphs = GLYPHS["bold" if "bold" in css else "regular"]
    placed: list[tuple[float, str]] = []
    x: float = 0
    for symbol in symbols:
        width: int
        outline: str
        width, outline = glyphs[SYMBOLS.get(symbol, symbol)]
        space: int = SPACE.get(symbol, 0)
        placed.append((x + space, outline))
        x += width + 2 * space
    return size, x * size / 1000, placed


def formula(x: float, y: float, symbols: str, css: str = "", anchor: str = "middle") -> str:
    """Draw a formula that is centered vertically on ``y``, in TeX's font and spacing.

    ``|`` stands for "or", ``&`` for "and", ``-`` for "not" and ``~`` for "is equivalent to".
    """
    size: float
    width: float
    placed: list[tuple[float, str]]
    size, width, placed = layout(symbols, css)
    left: float = x - width * {"start": 0, "middle": 0.5, "end": 1}[anchor]
    scale: float = size / 1000
    # The digits are 666 units tall, and TeX's y axis points up.
    baseline: float = y + 333 * scale
    glyphs: str = "".join(
        f'<path d="{outline}" transform="translate({start:g} 0)"/>'
        for start, outline in placed
    )
    return (
        f'<g transform="translate({left:.1f} {baseline:.1f}) scale({scale:g} -{scale:g})" '
        f'class="math {css}">{glyphs}</g>'
    )


def chip(x: float, y: float, symbols: str, width: float, css: str = "node") -> str:
    """Draw a clause in a box centered on ``(x, y)``."""
    return rect(x - width / 2, y - 16, width, 32, css) + formula(x, y, symbols)


# Graphs
# ======
def loop(at: Point) -> str:
    """Draw a self-loop as a circle above its vertex."""
    return circle(at[0], at[1] - 19, 14, "edge")


def bent(start: Point, end: Point, bend: float) -> str:
    """Draw an edge as an arc, whose middle is ``bend`` units away from the straight line."""
    dx: float = end[0] - start[0]
    dy: float = end[1] - start[1]
    length: float = math.hypot(dx, dy)
    # A quadratic curve reaches halfway to its control point.
    control: Point = (
        (start[0] + end[0]) / 2 - 2 * bend * dy / length,
        (start[1] + end[1]) / 2 + 2 * bend * dx / length,
    )
    return (
        f'<path d="M{start[0]:g} {start[1]:g} Q{control[0]:.1f} {control[1]:.1f} '
        f'{end[0]:g} {end[1]:g}" class="edge"/>'
    )


def network(
    places: Mapping[int, Point], hedges: Sequence[Sequence[int]], css: str = "blue"
) -> str:
    """Draw a multi-hypergraph.

    Args:
        places: where each vertex goes, by its number.
        hedges: the hyperedges, each as often as its multiplicity. A hyperedge on one
            vertex is a loop, and one on three vertices is a shaded triangle.
        css: the class of the vertices.
    """
    faces: list[str] = []
    edges: list[str] = []
    for hedge in sorted(set(map(tuple, hedges))):
        corners: list[Point] = [places[v] for v in hedge]
        times: int = sum(tuple(h) == hedge for h in hedges)
        if len(corners) == 1:
            edges += [loop(corners[0])]
            if times == 2:
                edges += [circle(corners[0][0], corners[0][1] - 24, 19, "edge")]
        elif len(corners) == 2:
            bends: list[float] = [0] if times == 1 else [-7, 7]
            edges += [bent(corners[0], corners[1], bend) for bend in bends]
        else:
            points: str = " ".join(f"{x:g},{y:g}" for x, y in corners)
            faces.append(f'<polygon points="{points}" class="face"/>')
    dots: list[str] = [
        circle(x, y, 13, f"{css} ring") + formula(x, y, str(name), "on bold")
        for name, (x, y) in places.items()
    ]
    return "".join([*faces, *edges, *dots])


def shifted(places: Mapping[int, Point], x: float, y: float) -> dict[int, Point]:
    """Move a drawing."""
    return {name: (px + x, py + y) for name, (px, py) in places.items()}


BUTTERFLY: dict[int, Point] = {1: (0, 0), 2: (0, 60), 3: (45, 30), 4: (90, 0), 5: (90, 60)}
"""Where the vertices of the butterfly go."""


def unsat_graphs() -> str:
    """Show the four smallest unsatisfiable simple graphs."""
    k4: dict[int, Point] = {1: (0, 74), 2: (90, 74), 3: (45, 0), 4: (45, 47)}
    bowtie: dict[int, Point] = {
        1: (0, 0), 2: (0, 60), 3: (38, 30), 4: (92, 30), 5: (130, 0), 6: (130, 60),
    }  # fmt: skip
    book: dict[int, Point] = {1: (0, 40), 2: (110, 40), 3: (55, 14), 4: (55, 66), 5: (55, 100)}
    return svg(
        306,
        "Four graphs. The complete graph has four vertices, all joined. The butterfly is "
        "two triangles that share a corner. The bowtie is two triangles joined by an edge. "
        "The book is three triangles that share an edge.",
        text(100, 12, "Complete graph", "bold"),
        network(shifted(k4, 55, 46), [(1, 2), (1, 3), (1, 4), (2, 3), (2, 4), (3, 4)]),
        text(300, 12, "Butterfly", "bold"),
        network(shifted(BUTTERFLY, 255, 50), [(1, 2), (1, 3), (2, 3), (3, 4), (3, 5), (4, 5)]),
        text(100, 162, "Bowtie", "bold"),
        network(
            shifted(bowtie, 35, 210),
            [(1, 2), (1, 3), (2, 3), (3, 4), (4, 5), (4, 6), (5, 6)],
        ),
        text(300, 162, "Book", "bold"),
        network(
            shifted(book, 245, 188),
            [(1, 2), (1, 3), (2, 3), (1, 4), (2, 4), (1, 5), (2, 5)],
        ),
    )


def multi_hypergraph() -> str:
    """Show the parts of a multi-hypergraph."""
    places: dict[int, Point] = {1: (52, 84), 2: (166, 84), 3: (286, 46), 4: (286, 122)}
    return svg(
        176,
        "A graph with a loop at vertex 1, a double edge between vertices 1 and 2, and a "
        "shaded triangle, which is one hyperedge, on the vertices 2, 3 and 4.",
        network(places, [(1,), (1, 2), (1, 2), (2, 3, 4)]),
        text(52, 28, "loop", "small muted"),
        text(109, 118, "double edge", "small muted"),
        text(332, 84, "hyperedge", "small muted"),
    )


def not_minimal() -> str:
    """Show the graph of a minimally unsatisfiable CNF, which has an edge to spare."""
    before: dict[int, Point] = {1: (24, 112), 2: (140, 112), 3: (82, 44)}
    after: dict[int, Point] = shifted(before, 236, 0)
    spare: list[tuple[int, int]] = [(1, 3), (1, 3), (2, 3), (2, 3)]
    return svg(
        170,
        "Two unsatisfiable graphs. The first has one edge between vertices 1 and 2, and two "
        "edges from each of them to vertex 3. The second is the first without the edge "
        "between 1 and 2.",
        text(82, 12, "Graph of x", "bold"),
        network(before, [(1, 2), *spare]),
        arrow((178, 78), (222, 78)),
        text(318, 12, "One edge fewer", "bold"),
        network(after, spare),
        text(82, 152, "unsatisfiable", "small muted"),
        text(318, 152, "still unsatisfiable", "small muted"),
    )


def smoothing() -> str:
    """Show the rule that smooths a vertex of degree two."""
    before: dict[int, Point] = {2: (28, 98), 1: (80, 42), 3: (132, 98)}
    after: dict[int, Point] = {2: (268, 98), 3: (372, 98)}
    return svg(
        122,
        "Vertex 1, joined only to vertices 2 and 3, is removed, and an edge between "
        "2 and 3 takes its place.",
        text(80, 10, "Before", "bold"),
        network(before, [(1, 2), (1, 3)]),
        arrow((178, 70), (222, 70)),
        text(320, 10, "After", "bold"),
        network(after, [(2, 3)]),
    )


def butterfly_reduction() -> str:
    """Show how the reduction rules turn the butterfly into a double loop."""
    return svg(
        262,
        "Five steps. The butterfly loses vertex 1, which leaves a double edge between 2 "
        "and 3. It loses vertex 4, which leaves a double edge between 3 and 5. Each double "
        "edge becomes a loop at 3, so vertex 3 ends up with a double loop.",
        network(shifted(BUTTERFLY, 18, 26), [(1, 2), (1, 3), (2, 3), (3, 4), (3, 5), (4, 5)]),
        arrow((132, 56), (166, 56)),
        network(
            {2: (190, 56), 3: (240, 56), 4: (292, 26), 5: (292, 86)},
            [(2, 3), (2, 3), (3, 4), (3, 5), (4, 5)],
        ),
        arrow((292, 112), (292, 146)),
        network({2: (246, 190), 3: (296, 190), 5: (346, 190)}, [(2, 3)] * 2 + [(3, 5)] * 2),
        arrow((222, 190), (194, 190)),
        network({3: (116, 190), 5: (168, 190)}, [(3,), (3, 5), (3, 5)]),
        arrow((92, 190), (64, 190)),
        network({3: (34, 190)}, [(3,), (3,)], "bad"),
        text(34, 222, "double loop", "small muted"),
        text(34, 242, "unsatisfiable", "small bold"),
    )


def cnf_to_graph() -> str:
    """Show two CNFs that share one graph."""
    corners: list[Point] = [(339, 42), (291, 126), (387, 126)]

    def row(y: int, title: str, clauses: Sequence[str]) -> str:
        parts: list[str] = [text(1, y - 32, title, "bold", "start")]
        for i, symbols in enumerate(clauses):
            parts.append(chip(39 + 81 * i, y, symbols, 76))
        return "".join(parts)

    return svg(
        164,
        "Two CNFs with the same variables in each clause, but different negations, "
        "give the same graph: a triangle on the vertices 1, 2 and 3.",
        row(46, "First CNF", ["1|2", "2|3", "1|3"]),
        row(138, "Second CNF", ["1|-2", "-2|3", "-1|-3"]),
        text(339, 14, "Graph", "bold"),
        arrow((246, 46), (262, 46), (262, 92), (280, 92)),
        path([(246, 138), (262, 138), (262, 92)]),
        path([(x, y + 14) for x, y in [*corners, corners[0]]]),
        *[
            circle(x, y + 14, 13, "blue ring") + formula(x, y + 14, str(i), "on bold")
            for i, (x, y) in enumerate(corners, start=1)
        ],
    )


# Plots
# =====
# These figures are the output of `normal_form.plotting`, for the example Cnfs of the pages.
# Only their colors change, to those of the page, so that they work in dark mode too.
PLOT_COLORS: dict[str, str] = {
    plotting.ON: "on",
    plotting.INK: "ink",
    plotting.MUTED: "muted",
    plotting.EDGE: "edge",
    plotting.GRID: "grid",
    plotting.TEAL: "teal",
    plotting.RED: "bad",
    plotting.RED_TINT: "bad-tint",
}
PLOT_SCALE: float = 0.065
"""The size of a plot's units in rem, so that every plot of a page has the same scale."""


K4_UNSAT: Cnf = cnf([[1, 2], [3, 4], [-1, -3], [-1, -4], [-2, -3], [-2, -4]])
PLOTS: dict[str, Cnf] = {
    "plot-triangle-1": cnf([[1, 2], [2, 3], [1, 3]]),
    "plot-triangle-2": cnf([[1, -2], [-2, 3], [-1, -3]]),
    "plot-k4": K4_UNSAT,
}
"""The Cnf that each plot of the guide pages shows, by file name."""


def in_words(x: Cnf) -> str:
    """Describe the clauses of a Cnf in words, with the letters of its plot."""

    def literal(lit: Lit) -> str:
        if isinstance(lit, Bool):
            return lit.name.lower()
        return f"{'not ' if lit < 0 else ''}{chr(96 + abs(lit))}"

    def variable_first(lit: Lit) -> tuple[int, bool]:
        return (0, False) if isinstance(lit, Bool) else (abs(lit), lit < 0)

    return ", ".join(
        " or ".join(map(literal, sorted(clause, key=variable_first)))
        for clause in sorted(x, key=trace.clause_order)
    )


def inline_plot(example: Cnf) -> str:
    """Plot a Cnf as an ``<svg>`` that takes its colors from the page.

    An unsatisfiable Cnf always has its unsatisfiable core highlighted.
    """
    result: UnsatCnf | None = None if is_satisfiable(example) else UnsatCnf(example)
    plot: plotting.Plot = plotting.plot_matrix(example, result)
    file: io.StringIO = io.StringIO()
    with matplotlib.rc_context({"svg.hashsalt": "graphsat"}):
        plot.savefig(file, format="svg", transparent=True, metadata={"Date": None})
    drawing: str = file.getvalue()
    label: str = f"A grid with a row for each clause: {in_words(example)}."
    if result is not None:
        label += f" Highlighted: {in_words(result.unsat_core())}."
    # matplotlib's style sheet would change the other figures of the page too.
    unwanted: str = r"<metadata>.*?</metadata>|<style.*?</style>|<!--.*?-->"
    drawing = re.sub(unwanted, "", drawing, flags=re.DOTALL)
    drawing = re.sub(
        r"#[0-9a-f]{6}(?=[;\"])",
        lambda color: f"var(--fig-{PLOT_COLORS[color.group()]})",
        drawing,
    )
    view_box: str = re.findall(r'viewBox="[^"]*"', drawing)[0]
    width: float = PLOT_SCALE * float(view_box.split()[2])
    body: str = drawing[drawing.index(">", drawing.index("<svg")) + 1 :]
    lines: str = "\n".join(filter(None, map(str.strip, body.splitlines())))
    return (
        f'<svg {view_box} style="width: {width:.1f}rem" role="img" aria-label="{label}" '
        'stroke-linejoin="round" xmlns="http://www.w3.org/2000/svg" '
        f'xmlns:xlink="http://www.w3.org/1999/xlink">\n{lines}\n'
    )


FIGURES: dict[str, Callable[[], str]] = {
    "butterfly-reduction": butterfly_reduction,
    "cnf-to-graph": cnf_to_graph,
    "multi-hypergraph": multi_hypergraph,
    "not-minimal": not_minimal,
    "smoothing": smoothing,
    "unsat-graphs": unsat_graphs,
    **{name: partial(inline_plot, example) for name, example in PLOTS.items()},
}
"""The function that draws each figure, by file name."""


if __name__ == "__main__":
    for figure_name, draw in FIGURES.items():
        (HERE / f"{figure_name}.svg").write_text(draw())
