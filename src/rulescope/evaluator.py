from dataclasses import dataclass
from typing import Any, List, Mapping, Optional

from .parser import And, Comparison, Node, Not, Or


@dataclass(frozen=True)
class ConditionTrace:
    """A record of how one comparison in a rule was evaluated."""

    field: str
    operator: str
    expected: Any
    actual: Any
    passed: bool
    error: Optional[str] = None


def _lookup(field: str, context: Mapping[str, Any]) -> Any:
    current = context
    for part in field.split("."):
        if isinstance(current, Mapping) and part in current:
            current = current[part]
        else:
            raise KeyError(field)
    return current


def _compare(operator: str, actual: Any, expected: Any) -> bool:
    if operator == "==":
        return actual == expected
    if operator == "!=":
        return actual != expected
    if operator == ">":
        return actual > expected
    if operator == ">=":
        return actual >= expected
    if operator == "<":
        return actual < expected
    if operator == "<=":
        return actual <= expected
    raise ValueError("Unknown operator %r" % operator)


def evaluate(node: Node, context: Mapping[str, Any], traces: List[ConditionTrace]) -> bool:
    """Evaluate an AST node, appending a trace for every comparison.

    ``And``/``Or`` nodes evaluate both sides (no short-circuit) so that the
    resulting trace list describes the full decision, not just the branches
    that were reached.
    """
    if isinstance(node, Comparison):
        try:
            actual = _lookup(node.field, context)
        except KeyError:
            traces.append(
                ConditionTrace(node.field, node.operator, node.expected, None, False, "missing field")
            )
            return False

        try:
            passed = _compare(node.operator, actual, node.expected)
            traces.append(ConditionTrace(node.field, node.operator, node.expected, actual, passed))
            return passed
        except TypeError as exc:
            traces.append(
                ConditionTrace(node.field, node.operator, node.expected, actual, False, str(exc))
            )
            return False

    if isinstance(node, And):
        left = evaluate(node.left, context, traces)
        right = evaluate(node.right, context, traces)
        return left and right

    if isinstance(node, Or):
        left = evaluate(node.left, context, traces)
        right = evaluate(node.right, context, traces)
        return left or right

    if isinstance(node, Not):
        return not evaluate(node.operand, context, traces)

    raise ValueError("Unknown AST node %r" % node)
