"""Run the published offline checks from a clean checkout, without inference."""

import hashlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def check_files():
    count = 0
    for package in ("night/SHA256SUMS.txt", "reader/CHECKSUMS.sha256"):
        manifest = HERE / package
        for line in manifest.read_text(encoding="utf-8").splitlines():
            digest, name = line.split("  ", 1)
            path = manifest.parent / name
            if (
                path.resolve().parent != manifest.parent
                or hashlib.sha256(path.read_bytes()).hexdigest() != digest
            ):
                raise ValueError(
                    f"Check the original file and its line endings: {name}"
                )
            count += 1
    if count != 14:
        raise ValueError("Incomplete file list")
    print(f"Verified {count} reader and results files", flush=True)


def run(*args):
    print("Running", *args, flush=True)
    # Suppress simulated launcher messages during the mocked unit tests.
    stdout = subprocess.DEVNULL if args[0] == "-m" else None
    subprocess.run(
        [sys.executable, "-I", "-B", *args], cwd=ROOT, check=True, stdout=stdout
    )


if __name__ == "__main__":
    check_files()
    for directory in [".", "source-check", "helper-example"]:
        run("-m", "unittest", "discover", "-s", directory, "-p", "test_*.py")
    for script in [
        "benchmarks/verify.py",
        "3.0.1/reader/test_revisit.py",
        "3.0.1/hermes/test_profiles.py",
        "3.0.1/notebook/try_notebook.py",
        "3.0.1/recheck.py",
        "3.0.1/structured/verify_runs.py",
        "3.0.1/studies/verify.py",
    ]:
        run(script)
    print("All offline checks passed. No live model was run.")
