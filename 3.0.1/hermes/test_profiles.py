"""Offline checks of profile fragments, middleware and public score totals."""

import csv
import json
import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
APP = runpy.run_path(str(HERE / "profile_example.py"))
FIXTURE = json.loads((HERE / "dispatch.json").read_text(encoding="utf-8"))


class Check(unittest.TestCase):
    def test_profiles(self):
        routes = APP["ROUTES"]
        self.assertEqual(len({c["port"] for c in routes.values()}), 5)
        for key, route in routes.items():
            cfg = APP["fragment"](key)
            model, child = cfg["model"], cfg["delegation"]
            self.assertEqual(model["base_url"], child["base_url"])
            self.assertTrue(child["base_url"].startswith("http://127.0.0.1:"))
            self.assertEqual(model["context_length"], route["context"])
            self.assertEqual(cfg["approvals"]["mode"], "manual")
            self.assertFalse(child["subagent_auto_approve"])
            self.assertEqual(child["max_spawn_depth"], 1)
            self.assertEqual(child["max_concurrent_children"], 1)
            self.assertEqual(cfg["fallback_providers"], [])
            self.assertEqual(child["fallback_providers"], [])
            enabled = ["phoenix3-goal-only"] if key == "gemma" else []
            self.assertEqual(cfg["plugins"]["enabled"], enabled)
            if key == "qwen":
                self.assertNotIn("tools", cfg)

    def exercise(self, key, function, tool):
        item = APP["ROUTES"][key]
        plugin = APP["PLUGINS"][key]
        module = HERE / "plugins" / plugin / "__init__.py"
        root = Path(tempfile.gettempdir()).resolve()
        home = root / item["name"]
        env = {
            "PHOENIX301_ROOT": str(root),
            "PHOENIX301_PROFILE": item["name"],
            "HERMES_HOME": str(home),
        }
        fn = runpy.run_path(str(module))[function]
        request = {
            "model": item["model"],
            "tools": [{"type": "function", "function": {"name": tool}}],
            "messages": [
                {"role": "user", "content": d["correct"]}
                for d in (FIXTURE["ask"], FIXTURE["update"])
            ],
        }
        args = {
            "request": request,
            "platform": "desktop",
            "model": item["model"],
            "base_url": APP["fragment"](key)["model"]["base_url"],
            "api_mode": "chat_completions",
        }
        with (
            patch.dict(os.environ, env, clear=True),
            patch.dict(
                fn.__globals__,
                {"__file__": str(home / "plugins" / plugin / module.name)},
            ),
        ):
            self.assertIsNone(fn(**{**args, "base_url": "http://127.0.0.1:1/v1"}))
            changed = fn(**args)
            self.assertIsNotNone(changed)
            self.assertEqual(request["tools"][0]["function"], {"name": tool})
            if key == "qwen":
                request["messages"][-1]["content"] += " Compare both versions."
                self.assertIsNone(fn(**args))
                request["messages"][-1]["content"] = FIXTURE["update"]["correct"]
            os.environ["PHOENIX301_PROFILE"] = "different"
            self.assertIsNone(fn(**args))
            return changed["request"]["tools"][0]["function"]

    def test_gemma(self):
        declaration = self.exercise("gemma", "simplify", "delegate_task")
        self.assertEqual(declaration["parameters"]["required"], ["goal"])

    def test_qwen(self):
        tool = self.exercise("qwen", "advise", "write_file")
        self.assertIn("recheck is still pending", tool["description"])

    def test_scores(self):
        with (HERE / "tasks.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 76)
        self.assertEqual(sum(r["result"] == "pass" for r in rows), 63)
        self.assertEqual(sum(r["result"] == "retired" for r in rows), 1)
        for route, arm, failures in (
            ("gemma", "before", {"helper", "correct", "cancel"}),
            ("gemma", "after", set()),
            ("muse", "before", {"cancel"}),
            ("muse", "after", set()),
            ("mini", "after", set()),
            ("aggressive", "after", set()),
            ("qwen", "before", {"correct"}),
            ("qwen-helper", "before", {"correct"}),
            ("qwen-helper", "after", {"correct"}),
        ):
            cases = [
                r
                for r in rows
                if r["route"] == route
                and r["arm"] == arm
                and r["task"] in FIXTURE["ask"]
                and r["session"] != "3"
            ]
            self.assertEqual(len(cases), 6)
            self.assertEqual({r["task"] for r in cases}, set(FIXTURE["ask"]))
            self.assertEqual(
                {r["task"] for r in cases if r["result"] != "pass"}, failures
            )


if __name__ == "__main__":
    unittest.main()
