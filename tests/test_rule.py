import unittest

from rulescope import ConditionTrace, Rule, RuleResult, evaluate
from rulescope.lexer import LexError
from rulescope.parser import ParseError


class TestComparisons(unittest.TestCase):
    def test_numeric_gt_true(self):
        result = evaluate("amount > 500", {"amount": 750.0})
        self.assertTrue(result.matched)
        self.assertEqual(result.traces[0].passed, True)

    def test_numeric_gt_false(self):
        result = evaluate("amount > 500", {"amount": 100.0})
        self.assertFalse(result.matched)
        self.assertEqual(result.traces[0].passed, False)

    def test_equality_string(self):
        result = evaluate('status == "flagged"', {"status": "flagged"})
        self.assertTrue(result.matched)

    def test_not_equal(self):
        result = evaluate('status != "flagged"', {"status": "ok"})
        self.assertTrue(result.matched)

    def test_all_comparison_operators(self):
        ctx = {"a": 10}
        self.assertTrue(evaluate("a >= 10", ctx).matched)
        self.assertTrue(evaluate("a <= 10", ctx).matched)
        self.assertTrue(evaluate("a < 11", ctx).matched)
        self.assertTrue(evaluate("a > 9", ctx).matched)
        self.assertTrue(evaluate("a == 10", ctx).matched)
        self.assertTrue(evaluate("a != 11", ctx).matched)

    def test_float_and_negative_literals(self):
        self.assertTrue(evaluate("a > 0.5", {"a": 1}).matched)
        self.assertTrue(evaluate("a > -5", {"a": 0}).matched)

    def test_boolean_literal(self):
        self.assertTrue(evaluate("blocked == true", {"blocked": True}).matched)

    def test_null_literal(self):
        self.assertTrue(evaluate("reviewer == null", {"reviewer": None}).matched)


class TestBooleanLogic(unittest.TestCase):
    def test_and_both_true(self):
        result = evaluate("amount > 500 AND count >= 10", {"amount": 750, "count": 12})
        self.assertTrue(result.matched)

    def test_and_one_false(self):
        result = evaluate("amount > 500 AND count >= 10", {"amount": 750, "count": 3})
        self.assertFalse(result.matched)

    def test_or(self):
        result = evaluate("a > 5 OR b > 5", {"a": 1, "b": 9})
        self.assertTrue(result.matched)

    def test_not(self):
        result = evaluate("NOT a > 5", {"a": 1})
        self.assertTrue(result.matched)

    def test_parentheses_precedence(self):
        result = evaluate("(a > 5 OR b > 5) AND c > 5", {"a": 9, "b": 0, "c": 9})
        self.assertTrue(result.matched)

    def test_case_insensitive_keywords(self):
        result = evaluate("a > 5 and b > 5", {"a": 9, "b": 9})
        self.assertTrue(result.matched)


class TestTraces(unittest.TestCase):
    def test_traces_record_every_comparison(self):
        result = evaluate(
            "amount > 500 AND count >= 10",
            {"amount": 750, "count": 3},
        )
        self.assertEqual(len(result.traces), 2)
        self.assertTrue(result.traces[0].passed)
        self.assertFalse(result.traces[1].passed)

    def test_trace_holds_values(self):
        result = evaluate("amount > 500", {"amount": 750})
        trace = result.traces[0]
        self.assertEqual(trace.field, "amount")
        self.assertEqual(trace.operator, ">")
        self.assertEqual(trace.expected, 500)
        self.assertEqual(trace.actual, 750)
        self.assertTrue(trace.passed)
        self.assertIsNone(trace.error)

    def test_missing_field(self):
        result = evaluate("amount > 500", {})
        self.assertFalse(result.matched)
        self.assertEqual(result.traces[0].error, "missing field")

    def test_type_mismatch_is_caught(self):
        result = evaluate("amount > 'high'", {"amount": 750})
        self.assertFalse(result.matched)
        self.assertIsNotNone(result.traces[0].error)

    def test_nested_field_lookup(self):
        result = evaluate("transaction.amount > 500", {"transaction": {"amount": 750}})
        self.assertTrue(result.matched)


class TestRuleObject(unittest.TestCase):
    def test_rule_compiles_once(self):
        rule = Rule("amount > 500")
        self.assertTrue(rule.evaluate({"amount": 750}).matched)
        self.assertFalse(rule.evaluate({"amount": 100}).matched)

    def test_result_type(self):
        result = Rule("amount > 500").evaluate({"amount": 750})
        self.assertIsInstance(result, RuleResult)
        self.assertIsInstance(result.traces[0], ConditionTrace)

    def test_explain_contains_decision(self):
        result = Rule("amount > 500").evaluate({"amount": 750})
        text = result.explain()
        self.assertIn("matched: True", text)
        self.assertIn("amount > 500 -> 750 = True", text)

    def test_empty_expression_rejected(self):
        with self.assertRaises(ValueError):
            Rule("   ")


class TestErrors(unittest.TestCase):
    def test_missing_operator(self):
        with self.assertRaises(ParseError):
            Rule("amount 500")

    def test_unterminated_string(self):
        with self.assertRaises(LexError):
            Rule("status == 'flagged")

    def test_trailing_garbage(self):
        with self.assertRaises(ParseError):
            Rule("amount > 500 garbage")

    def test_unbalanced_paren(self):
        with self.assertRaises(ParseError):
            Rule("(amount > 500")


if __name__ == "__main__":
    unittest.main()
