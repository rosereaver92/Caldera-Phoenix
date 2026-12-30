"""Offline tests of the one-goal teaching example."""

import hashlib
import json
import unittest
from copy import deepcopy

from one_goal import GOAL, example, simplify


class TestOneGoal(unittest.TestCase):
    def test_matches_measured_declaration(self):
        measured = "761bb2251827d49868feab94516c051a35a255f5be8d7aa8f719c18768c76af7"
        canonical = json.dumps(GOAL, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(hashlib.sha256(canonical).hexdigest(), measured)

    def test_only_declaration_changes(self):
        tools = example()
        tools[1]["note"] = "keep"
        target = deepcopy(tools)
        target[1]["function"] = GOAL
        self.assertEqual(simplify(tools), target)
        self.assertIn("context", tools[1]["function"]["parameters"]["properties"])

    def test_one_required_string(self):
        parameters = GOAL["parameters"]
        self.assertEqual(parameters["required"], ["goal"])
        self.assertEqual(list(parameters["properties"]), ["goal"])
        self.assertEqual(parameters["properties"]["goal"]["type"], "string")
        self.assertIs(parameters["additionalProperties"], False)

    def test_no_unique_match(self):
        for case in (
            None,
            {},
            [],
            example()[:1],
            example() * 2,
            [{"type": "function", "function": 1}],
        ):
            with self.subTest(case=case):
                self.assertIsNone(simplify(case))

    def test_preserves_unrelated_declarations(self):
        tools = example()
        other = {"type": "custom", "function": {"name": "delegate_task"}}
        tools.append(other)
        result = simplify(tools)
        self.assertIsNotNone(result)
        if result is not None:
            self.assertEqual(result[-1], other)
            self.assertEqual(result[1]["function"], GOAL)

    def test_repeated_calls_are_independent(self):
        tools = example()
        result = simplify(tools)
        self.assertIsNotNone(result)
        if result is not None:
            self.assertEqual(result, simplify(result))
            result[1]["function"]["parameters"]["required"].clear()
            self.assertEqual(GOAL["parameters"]["required"], ["goal"])
            self.assertEqual(tools, example())


if __name__ == "__main__":
    unittest.main()
