"""Resolve the pinned Go toolchain and output location for blocking harnesses."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def configure(default_output):
    parser = argparse.ArgumentParser(description="Run a Go 1.20.14 blocking-pattern experiment.")
    parser.add_argument("--go", help="Go executable; overrides GO_EXE, the portable cache and PATH")
    parser.add_argument("--output", type=Path, default=default_output,
                        help="Result directory; use a new directory to preserve recorded evidence")
    args = parser.parse_args()
    portable = ROOT / ".cache/nonblocking-toolchain/go/bin/go.exe"
    selected = args.go or os.environ.get("GO_EXE")
    if not selected:
        selected = str(portable) if portable.is_file() else shutil.which("go")
    if not selected:
        parser.error("Go not found. Run scripts/dynamic/nonblocking/prepare_toolchain.py, "
                     "pass --go <executable>, set GO_EXE, or install Go on PATH.")
    go = Path(shutil.which(selected) or selected).expanduser().resolve()
    if not go.is_file():
        parser.error(f"Go executable not found: {go}")
    env = dict(os.environ)
    env["PATH"] = str(go.parent) + os.pathsep + env.get("PATH", "")
    env["GOROOT"] = str(go.parent.parent)
    env["GOPATH"] = str(ROOT / ".cache/blocking-gopath")
    env["GOCACHE"] = str(ROOT / ".cache/blocking-gocache")
    try:
        version = subprocess.run([str(go), "version"], env=env, check=True,
                                 capture_output=True, text=True, encoding="utf-8",
                                 errors="replace").stdout.strip()
    except (OSError, subprocess.CalledProcessError) as error:
        parser.error(f"Cannot execute Go: {error}")
    if not version.startswith("go version go1.20.14 "):
        parser.error(f"Expected Go 1.20.14; got {version!r}. Select the baseline with --go.")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    print(f"Toolchain: {version} ({go})")
    return str(go), env, output
