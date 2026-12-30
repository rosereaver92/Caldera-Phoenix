"""Check a disposable Caldera source tree against the release manifest, offline."""

import argparse
import hashlib
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = "bde86b041fc8f2fafcd383c5c481438c35274101"


def require(ok, message):
    if not ok:
        raise SystemExit("FAIL " + message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def data(root, name):
    path = (root / name).resolve()
    require(
        path.is_relative_to(root) and path.is_file(), "Missing or unsafe file " + name
    )
    return path.read_bytes().replace(b"\r\n", b"\n")


def check_build(path, root, expected, definitions):
    commands = json.loads(path.read_text(encoding="utf-8-sig"))
    actual = []
    for item in commands:
        cmd = item["command"]
        flags = re.findall(r"[-/]D(BASALT_PHOENIX_[A-Z_0-9]+=1)\b", cmd)
        if "BASALT_PHOENIX_" in cmd:
            require(set(flags) == set(definitions), "Unexpected compile definitions")
            unit = (Path(item["directory"]) / item["file"]).resolve()
            require(unit.is_relative_to(root), "Wrong source tree")
            actual.append(unit.relative_to(root).as_posix())
    require(
        sorted(actual) == sorted(p for p in expected if p.endswith(".cpp")),
        "Wrong translation units",
    )
    print("CMake applied the four definitions to all six intended host sources.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("state", choices=("base", "patched"))
    ap.add_argument("source", type=Path, help="Root of a separate Caldera checkout")
    ap.add_argument(
        "--compile-commands",
        type=Path,
        help="Optional Ninja compile_commands.json from the patched build",
    )
    args = ap.parse_args()
    # Collapse .. before Windows canonicalization, including in restricted shells.
    root = Path(os.path.abspath(args.source)).resolve()
    meta = json.loads(data(HERE, "provenance.json"))
    require(meta["revision"] == PIN, "Different manifest revision")
    require(
        digest(data(HERE, "grouptightprobe.patch")) == meta["patch_sha256"],
        "Patch differs",
    )
    for file, sha in meta["upstream_license_sha256"].items():
        require(
            digest(data(HERE, file)) == digest(data(root, file)) == sha,
            "Notice differs " + file,
        )
    before, after, recorded = (
        meta["original_lf_sha256"],
        meta["patched_lf_sha256"],
        meta["measured_inputs_raw_sha256"],
    )
    require(
        (len(before), len(after), len(recorded)) == (7, 10, 9), "Incomplete manifest"
    )
    expected = before if args.state == "base" else after
    for file, sha in expected.items():
        content = data(root, file)
        require(digest(content) == sha, "Content differs " + file)
        if args.state == "patched" and file in recorded:
            require(
                recorded[file] in (sha, digest(content.replace(b"\n", b"\r\n"))),
                "Measured source differs " + file,
            )
    if args.state == "base":
        require(not args.compile_commands, "Use patched with --compile-commands")
        for file in set(after) - set(before):
            require(not (root / file).exists(), "A patch header already exists " + file)
    elif args.compile_commands:
        check_build(args.compile_commands, root, after, meta["definitions"])
    print(
        f"OK {args.state} - {len(expected)} source files, patch and both notices match."
    )


if __name__ == "__main__":
    main()
