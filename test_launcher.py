"""Offline tests, with no inference, network calls or access to existing credentials."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phoenix as p


class Controller(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="phoenix-tests-")
        self.addCleanup(tmp.cleanup)
        # Match home_folder() before constructing a worker's exact command line.
        # Windows sandbox temp paths can use a different case on disk.
        self.root = Path(tmp.name).resolve()
        self.enterContext(
            patch.multiple(
                p,
                LOCAL=self.root,
                STATE=self.root / "state.json",
                KEY=self.root / "test.key",
            )
        )

    def test_home(self):
        with self.assertRaises(ValueError):
            p.home_folder(self.root)
        src = self.root / "src/serve"
        src.mkdir(parents=True)
        (src / "server.py").touch()
        self.assertEqual(p.home_folder(self.root), self.root.resolve())
        with (
            patch.dict(os.environ, CALDERA_HOME=""),
            patch.object(p, "HERE", self.root / "unrelated/bin/phoenix.py"),
            patch.object(Path, "cwd", return_value=self.root),
            self.assertRaises(ValueError),
        ):
            p.home_folder(None)
        with patch.dict(os.environ, CALDERA_HOME=str(self.root)):
            self.assertEqual(p.home_folder(None), self.root.resolve())

    def test_profile(self):
        original = {
            "max-context": 1048576,
            "engine": "current",
            "kv": "nvfp4",
            "prefill": "auto:8192",
            "spec": 0,
        }
        self.assertEqual(p.parse_settings(original), (p.DEFAULTS, 0))
        args, n = p.parse_settings(
            original | {"demonstrated-input": 132555, "drafter": "mtp", "spec": 3}
        )
        self.assertEqual(n, 132555)
        self.assertNotIn("demonstrated-input", args)
        self.assertEqual(args["spec"], 3)
        for valid in [
            {"kv": "k8v4", "kv-resident": 0},
            {"kv": "int8", "kv-resident": 20480},
            {"kv": "nvfp4", "kv-resident": 131072, "max-context": 131072},
            {"drafter": "mtp", "spec": 8, "prefill": 65536},
            {"drafter": "dflash2", "spec": 32, "prefill": "auto:65536"},
        ]:
            with self.subTest(valid=valid):
                self.assertEqual(p.parse_settings(valid)[0], p.DEFAULTS | valid)

    def test_invalid_parameters(self):
        for invalid in [
            {"max-context": 65536},
            {"ram-reserve-mib": 0},
            {"vram-reserve-mib": 1},
            {"spec": True},
            {"spec": 9, "drafter": "mtp"},
            {"spec": 33, "drafter": "dflash2"},
            {"kv": "k8v4", "kv-resident": 20480},
            {"kv": "k8v5", "kv-resident": 20480},
            {"kv-resident": 20479},
            {"kv-resident": 131073, "max-context": 131072},
            {"prefill": 65537},
            {"debug": True},
            {"engine": "different"},
            {"host": "0.0.0.0"},
            {"kv": "bad"},
            {"prefill": "--debug"},
            {"demonstrated-input": 9999999},
            {"resident-budget-gib": -1},
            {"drafter": "bad"},
        ]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                p.parse_settings(invalid)
        for key in [*p.DEFAULTS, "kv-resident", "resident-budget-gib"]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                p.parse_settings({key: 2**80})

    def test_arguments(self):
        args = p.arguments(self.root, p.DEFAULTS)
        for flag, v in {
            "--host": "127.0.0.1",
            "--port": "28746",
            "--alias": p.ALIAS,
            "--api-key-file": str(p.KEY),
            "--max-running": "1",
            "--conversation-cache-disk-mib": "0",
            "--conversation-cache-min-tokens": "1048577",
            "--max-context": "1048576",
            "--kv": "nvfp4",
        }.items():
            self.assertEqual(args[args.index(flag) + 1], v)
            self.assertEqual(args.count(flag), 1)
        for bad in ("--api-key", "--request-lines", "--debug", "--open"):
            self.assertNotIn(bad, args)

    def test_integrity(self):
        model = self.root / "fixture"
        cache = self.root / "cache.json"
        payload = b"synthetic bytes"
        model.write_bytes(payload)
        with patch.multiple(
            p, SHA=hashlib.sha256(payload).hexdigest(), LENGTH=len(payload)
        ):
            p.verified_pack(model, cache)
            with patch("hashlib.file_digest", side_effect=AssertionError):
                p.verified_pack(model, cache)
            model.write_bytes(payload[::-1])
            with self.assertRaises(ValueError):
                p.verified_pack(model, cache, force=True)
            model.write_bytes(b"partial")
            with self.assertRaises(ValueError):
                p.verified_pack(model, cache)

    def test_game_and_model_deferral(self):
        ps = Mock()
        for task in ("KingdomCome.exe", "BASALT.exe", "llama-server.exe"):
            ps.process_iter.return_value = [NS(info={"name": task})]
            with (
                patch.object(p, "desktop_metrics", side_effect=AssertionError),
                self.assertRaises(ValueError),
            ):
                p.guard(ps, p.DEFAULTS)

    def test_gpu_and_memory_guard(self):
        self.enterContext(patch.object(p, "commit_free_mib", return_value=25000))
        ps = Mock()
        ps.process_iter.return_value = []
        normal = {"busy": 5, "vram": 1800, "commit": 25000}
        for usage, ram in [
            ({"busy": 70}, 19000),
            ({"vram": 4096}, 19000),
            ({"commit": 2000}, 19000),
            ({}, 5000),
        ]:
            ps.virtual_memory.return_value = NS(available=ram * p.MIB)
            with (
                patch.object(p, "desktop_metrics", return_value=normal | usage),
                self.assertRaises(ValueError),
            ):
                p.guard(ps, p.DEFAULTS)
        ps.virtual_memory.return_value = NS(available=19000 * p.MIB)
        with patch.object(p, "desktop_metrics", return_value=normal):
            p.guard(ps, p.DEFAULTS)

    def test_profile_admission_boundaries(self):
        ps = Mock()
        ps.process_iter.return_value = []
        for context, reserve, ram, commit in (
            (131072, 4096, 15500, 20000),
            (524288, 4096, 15500, 20000),
            (524289, 4096, 17000, 23000),
            (1048576, 4096, 17000, 23000),
            (1048576, 15000, 19096, 23000),
        ):
            cfg = p.DEFAULTS | {"max-context": context, "ram-reserve-mib": reserve}
            for lack in ("ram", "wmi", "api", None):
                usage = {"busy": 69, "vram": 4095, "commit": commit - (lack == "wmi")}
                ps.virtual_memory.return_value = NS(
                    available=(ram - (lack == "ram")) * p.MIB
                )
                with (
                    self.subTest(context=context, reserve=reserve, lack=lack),
                    patch.object(p, "desktop_metrics", return_value=usage),
                    patch.object(
                        p, "commit_free_mib", return_value=commit - (lack == "api")
                    ),
                ):
                    if lack is None:
                        p.guard(ps, cfg)
                    else:
                        with self.assertRaisesRegex(
                            ValueError, f"{ram} MiB.*{commit} MiB"
                        ):
                            p.guard(ps, cfg)

    def test_mapped_experts(self):
        cfg, _ = p.parse_settings({"mmap-experts": True, "prefill": 128})
        self.assertIn("--mmap-experts", p.arguments(self.root, cfg))
        self.assertNotIn("--mmap-experts", p.arguments(self.root, p.DEFAULTS))
        with self.assertRaises(ValueError):
            p.parse_settings({"mmap-experts": True, "resident-budget-gib": 1.0})

    def test_commit_watcher(self):
        for values in ([1449, 1450, 1023, 980, 1449], [979], [OSError()]):
            p.save_json(p.STATE, {"id": "a" * 32})
            with (
                patch.object(p, "commit_free_mib", side_effect=values) as counter,
                patch.object(p.time, "sleep"),
                patch.object(p._thread, "interrupt_main") as interrupt,
            ):
                p.watch("a" * 32)
                interrupt.assert_called_once_with()
                self.assertEqual(counter.call_count, len(values))
                self.assertTrue(p.guard_message().startswith("Automatic stop."))

    def test_reused_pid(self):
        ps = Mock()
        proc = ps.Process.return_value
        proc.exe.return_value = sys.executable
        proc.create_time.return_value = 500.1
        rid = "f" * 32
        proc.cmdline.return_value = [sys.executable, *p.worker_args(self.root, rid)]
        state = {"pid": 111, "created": 480.0, "id": rid}
        p.save_json(p.STATE, state)
        self.assertIsNone(p.owned(ps, self.root))
        state["created"] = 500.1
        p.save_json(p.STATE, state)
        self.assertEqual(p.owned(ps, self.root), (proc, state))
        self.assertIsNone(p.owned(ps, self.root / "wrong"))
        proc.cmdline.return_value = ["python", "foreign.py"]
        p.stop(ps, p.owned(ps, self.root))
        self.assertFalse(p.request_stop(rid).exists())
        proc.kill.assert_not_called()
        proc.terminate.assert_not_called()

    def test_health_gate(self):
        proc = Mock()
        proc.net_connections.return_value = []
        valid = {
            "service": "basalt",
            "loaded": True,
            "api_key": True,
            "model": p.ALIAS,
            "max_context": 1048576,
        }
        data = {"settings": p.DEFAULTS}
        with patch.object(p.http.client, "HTTPConnection") as c:
            self.assertFalse(p.ready(proc, data))
            c.assert_not_called()
            proc.net_connections.return_value = [
                NS(status="LISTEN", laddr=NS(ip=p.HOST, port=p.PORT))
            ]
            resp = c.return_value.getresponse.return_value
            resp.status = 200
            for diff in (
                {"api_key": False},
                {"loaded": False},
                {"model": "wrong"},
                {"max_context": 65536},
                {},
            ):
                resp.read.return_value = json.dumps(valid | diff).encode()
                self.assertEqual(p.ready(proc, data), not diff)
            c.return_value.request.assert_called_with("GET", "/health")

    @unittest.skipUnless(os.name == "nt", "Windows creation flags")
    def test_failed_start_signals_only_its_own_child(self):
        class ProcessError(Exception):
            pass

        rid = "a" * 32
        replacement = "b" * 32

        def check_stop(timeout):
            self.assertTrue(p.request_stop(rid).is_file())
            self.assertFalse(p.request_stop(replacement).exists())

        for failure in (KeyboardInterrupt, ProcessError):
            child = Mock(pid=42)
            child.poll.return_value = None
            ps = Mock(Error=ProcessError)
            ps.Process.return_value.create_time.return_value = 50.0

            def fail_health(proc, data, error=failure):
                # Another session replaces the record just as inspection fails.
                p.save_json(p.STATE, {"id": replacement, "pid": proc.pid})
                raise error()

            child.wait.side_effect = check_stop
            with (
                self.subTest(failure=failure),
                patch.object(p.secrets, "token_hex", return_value=rid),
                patch.object(p.subprocess, "Popen", return_value=child),
                patch.object(p, "owned", return_value=(child, {"id": rid})),
                patch.object(p, "ready", side_effect=fail_health),
                self.assertRaises(
                    KeyboardInterrupt if failure is KeyboardInterrupt else ValueError
                ),
            ):
                p.launch_worker(ps, self.root, p.DEFAULTS, 0)
            child.wait.assert_called_once_with(timeout=60)
            child.kill.assert_not_called()
            child.terminate.assert_not_called()
            self.assertFalse(p.request_stop(rid).exists())
            self.assertEqual(p.read_json(p.STATE)["id"], replacement)

    @unittest.skipUnless(os.name == "nt", "Windows process fixture")
    def test_fallback_shortcut(self):
        # Copy just the batch file beside a dummy argv printer, never a server.
        folder = self.root / "companion folder"
        folder.mkdir()
        name = "Start fallback.cmd"
        (folder / name).write_bytes(p.HERE.with_name(name).read_bytes())
        (folder / "phoenix.py").write_text(
            "import json, sys\nprint(json.dumps(sys.argv[1:]))\n", encoding="ascii"
        )
        args = subprocess.check_output(
            [
                os.environ["COMSPEC"],
                "/d",
                "/c",
                "call",
                "companion folder\\Start fallback.cmd",
                "--home",
                "test home",
                "--no-browser",
            ],
            cwd=self.root,
            text=True,
            timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        argv = json.loads(args)
        self.assertEqual(argv[:2], ["start", "--profile"])
        self.assertEqual(Path(argv[2]), folder / "fallback.json")
        self.assertEqual(argv[3:], ["--home", "test home", "--no-browser"])

    @unittest.skipUnless(os.name == "nt", "Windows process fixture")
    def test_cli_lifecycle_offline(self):
        # The controller starts its actual hidden worker with an inert Python target.
        # Substitute the port and health checks to avoid opening a listener.
        source = self.root / "src/serve"
        source.mkdir(parents=True)
        (self.root / "src/bin").mkdir()
        (self.root / "src/bin/basalt.exe").touch()
        (source / "server.py").write_text(
            "from pathlib import Path\nimport time\n"
            "try:\n Path('ok').touch()\n for _ in range(100): time.sleep(0.1)\n"
            "except KeyboardInterrupt:\n Path('stopped').touch()\n",
            encoding="ascii",
        )
        marker = self.root / "src/ok"
        local = self.root / "Caldera-Qwen4"
        local.mkdir()
        (local / "local.key").write_text("fixture only", encoding="ascii")
        cfg = self.root / "test.json"
        p.save_json(cfg, p.DEFAULTS)
        model = self.root / "models" / p.PACK
        model.parent.mkdir()
        model.write_bytes(b"fixture")
        args = ["--home", str(self.root), "--profile", str(cfg), "--no-browser"]
        # CLI start normally exits immediately after handing control to the worker.
        # Keep its handle while testing all three invocations in one interpreter.
        children = []
        launch = subprocess.Popen

        def keep_child(*args, **kwargs):
            children.append(launch(*args, **kwargs))
            return children[-1]

        with (
            patch.dict(os.environ, LOCALAPPDATA=str(self.root)),
            patch.object(p.subprocess, "Popen", side_effect=keep_child),
            patch.multiple(
                p,
                LOCAL=local,
                STATE=local / "phoenix.json",
                KEY=local / "local.key",
                LENGTH=7,
                SHA=hashlib.sha256(b"fixture").hexdigest(),
            ),
            patch.object(p, "guard"),
            patch.object(p.socket, "socket"),
            patch.object(p, "ready", side_effect=lambda proc, data: marker.exists()),
            patch.object(p.webbrowser, "open", side_effect=AssertionError),
        ):
            try:
                for action in ["start", "status"]:
                    with patch.object(sys, "argv", ["phoenix.py", action, *args]):
                        self.assertEqual(p.main(), 0)
                self.assertTrue(marker.exists())
                with patch.object(sys, "argv", ["phoenix.py", "start", *args]):
                    # Reopening equivalent settings reuses the original worker.
                    p.save_json(cfg, {"demonstrated-input": 100})
                    self.assertEqual(p.main(), 0)
                    for change in ({"max-context": 524288}, {"prefill": 1024}):
                        p.save_json(cfg, change)
                        with self.assertRaisesRegex(ValueError, "Stop.cmd"):
                            p.main()
                        self.assertIsNone(children[0].poll())
                        self.assertFalse(
                            p.request_stop(p.read_json(p.STATE)["id"]).exists()
                        )
            finally:
                with patch.object(sys, "argv", ["phoenix.py", "stop", *args]):
                    self.assertEqual(p.main(), 0)
            self.assertEqual(len(children), 1)
            self.assertEqual(children[0].wait(timeout=2), 0)
            self.assertTrue((self.root / "src/stopped").exists())
            with patch.object(sys, "argv", ["phoenix.py", "status", *args]):
                self.assertEqual(p.main(), 1)

    @unittest.skipUnless(os.name == "nt", "Windows process fixture")
    def test_worker_control_offline(self):
        # A fake entry point records a keyboard interrupt only. No socket and no engine.
        ps = p.dependencies(self.root)
        source = self.root / "src/serve"
        source.mkdir(parents=True)
        (source / "server.py").write_text(
            "from pathlib import Path\nimport time\n"
            "try:\n Path('ok').touch()\n while True: time.sleep(0.1)\n"
            "except KeyboardInterrupt:\n Path('stopped').touch()\n",
            encoding="ascii",
        )
        marker = self.root / "src/ok"
        rid = "e" * 32
        env = os.environ.copy()
        env.update(LOCALAPPDATA=str(self.root))
        local = self.root / "Caldera-Qwen4"
        local.mkdir()
        with patch.multiple(p, LOCAL=local, STATE=local / "phoenix.json"):
            child = subprocess.Popen(
                [sys.executable, *p.worker_args(self.root, rid)],
                cwd=self.root,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            try:
                p.save_json(
                    p.STATE,
                    {
                        "id": rid,
                        "pid": child.pid,
                        "created": ps.Process(child.pid).create_time(),
                        "settings": p.DEFAULTS,
                    },
                )
                for _ in range(100):
                    if marker.exists() or child.poll() is not None:
                        break
                    time.sleep(0.1)
                self.assertTrue(marker.exists(), f"fixture failed, exit {child.poll()}")
                session = p.owned(ps, self.root)
                self.assertIsNotNone(session)
                p.stop(ps, session)
                self.assertEqual(child.wait(timeout=2), 0)
                self.assertTrue((self.root / "src/stopped").exists())
            finally:
                if child.poll() is None:
                    child.terminate()
                    child.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
