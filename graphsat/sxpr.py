"""Functions for working with s-expressions.

s-expressions are inspired from Lisp. `Sxpr` is a generic, lazily evaluated
fold of an operator over a tuple of terms. `SatSxpr` specialises it to
satisfiability, where the operator is a conjunction or a disjunction, and
`graphsat.operations` builds `SatSxpr` trees of graphs to evaluate their
satisfiability. This module used to live in normal-form as `normal_form.sxpr`.
"""

# Imports from standard library.
import functools as ft
from collections.abc import Callable
from dataclasses import dataclass
from typing import Generic, TypeAlias, TypeVar

# Type variables and aliases
Src = TypeVar("Src", covariant=True)
Trgt = TypeVar("Trgt", covariant=True)


@dataclass
class Sxpr(Generic[Src, Trgt]):
    """Define generic S-expression."""

    op: Callable[[Trgt, Src], Trgt]
    terms: tuple[Src, ...]
    init: Trgt

    def reduce(self) -> Trgt:
        """Use ft.reduce to evaluate the s-expression.

        Example:
            (+, (1 2 3 4), 0) will evaluate to ((((0 + 1) + 2) + 3) + 4).
        """
        return ft.reduce(self.op, self.terms, self.init)


class SatSxpr(Sxpr[Src, bool]):
    """A subclass of Sxpr[--, bool].

    Args:
        op: This can only be one of two options --
            either `sat_and` or `sat_or`.
        terms: a tuple of terms.

    The `init` value is computed from `op`, and then the `__init__` method of `Sxpr` is
    called.
    """

    def __init__(self, op: Callable[[bool, Src], bool], terms: tuple[Src, ...]) -> None:
        """Set `init` from `op`: `True` for and, `False` for or."""
        init: bool
        op_name: str = getattr(op, "__name__", "")
        if op_name in ("sat_and", "and_"):
            init = True
        elif op_name in ("sat_or", "or_"):
            init = False
        else:
            raise ValueError(f"Unknown operation {op_name = } encountered")
        super().__init__(op, terms, init)

    def __repr__(self) -> str:
        """Use for pretty-printing an S-expression.

        Example:
            `SatSxpr(op.and_, (True, False))` prints as `[True ∧ False]`.
        """
        op_name: str = getattr(self.op, "__name__", "")
        symb: str = " ∧ " if op_name in ("sat_and", "and_") else " ∨ "
        return "[" + symb.join(map(repr, self.terms or (self.init,))) + "]"


AtomicSxpr: TypeAlias = SatSxpr[bool]
"""A `SatSxpr` whose terms are all bools."""
