from dataclasses import dataclass
from typing import Any, List, Mapping, Tuple

from .evaluator import ConditionTrace, evaluate as _evaluate
from .parser import parse


@dataclass(frozen=True)
class RuleResult:
    """The outcome of evaluating a rule against a context."""

    expression: str
    matched: bool
    traces: Tuple[ConditionTrace, ...]

    def explain(self) -> str:
        lines = ["expression: %s" % self.expression, "matched: %s" % self.matched]
        for trace in self.traces:
            suffix = " [%s]" % trace.error if trace.error else ""
            lines.append(
                "  %s %s %r -> %r = %s%s"
                % (trace.field, trace.operator, trace.expected, trace.actual, trace.passed, suffix)
            )
        return "\n".join(lines)


class Rule:
    """A compiled rule expression, parsed once and evaluated many times."""

    def __init__(self, expression: str):
        if not isinstance(expression, str) or not expression.strip():
            raise ValueError("expression must be a non-empty string")
        self.expression = expression
        self._ast = parse(expression)

    def evaluate(self, context: Mapping[str, Any]) -> RuleResult:
        traces: List[ConditionTrace] = []
        matched = _evaluate(self._ast, context, traces)
        return RuleResult(self.expression, matched, tuple(traces))


def evaluate(expression: str, context: Mapping[str, Any]) -> RuleResult:
    """Parse and evaluate a rule expression in a single call."""
    return Rule(expression).evaluate(context)
