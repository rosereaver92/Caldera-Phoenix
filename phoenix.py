"""Local Windows controller for the Caldera Qwen4 35B STQ pack. Python 3.12+."""

import _thread
import argparse
import ctypes
import hashlib
import http.client
import importlib
import json
import os
import re
import runpy
import secrets
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve()
HOST, PORT = "127.0.0.1", 28746
URL = f"http://{HOST}:{PORT}/"
ALIAS = "qwen4-35b-a3b-stq"
PACK = "Qwen4-35B-A3B-STQ-3.000bpw-16GB.basalt"
LENGTH = 28_514_016_766
SHA = "68764eee99973f03d2e5a1a52f89d29207b8abf6f7c2b84c7f9f8319d48b8703"
LOCAL = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Caldera-Qwen4"
KEY = LOCAL / "local.key"
STATE = LOCAL / "phoenix.json"
MIB = 1024**2
DEFAULTS = {
    "max-context": 1048576,
    "kv": "nvfp4",
    "spec": 0,
    "prefill": "auto:8192",
    "ram-reserve-mib": 4096,
    "vram-reserve-mib": 1536,
    "checkpoint-pool-mib": 320,
    "prompt-cache": 1,
    "prompt-cache-root": 0,
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def home_folder(explicit):
    value = explicit or os.environ.get("CALDERA_HOME")
    choices = [Path(value)] if value else [HERE.parent, HERE.parent.parent]
    for folder in choices:
        if (folder / "src/serve/server.py").is_file():
            return folder.resolve()
    raise ValueError("Place Phoenix beside the Caldera src folder or set CALDERA_HOME.")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_json(path, data):
    tmp = path.with_name(path.name + "." + secrets.token_hex(6))
    tmp.write_text(json.dumps(data), encoding="utf-8")
    tmp.replace(path)


def profile(path):
    return parse_settings(read_json(path))


def parse_settings(raw):
    check(isinstance(raw, dict), "The profile must be a JSON object.")
    p = DEFAULTS | raw
    check(p.pop("engine", "current") == "current", "Use the local Qwen-only build.")
    demonstrated = p.pop("demonstrated-input", 0)
    allowed = DEFAULTS.keys() | {
        "drafter",
        "resident-budget-gib",
        "kv-resident",
        "reasoning-effort",
        "mmap-experts",
    }
    check(not p.keys() - allowed, "Unexpected profile setting. See LAUNCHER.md.")
    check(
        p["kv"] in ("int8", "nvfp4", "q4_0", "k8v4", "k8v5"), "Unsupported KV format."
    )
    check(p.get("drafter", "mtp") in ("mtp", "dflash2"), "Unsupported drafter.")
    check(type(p.get("mmap-experts", False)) is bool, "mmap-experts must be boolean.")
    check(
        not (p.get("mmap-experts") and "resident-budget-gib" in p),
        "Use either mapped experts or a resident budget.",
    )
    check(
        p.get("reasoning-effort", "none")
        in ("none", "low", "medium", "high", "xhigh", "max"),
        "Invalid reasoning effort.",
    )
    chunk = str(p["prefill"])
    check(
        chunk in ("auto", "auto:8192", "auto:16384", "auto:32768", "auto:65536")
        or (re.fullmatch(r"[1-9][0-9]{0,4}", chunk) and int(chunk) <= 65536),
        "Invalid prefill chunk size.",
    )
    # Bound every integer before passing it through the native argument parsers.
    # Memory and cache limits here are intentionally scoped to this desktop.
    limits = {
        "max-context": (131072, 1048576),
        "spec": (0, 32 if p.get("drafter") == "dflash2" else 8),
        "ram-reserve-mib": (2048, 131072),
        "vram-reserve-mib": (700, 16384),
        "checkpoint-pool-mib": (0, 32768),
        "prompt-cache": (0, 64),
        "prompt-cache-root": (0, p["max-context"]),
        "kv-resident": (0, p["max-context"]),
    }
    for name, (lo, hi) in limits.items():
        value = p.get(name, 0)
        check(
            type(value) is int and lo <= value <= hi,
            f"{name} must be an integer from {lo} through {hi}.",
        )
    if p.get("kv-resident"):
        check(
            p["kv"] not in ("k8v4", "k8v5"), "Use kv-resident 0 with hybrid KV formats."
        )
        check(p["kv-resident"] >= 20480, "KV streaming needs at least 20480 cells.")
    budget = p.get("resident-budget-gib", 1)
    check(
        type(budget) in (int, float) and 0 < budget <= 128, "Invalid expert RAM budget."
    )
    check(
        type(demonstrated) is int and 0 <= demonstrated <= p["max-context"],
        "Invalid demonstrated input.",
    )
    return p, demonstrated


def verified_pack(model, cache, *, force=False):
    stat = model.stat()
    check(
        stat.st_size == LENGTH, "Model size mismatch. A complete STQ pack is required."
    )
    fingerprint = [
        str(model.resolve()),
        stat.st_ino,
        stat.st_size,
        stat.st_mtime_ns,
        SHA,
    ]
    if not force and cache.exists() and read_json(cache) == fingerprint:
        return
    print("Verifying the model SHA-256. This can take a minute.", flush=True)
    with model.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    check(digest == SHA, "Model checksum mismatch. Startup refused.")
    check(
        model.stat().st_mtime_ns == stat.st_mtime_ns,
        "The model changed during verification.",
    )
    save_json(cache, fingerprint)


def arguments(root, settings):
    src = root / "src"
    args = [
        str(src / "serve/server.py"),
        "--engine-bin",
        str(src / "bin/basalt.exe"),
        "--model",
        str(root / "models" / PACK),
        "--alias",
        ALIAS,
        "--host",
        HOST,
        "--port",
        str(PORT),
        "--api-key-file",
        str(KEY),
        "--gpu",
        "0",
        "--vision",
        "off",
        "--image-remote-only",
        "--max-running",
        "1",
        "--ple-io",
        "direct",
        "--conversation-cache-mib",
        "0",
        # An idle slot can park a full conversation outside the RAM cache budget.
        # Set the parking threshold above every supported context.
        "--conversation-cache-min-tokens",
        "1048577",
        "--conversation-cache-disk-mib",
        "0",
        "--totals-file",
        "none",
    ]
    for k, v in settings.items():
        if k == "mmap-experts":
            if v:
                args.append("--mmap-experts")
        else:
            args.extend(["--" + k, str(v)])
    return args


def dependencies(root):
    deps = os.environ.get("CALDERA_DEPS")
    candidates = (
        [Path(deps)] if deps else [root / "deps", Path.home() / "Caldera-Huihui/deps"]
    )
    for path in candidates:
        if (path / "psutil").is_dir():
            sys.path.insert(0, str(path))
            break
    return importlib.import_module("psutil")


def desktop_metrics():
    # Obtain WDDM counters in the interactive user's session. Read aggregates only.
    ps = (
        Path(os.environ["SystemRoot"])
        / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    script = """
$ErrorActionPreference='Stop'
$gpu=Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory
$load=Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine
$os=Get-CimInstance Win32_OperatingSystem
if (!$gpu -or !$load -or !$os) {throw 'desktop metrics unavailable'}
@{vram=[int](($gpu | Measure-Object DedicatedUsage -Maximum).Maximum/1MB)
busy=[int](($load | Measure-Object UtilizationPercentage -Maximum).Maximum)
commit=[int]($os.FreeVirtualMemory/1024)} | ConvertTo-Json -Compress
"""
    r = subprocess.run(
        [str(ps), "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True,
        timeout=30,
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=False,
    )
    check(
        r.returncode == 0,
        "Cannot verify GPU occupancy. Use a regular interactive Windows session.",
    )
    return json.loads(r.stdout)


def guard(ps, settings):
    jobs = {"basalt.exe", "basalt-bench.exe", "llama-server.exe", "kingdomcome.exe"}
    check(
        not any(
            (p.info["name"] or "").lower() in jobs for p in ps.process_iter(["name"])
        ),
        "Another inference process or game is active. Finish it and try again.",
    )
    m = desktop_metrics()
    free = ps.virtual_memory().available // MIB
    m["commit"] = min(m["commit"], commit_free_mib())
    print(
        f"Available RAM {free} MiB | commit headroom {m['commit']} MiB | GPU {m['busy']}% | dedicated {m['vram']} MiB",
        flush=True,
    )
    check(
        m["busy"] < 70 and m["vram"] < 4096,
        "The GPU is busy. No processes were stopped.",
    )
    ram_floor, commit_floor = (
        (15500, 20000) if settings["max-context"] <= 524288 else (17000, 23000)
    )
    required_ram = max(ram_floor, settings["ram-reserve-mib"] + 4096)
    check(
        free >= required_ram and m["commit"] >= commit_floor,
        f"This profile needs {required_ram} MiB available RAM and {commit_floor} MiB "
        "commit headroom. Close idle applications and try again.",
    )


class PerformanceInfo(ctypes.Structure):
    """Windows PERFORMANCE_INFORMATION. SIZE_T fields use the host pointer width."""

    _fields_ = (
        [("cb", ctypes.c_uint32)]
        + [
            (name, ctypes.c_size_t)
            for name in (
                "CommitTotal",
                "CommitLimit",
                "CommitPeak",
                "PhysicalTotal",
                "PhysicalAvailable",
                "SystemCache",
                "KernelTotal",
                "KernelPaged",
                "KernelNonpaged",
                "PageSize",
            )
        ]
        + [
            (name, ctypes.c_uint32)
            for name in ("HandleCount", "ProcessCount", "ThreadCount")
        ]
    )


def commit_free_mib():
    info = PerformanceInfo()
    info.cb = ctypes.sizeof(info)
    if (
        not ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(info), info.cb)
        or not info.PageSize
    ):
        raise OSError("Windows commit measurement unavailable.")
    return max(0, (info.CommitLimit - info.CommitTotal) * info.PageSize // MIB)


def guard_message():
    if STATE.exists():
        return read_json(STATE).get("guard", "")
    return ""


def watch(run_id):
    """Ask this process's main thread to take Caldera's normal Ctrl+C path."""
    marker = request_stop(run_id)
    low = 0
    while True:
        if marker.exists():
            marker.unlink(missing_ok=True)
            break
        try:
            available = commit_free_mib()
            low = low + 1 if available < 1450 else 0
            if low < 3 and available >= 980:
                time.sleep(0.5)
                continue
            reason = f"Windows commit headroom fell to {available} MiB."
        except OSError:
            reason = "Windows commit monitor failed."
        try:
            data = read_json(STATE)
            if data["id"] == run_id:
                data["guard"] = (
                    "Automatic stop. "
                    + reason
                    + " Free memory and restart with a verified smaller profile."
                )
                save_json(STATE, data)
        finally:
            _thread.interrupt_main()
        return
    _thread.interrupt_main()


def owned(ps, root):
    if not STATE.exists():
        return None
    data = read_json(STATE)
    check(
        isinstance(data, dict) and re.fullmatch("[0-9a-f]{32}", data.get("id", "")),
        "Invalid session state.",
    )
    check(type(data.get("pid")) is int and data["pid"] > 0, "Invalid session PID.")
    try:
        proc = ps.Process(data["pid"])
        if abs(proc.create_time() - data["created"]) > 0.01:
            return None
        actual = Path(proc.exe())
        expected = Path(sys.executable).resolve()
        # Some Windows sessions omit the DOS drive in psutil's native-device path.
        if actual.root and not actual.drive:
            actual = Path(expected.drive + str(actual))
        if actual.resolve() != expected:
            return None
        if proc.cmdline() != [sys.executable, *worker_args(root, data["id"])]:
            return None
        return proc, data
    except ps.NoSuchProcess:
        return None
    except ps.AccessDenied:
        raise ValueError("Session ownership cannot be verified.") from None


def worker_args(root, run_id):
    return [
        "-I",
        "-B",
        "-u",
        str(HERE),
        "_worker",
        "--home",
        str(root),
        "--run-id",
        run_id,
    ]


def ready(proc, data):
    # Check ownership before talking to an HTTP listener. No key goes to /health.
    try:
        if not any(
            c.status == "LISTEN" and c.laddr.ip == HOST and c.laddr.port == PORT
            for c in proc.net_connections(kind="tcp")
        ):
            return False
        conn = http.client.HTTPConnection(HOST, PORT, timeout=2)
        try:
            conn.request("GET", "/health")
            r = conn.getresponse()
            if r.status != 200:
                return False
            meta = json.loads(r.read(65536))
        finally:
            conn.close()
        return (
            meta.get("service") == "basalt"
            and meta.get("loaded") is True
            and meta.get("api_key") is True
            and meta.get("model") == ALIAS
            and meta.get("max_context") == data["settings"]["max-context"]
        )
    except (OSError, http.client.HTTPException, json.JSONDecodeError):
        return False


def describe(data):
    n = data["demonstrated"]
    print(
        f"Context limit {data['settings']['max-context']:,} | highest verified input in this profile: {f'{n:,}' if n else 'not recorded'}"
    )
    print(f"{URL}  |  {ALIAS}")
    print(
        "Use Show key.cmd if the local page asks for a key. Stop.cmd releases the model."
    )


def request_stop(run_id):
    return LOCAL / f"stop-{run_id}"


def worker(ps, root, run_id):
    check(re.fullmatch("[0-9a-f]{32}", run_id), "Invalid control ID.")
    for _ in range(100):
        session = owned(ps, root)
        if session and session[0].pid == os.getpid() and session[1]["id"] == run_id:
            break
        time.sleep(0.1)
    else:
        raise ValueError("No matching startup record.")
    settings, _ = parse_settings(session[1]["settings"])
    src = root / "src"
    sdk = Path(os.environ.get("CALDERA_ROCM", root / "tools/rocm"))
    if not (sdk / "bin").is_dir() and "CALDERA_ROCM" not in os.environ:
        sdk = Path.home() / "Caldera-Huihui/rocm"
    runtime = root / "runtime/phoenix"
    runtime.mkdir(exist_ok=True, parents=True)
    os.environ.update(
        HIP_PLATFORM="amd",
        HIP_VISIBLE_DEVICES="0",
        HIP_PATH=str(sdk),
        ROCM_PATH=str(sdk),
        HOME=str(runtime),
        USERPROFILE=str(runtime),
        PATH=os.pathsep.join(
            [str(sdk / "bin"), str(sdk / "lib/llvm/bin"), os.environ["PATH"]]
        ),
    )
    sys.path[:0] = [str(src), str(src / "tools")]
    sys.argv = arguments(root, settings)
    os.chdir(src)
    threading.Thread(target=watch, args=(run_id,), daemon=True).start()
    runpy.run_path(sys.argv[0], run_name="__main__")


def stop(ps, session):
    if session is None:
        print("No matching Phoenix worker. Nothing was stopped.")
        return
    proc, data = session
    request_stop(data["id"]).touch(exist_ok=True)
    try:
        proc.wait(timeout=60)
    except ps.TimeoutExpired:
        raise ValueError(
            "Shutdown still pending. No process was forced closed."
        ) from None
    print("Phoenix worker exited.")


def launch_worker(ps, root, settings, demonstrated):
    run_id = secrets.token_hex(16)
    child = None
    success = False
    try:
        child = subprocess.Popen(
            [sys.executable, *worker_args(root, run_id)],
            cwd=root,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        data = {
            "pid": child.pid,
            "created": ps.Process(child.pid).create_time(),
            "id": run_id,
            "settings": settings,
            "demonstrated": demonstrated,
        }
        save_json(STATE, data)
        print("Loading Qwen4 on GPU 0...", flush=True)
        for _ in range(360):
            code = child.poll()
            if code is not None:
                raise ValueError(
                    guard_message()
                    or f"Startup stopped (exit {code}). Check runtime/phoenix/.cache/basalt for the engine diagnostic."
                )
            session = owned(ps, root)
            if (
                session
                and session[0].pid == child.pid
                and session[1]["id"] == run_id
                and ready(*session)
            ):
                describe(data)
                success = True
                return
            time.sleep(1)
        raise ValueError("Startup timed out.")
    except ps.Error:
        raise ValueError("Cannot verify worker ownership or readiness.") from None
    finally:
        # Use our launch token and process handle even if psutil or STATE failed.
        # Never signal an existing session or a replacement at the same PID.
        if not success and child is not None and child.poll() is None:
            marker = request_stop(run_id)
            marker.touch(exist_ok=True)
            try:
                child.wait(timeout=60)
            except subprocess.TimeoutExpired:
                print("Shutdown pending. Check Status.cmd.", file=sys.stderr)
            else:
                marker.unlink(missing_ok=True)


def start(ps, root, flags):
    import msvcrt

    with (LOCAL / "launch.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        path = flags.profile or HERE.with_name("profile.json")
        settings, n = profile(
            path if flags.profile or path.exists() else root / "profile.json"
        )
        session = owned(ps, root)
        if session:
            check(
                session[1]["settings"] == settings,
                "Phoenix is running with different settings. Finish the current "
                "response and use Stop.cmd before switching profiles.",
            )
            check(
                ready(*session),
                "Phoenix is starting or still stopping. Check Status.cmd.",
            )
            describe(session[1])
        else:
            try:
                with socket.socket() as s:
                    s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                    s.bind((HOST, PORT))
            except OSError:
                raise ValueError(
                    f"Port {PORT} is unavailable. No other process was stopped."
                ) from None
            check(
                (root / "src/bin/basalt.exe").is_file(), "Missing src/bin/basalt.exe."
            )
            verified_pack(
                root / "models" / PACK, LOCAL / "verified.json", force=flags.rehash
            )
            guard(ps, settings)
            if not KEY.exists():
                with KEY.open("x", encoding="ascii") as f:
                    print(secrets.token_urlsafe(32), file=f)
            check(KEY.is_file() and KEY.stat().st_size > 0, "Missing local key.")
            launch_worker(ps, root, settings, n)
    if not flags.no_browser:
        webbrowser.open(URL)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "status", "stop", "_worker"])
    parser.add_argument("--home", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--run-id", help=argparse.SUPPRESS)
    parser.add_argument("--rehash", action="store_true")
    flags = parser.parse_args()
    check(
        os.name == "nt" and sys.version_info >= (3, 12),
        "Windows and Python 3.12+ required.",
    )
    root = home_folder(flags.home)
    ps = dependencies(root)
    if flags.action == "_worker":
        worker(ps, root, flags.run_id)
    elif flags.action == "stop":
        stop(ps, owned(ps, root))
    elif flags.action == "status":
        session = owned(ps, root)
        if session and ready(*session):
            describe(session[1])
            return 0
        print(
            guard_message()
            or ("Loading or stopping." if session else "No matching Phoenix session.")
        )
        return 1
    else:
        LOCAL.mkdir(exist_ok=True, parents=True)
        start(ps, root, flags)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("Phoenix interrupted. Check Status.cmd.", file=sys.stderr)
        sys.exit(130)
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        subprocess.TimeoutExpired,
        ImportError,
    ) as exc:
        print(
            "Phoenix:",
            exc if type(exc) is ValueError else type(exc).__name__,
            file=sys.stderr,
        )
        sys.exit(2)
