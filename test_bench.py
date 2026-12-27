"""Offline protocol and scoring checks. Never connects to a server or reads a local key."""

import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench

FAKE = "PRIVATE_MUST_BE_ABSENT"
CLIENT = (bench.HOST, 56789)
SERVER = (bench.HOST, bench.PORT)


class Response(io.BytesIO):
    def __init__(self, body, status=200):
        super().__init__(body if isinstance(body, bytes) else json.dumps(body).encode())
        self.status = status


def word_count(text):
    return len(text.split())


def stream(parts, *, prompt=40, completion=4, finish="stop", cache=0):
    events: list[dict] = [
        {"choices": [{"index": 0, "delta": {"content": piece}}]} for piece in parts
    ]
    events += [
        {"choices": [{"index": 0, "delta": {}, "finish_reason": finish}]},
        {
            "usage": {
                "prompt_tokens": prompt,
                "completion_tokens": completion,
                "prompt_tokens_details": {"cached_tokens": cache},
                "other": FAKE,
            },
            "id": FAKE,
            "choices": [],
        },
    ]
    lines = [b"data: " + json.dumps(event).encode() for event in events]
    return Response(b": ping\n\n" + b"\n\n".join(lines) + b"\n\ndata: [DONE]\n\n")


def preflight(*, anonymous=401, auth=True, alias=bench.MODEL):
    return [
        Response(
            {
                "service": "basalt",
                "loaded": True,
                "model": bench.MODEL,
                "max_context": 1048576,
                "api_key": auth,
            }
        ),
        Response({"error": FAKE}, anonymous),
        Response({"data": [{"id": alias}]}),
    ]


class BenchTests(unittest.TestCase):
    def setUp(self):
        self.phoenix = Mock(PACK="synthetic.basalt")
        self.phoenix.KEY.read_text.return_value = FAKE
        self.proc = Mock()
        self.proc.is_running.return_value = True
        self.proc.net_connections.return_value = [
            SimpleNamespace(status="ESTABLISHED", laddr=SERVER, raddr=CLIENT)
        ]
        self.phoenix.owned.return_value = (
            self.proc,
            {"settings": {"max-context": 1048576}},
        )
        self.local = bench.Local(self.phoenix, self.proc, 1048576)
        self.connection = self.enterContext(
            patch.object(bench.http.client, "HTTPConnection")
        )
        self.conn = self.connection.return_value
        self.conn.sock.getpeername.return_value = SERVER
        self.conn.sock.getsockname.return_value = CLIENT
        self.enterContext(patch.object(bench.time, "sleep"))

    def run_cli(self, args, responses):
        self.conn.getresponse.side_effect = responses
        output, errors = io.StringIO(), io.StringIO()
        with (
            patch.object(bench, "launcher", return_value=self.phoenix),
            patch.object(bench.sys, "platform", "win32"),
            patch.object(bench.sys, "path", list(sys.path)),
            patch.dict(sys.modules, {"psutil": Mock()}),
            patch.object(Path, "is_dir", return_value=True),
            patch.object(Path, "is_file", return_value=True),
            patch.object(bench.fixtures, "caldera_counter", return_value=word_count),
            redirect_stdout(output),
            redirect_stderr(errors),
        ):
            status = bench.main(["--home", FAKE, "--deps", FAKE, *args])
        self.assertEqual(errors.getvalue(), "")
        self.assertNotIn(FAKE, output.getvalue())
        self.assertNotIn(bench.SMOKE, output.getvalue())
        self.assertNotIn("answer", output.getvalue())
        return status, json.loads(output.getvalue())

    def test_worker_connection_must_match_before_reading_key(self):
        self.proc.net_connections.return_value = [
            SimpleNamespace(status="LISTEN", laddr=SERVER, raddr=()),
            SimpleNamespace(
                status="ESTABLISHED", laddr=SERVER, raddr=(bench.HOST, 12345)
            ),
        ]
        with self.assertRaises(bench.Invalid):
            self.local.call("smoke", bench.SMOKE)
        self.phoenix.KEY.read_text.assert_not_called()
        self.conn.request.assert_not_called()
        self.conn.close.assert_called_once()

    def test_anonymous_or_unprotected_listener_rejected(self):
        for responses in [preflight(anonymous=200), preflight(auth=False)]:
            with self.subTest(responses=responses):
                self.conn.getresponse.side_effect = responses
                with self.assertRaises(bench.Invalid):
                    self.local.verify()
                self.phoenix.KEY.read_text.assert_not_called()

    def test_wrong_alias_or_unowned_worker_blocked(self):
        code, result = self.run_cli(["facts"], preflight(alias=FAKE))
        self.assertEqual((code, result["calls"]), (2, []))
        self.phoenix.owned.return_value = None
        self.connection.reset_mock()
        code, result = self.run_cli(["paired"], [])
        self.assertEqual((code, result["calls"]), (2, []))
        self.connection.assert_not_called()

    def test_invalid_internal_spaces(self):
        self.assertFalse(bench.exact_answer("smoke", "22 3"))
        self.assertTrue(bench.exact_answer("paired", bench.EXPECTED.replace("=", " = ")))
        self.assertFalse(
            bench.exact_answer("paired", bench.EXPECTED.replace("x_11", "x_1 1"))
        )

    def test_stream_timing_cache_and_exact_paired_sequence(self):
        full = "\n".join(f"x_{i} = {i}" for i in range(1, 49))
        self.conn.getresponse.side_effect = [
            stream([full[:10], full[10:20], full[20:]], cache=12),
            stream([full.replace("x_18", "x_19")]),
            stream([full], finish="length"),
        ]
        with patch.object(
            bench.time, "monotonic", side_effect=[10, 11, 11.25, 12, 12.1]
        ):
            rec = self.local.call("paired", bench.PAIRED)
        self.assertTrue(rec["correct"])
        self.assertEqual(
            (rec["time"], rec["ttft"], rec["maxGap"], rec["p95Gap"]),
            (2.1, 1, 0.75, 0.25),
        )
        self.assertEqual(rec["usage"]["prompt_tokens_details"]["cached_tokens"], 12)
        self.assertFalse(self.local.call("paired", bench.PAIRED)["correct"])
        self.assertFalse(self.local.call("paired", bench.PAIRED)["correct"])

    def test_untrusted_stream_or_usage_fails_closed(self):
        for response in [
            Response(b"", 302),
            Response(b"data: [DONE]\n"),
            Response(b'data: {"error": "unknown"}\n'),
            Response(stream(["223"]).getvalue().split(b"data: [DONE]")[0]),
            stream(["223"], finish=FAKE),
            stream(["223"], cache=999),
            stream(["223"], prompt=True),
            stream(["223"], completion=49),
        ]:
            with self.subTest(response=response):
                self.conn.getresponse.return_value = response
                with self.assertRaises(bench.Invalid):
                    self.local.call("smoke", bench.SMOKE)

    def test_all_tasks_and_privacy(self):
        _, facts = bench.fixtures.make("facts", seed=91067, count=word_count)
        _, long = bench.fixtures.make("long", seed=91067, count=word_count)
        responses = [
            *preflight(),
            stream(["223"]),
            stream([json.dumps(facts["answers"])], prompt=facts["body_tokens"] + 23),
            stream([bench.EXPECTED]),
            stream([json.dumps(long["answers"])], prompt=long["body_tokens"] + 23),
        ]
        code, result = self.run_cli(
            ["facts", "paired", "long", "--seed", "91067", "--tier", "131072"],
            responses,
        )
        self.assertEqual(code, 0)
        self.assertTrue(result["passed"])
        smoke, f, p, test = result["calls"]
        self.assertTrue(smoke["correct"] and p["correct"])
        self.assertEqual((f["nPass"], test["nPass"]), (30, 20))
        self.assertEqual(test["placements"], long["placements"])
        self.assertEqual(test["prompt_sha256"], long["prompt_sha256"])
        self.assertNotIn(facts["canary"], json.dumps(result))
        self.assertNotIn(bench.EXPECTED, json.dumps(result))
        self.assertNotIn(bench.PAIRED, json.dumps(result))
        for conn in self.connection.call_args_list:
            self.assertEqual(conn.args, SERVER)
        calls = self.conn.request.call_args_list
        for i, call in enumerate(calls):
            self.assertEqual("Authorization" in call.args[3], i >= 2)
        for call, cap in zip(calls[3:], (48, 1536, 640, 2048), strict=True):
            payload = json.loads(call.args[2])
            self.assertEqual(call.args[:2], ("POST", "/v1/chat/completions"))
            self.assertEqual(payload["max_tokens"], cap)
            self.assertEqual(payload["temperature"], 0)
            self.assertEqual(payload["reasoning_effort"], "none")
            self.assertTrue(
                payload["stream"] and payload["stream_options"]["include_usage"]
            )

    def test_score_failure_differs_from_transport_error(self):
        code, bad = self.run_cli(
            ["paired"], [*preflight(), stream(["223"]), stream([FAKE])]
        )
        self.assertEqual(code, 1)
        self.assertFalse(bad["passed"])
        code, incomplete = self.run_cli(
            ["paired"], [*preflight(), stream(["223"]), OSError(FAKE)]
        )
        self.assertEqual(code, 2)
        self.assertEqual(len(incomplete["calls"]), 1)
        self.assertNotIn("passed", incomplete)

    def test_invalid_args_never_connect(self):
        for args in [
            ["long"],
            ["long", "--tier", "8192"],
            ["paired", "--tier", "131072"],
        ]:
            with (
                self.subTest(args=args),
                redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                bench.main(["--home", ".", "--deps", ".", *args])
        self.connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
