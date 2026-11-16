# rulescope

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![CI](https://img.shields.io/github/actions/workflow/status/lee14257/rulescope/test.yml?branch=main)](https://github.com/lee14257/rulescope/actions/workflows/test.yml)

`rulescope` is a small, dependency-free Python library that evaluates risk and fraud rules against a transaction (or any key-value context) and returns, for every condition, a **trace of what it compared and why it passed or failed**.

It exists because a rule like `amount > 500 AND velocity_count >= 10` is easy to write but harder to explain after the fact. `rulescope` keeps both: a boolean verdict and the per-condition audit trail behind it.

## Installation

```bash
pip install rulescope
```

## Quick Start

```python
from rulescope import Rule

rule = Rule("amount > 500 AND velocity_count >= 10")

result = rule.evaluate({"amount": 750.0, "velocity_count": 12})

print(result.matched)   # True

print(result.explain())
# expression: amount > 500 AND velocity_count >= 10
# matched: True
#   amount > 500 -> 750.0 = True
#   velocity_count >= 10 -> 12 = True
```

Each entry in `result.traces` is a `ConditionTrace` with `field`, `operator`, `expected`, `actual`, `passed`, and an optional `error` (for missing fields or type mismatches).

## Rule Language

Rules are written as comparisons joined with `AND`, `OR`, `NOT`, and parentheses.

| Element | Example |
| --- | --- |
| Comparison operators | `==`, `!=`, `>`, `>=`, `<`, `<=` |
| Boolean operators | `AND`, `OR`, `NOT` (case-insensitive) |
| Grouping | `(amount > 500 OR status == "flagged") AND count > 1` |
| Numbers | `500`, `0.5`, `-5`, `1e3` |
| Strings | `"flagged"`, `'flagged'` |
| Booleans | `true`, `false` |
| Null | `null` (also `none`) |
| Nested fields | `transaction.amount` |

```python
evaluate(
    "(amount > 500 OR status == 'flagged') AND transaction.amount < 10000",
    {"amount": 750, "status": "ok", "transaction": {"amount": 750}},
)
```

## API Reference

### `Rule`

The main entry point. Parses an expression once, evaluates it many times.

- `Rule(expression)` — compile a rule. Raises `ParseError` (or `LexError`) on invalid syntax.
- `rule.evaluate(context)` → `RuleResult` — evaluate against a mapping of field names to values.

### `RuleResult`

A frozen dataclass returned by `evaluate`.

| Field | Type | Description |
| --- | --- | --- |
| `expression` | `str` | The rule as written. |
| `matched` | `bool` | The overall verdict. |
| `traces` | `tuple[ConditionTrace, ...]` | One trace per comparison, in evaluation order. |
| `explain()` | `str` | A human-readable multi-line explanation. |

### `ConditionTrace`

| Field | Type | Description |
| --- | --- | --- |
| `field` | `str` | The field (or dotted path) compared. |
| `operator` | `str` | The comparison operator. |
| `expected` | `Any` | The literal value from the rule. |
| `actual` | `Any` | The value found in the context. |
| `passed` | `bool` | Whether the comparison held. |
| `error` | `str \| None` | Set when the field is missing or the comparison fails on type mismatch. |

### `evaluate(expression, context)`

Convenience function that parses and evaluates in one call.

## Design Notes

- **No short-circuiting** — `AND`/`OR` evaluate both sides so the trace list describes the whole decision, not just the branches reached. This is a deliberate transparency choice.
- **Missing fields fail closed** — an absent field produces `passed=False` with `error="missing field"` rather than raising.
- **Type mismatches are recorded, not thrown** — e.g. `amount > "high"` returns `matched=False` and captures the reason in the trace.

## Limitations

- **Comparisons only** — no arithmetic or list membership (`in`) yet. The language is deliberately small.
- **Single process, single context** — rules are evaluated against an in-memory mapping; there is no I/O or persistent store.
- **Reserved words** — `and`, `or`, `not`, `true`, `false`, `null`, `none` cannot be used as field names.

## Benchmarks

```bash
python3 tests/benchmark_latency.py
```

The benchmark compiles a three-condition rule and evaluates it against 100,000 contexts. Average evaluation latency is expected to be a few microseconds; the SLA (average `< 5.0 ms`) is enforced in CI on every push.

## Development

Run the test suite and benchmark:

```bash
python3 -m unittest discover -s tests
python3 tests/benchmark_latency.py
```

## License

MIT. See [LICENSE](LICENSE).
