"""``${calc:Quantity*Price}``: arithmetic over the form's number fields.

A deliberately small language, read with :mod:`ast` and never with ``eval``:
numbers, the four operations, ``%``, brackets, field names, and the functions
``sum``, ``min``, ``max``, ``round`` and ``abs``. A field is named by its label
as written in the template, spaces and all (``${calc:Unit price*Quantity}``),
matched without regard to case.

Inside a repeating section a name means that row's answer; ``sum(Price)``
anywhere adds the answers of every row.

The answer is written plainly: a whole number when everything that went in was
whole, otherwise two decimal places, unless the entry asks otherwise with
``; places=N``. So Quantity 3 and Price 2.50 give "7.50".

Pure and wx-free.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from quill.core.error_codes import CodedError

_FUNCTIONS = ("sum", "min", "max", "round", "abs")

#: Longest formula accepted; past this it is not a calculation anybody wrote.
MAX_FORMULA_CHARS = 400


class CalcError(CodedError, ValueError):
    """A formula that cannot be worked out; ``args[0]`` is said to the user."""

    code = "QUILL-CORE-EXPANSION-CALC-INVALID"
    user_hint = "Correct the calculation so it uses numbers, + - * / and field names."


@dataclass(frozen=True, slots=True)
class Formula:
    """A parsed formula and the field names it uses, by folded label."""

    expression: str
    tree: ast.Expression
    names: dict[str, str]
    places: int | None = None


def fold(label: str) -> str:
    return " ".join(label.split()).casefold()


def _substitute_labels(expression: str, labels: Sequence[str]) -> tuple[str, dict[str, str]]:
    """Replace each label (longest first) with a safe identifier."""
    names: dict[str, str] = {}
    out = expression
    for index, label in enumerate(
        sorted({fold(x) for x in labels if x.strip()}, key=len, reverse=True)
    ):
        identifier = f"_f{index}"
        pattern = re.compile(
            r"(?<![\w])" + r"\s+".join(re.escape(part) for part in label.split()) + r"(?![\w])",
            re.IGNORECASE,
        )
        replaced = pattern.sub(identifier, out)
        if replaced != out:
            names[identifier] = label
            out = replaced
    return out, names


def parse_formula(expression: str, labels: Sequence[str], *, places: int | None = None) -> Formula:
    """Read *expression* over the fields called *labels*.

    Raises :class:`CalcError` for anything outside the small language, so an
    invalid formula is reported when the entry is saved.
    """
    text = expression.strip()
    if not text:
        raise CalcError("the calculation is empty")
    if len(text) > MAX_FORMULA_CHARS:
        raise CalcError("the calculation is too long")
    substituted, names = _substitute_labels(text, labels)
    try:
        tree = ast.parse(substituted, mode="eval")
    except SyntaxError as error:
        raise CalcError(f"'{text}' is not a calculation Inkwell can read") from error
    for node in ast.walk(tree):
        _check(node, names)
    return Formula(text, tree, names, places)


_ALLOWED_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Constant,
    ast.Name,
    ast.Load,
    ast.Call,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Mod,
    ast.FloorDiv,
    ast.USub,
    ast.UAdd,
)


def _check(node: ast.AST, names: Mapping[str, str]) -> None:
    if not isinstance(node, _ALLOWED_NODES):
        raise CalcError("a calculation can use numbers, + - * / %, brackets and field names")
    if isinstance(node, ast.Constant) and not (
        isinstance(node.value, (int, float)) and not isinstance(node.value, bool)
    ):
        raise CalcError("a calculation can only use numbers")
    if isinstance(node, ast.Name) and node.id not in names and node.id not in _FUNCTIONS:
        raise CalcError(f"'{node.id}' is not a field in this entry")
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS:
            raise CalcError("a calculation can only call sum, min, max, round and abs")
        if node.keywords:
            raise CalcError("a calculation function takes plain values")


def _number(text: str) -> Decimal:
    cleaned = text.strip().replace(",", "")
    if not cleaned:
        return Decimal(0)
    try:
        return Decimal(cleaned)
    except InvalidOperation as error:
        raise CalcError(f"'{text.strip()}' is not a number") from error


class _Evaluator:
    def __init__(
        self,
        formula: Formula,
        row_values: Mapping[str, str],
        all_rows: Mapping[str, Sequence[str]],
    ) -> None:
        self.formula = formula
        self.row_values = row_values
        self.all_rows = all_rows
        self.saw_fraction = False

    def value_of(self, identifier: str) -> Decimal:
        label = self.formula.names[identifier]
        if label in self.row_values:
            raw = self.row_values[label]
        else:
            rows = self.all_rows.get(label, ())
            raw = rows[0] if rows else ""
        number = _number(raw)
        self._note(number)
        return number

    def _note(self, number: Decimal) -> None:
        if number != number.to_integral_value():
            self.saw_fraction = True

    def run(self, node: ast.AST) -> Decimal:  # noqa: PLR0911 - one branch per node
        if isinstance(node, ast.Expression):
            return self.run(node.body)
        if isinstance(node, ast.Constant):
            number = Decimal(str(node.value))
            if isinstance(node.value, float):
                self.saw_fraction = True
            return number
        if isinstance(node, ast.Name):
            return self.value_of(node.id)
        if isinstance(node, ast.UnaryOp):
            value = self.run(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp):
            return self._binary(node)
        if isinstance(node, ast.Call):
            return self._call(node)
        raise CalcError("that calculation cannot be worked out")  # pragma: no cover

    def _binary(self, node: ast.BinOp) -> Decimal:
        left, right = self.run(node.left), self.run(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if right == 0:
            raise CalcError("the calculation divides by zero")
        if isinstance(node.op, ast.Div):
            result = left / right
            self._note(result)
            return result
        if isinstance(node.op, ast.FloorDiv):
            return left // right
        return left % right

    def _call(self, node: ast.Call) -> Decimal:
        assert isinstance(node.func, ast.Name)
        name = node.func.id
        if name == "sum":
            if len(node.args) != 1 or not isinstance(node.args[0], ast.Name):
                raise CalcError("sum takes one field name, for example sum(Price)")
            label = self.formula.names.get(node.args[0].id, "")
            total = Decimal(0)
            for raw in self.all_rows.get(label, ()):
                number = _number(raw)
                self._note(number)
                total += number
            return total
        values = [self.run(arg) for arg in node.args]
        if name == "round":
            if not values or len(values) > 2:
                raise CalcError("round takes a value and, if wanted, a number of places")
            digits = int(values[1]) if len(values) == 2 else 0
            return values[0].quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
        if not values:
            raise CalcError(f"{name} needs at least one value")
        if name == "abs":
            return abs(values[0])
        return min(values) if name == "min" else max(values)


def evaluate(
    formula: Formula,
    row_values: Mapping[str, str],
    all_rows: Mapping[str, Sequence[str]] | None = None,
) -> str:
    """The formula's answer as it is typed.

    *row_values* maps folded labels to this row's (or the form's) answers;
    *all_rows* maps folded labels to every row's answers, for ``sum``.
    """
    evaluator = _Evaluator(formula, row_values, all_rows or {})
    result = evaluator.run(formula.tree)
    places = formula.places
    if places is None:
        places = 2 if evaluator.saw_fraction or result != result.to_integral_value() else 0
    quantum = Decimal(1).scaleb(-places)
    rounded = result.quantize(quantum, rounding=ROUND_HALF_UP)
    text = f"{rounded:f}"
    return "0" if text in ("-0", "") else text
