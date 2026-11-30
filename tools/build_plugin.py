#!/usr/bin/env python3
"""Build the plugin that users install: the code from `main` plus the current EU data.

The data is never committed to `main`. The Release workflow publishes the result on the `release`
branch, which always holds exactly one commit, so old data versions are not kept.

Usage:
    python tools/build_plugin.py --mirror mirror --out dist/plugin [--zip dist]

--mirror is the output of build_data_mirror.py (the same files as the `data` branch).
--zip also writes horizon-europe-consortium-finder-<version>.plugin, for "install from a file".

The version is <major>.<minor> from plugin.json plus the build time (UTC), for example
3.3.202611301405, so Claude sees every build as an update. The script runs both self-tests on the
finished plugin and stops if one fails, so broken data is never published.
"""
import argparse
import datetime as dt
import gzip
import json
import lzma
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "plugins" / "research-funding"
MAX_MB = 100  # Claude allows 200 MB per plugin


def add_data(mirror, plugin):
    manifest = json.loads((mirror / "manifest.json").read_text(encoding="utf-8"))
    note = json.dumps({"built": manifest["built"], "calls": manifest["calls"],
                       "cordis_rows": manifest["cordis_rows"]}, indent=2) + "\n"
    calls, cordis = (plugin / "skills" / s / "data" for s in ("horizon-matching", "cordis-analysis"))
    for folder in (calls, cordis):
        folder.mkdir()
        (folder / "manifest.json").write_text(note, encoding="utf-8")
    shutil.copyfile(mirror / "calls" / "open-calls.json.gz", calls / "open-calls.json.gz")
    for name, expected in manifest["cordis_rows"].items():
        raw = gzip.decompress((mirror / "cordis" / f"{name}.gz").read_bytes())
        if raw.count(b"\n") <= expected:  # header + one line or more per row
            raise SystemExit(f"{name}: incomplete, expected {expected} rows")
        (cordis / f"{name}.xz").write_bytes(lzma.compress(raw, preset=6))  # 9 needs much more memory to unpack
    return manifest["built"]


def set_version(plugin):
    path = plugin / ".claude-plugin" / "plugin.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    major, minor = meta["version"].split(".")[:2]
    meta["version"] = f"{major}.{minor}.{dt.datetime.now(dt.timezone.utc):%Y%m%d%H%M}"
    path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return meta["version"]


def selftest(plugin):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    for skill, script in (("horizon-matching", "fetch_calls.py"), ("cordis-analysis", "analyse_cordis.py")):
        cmd = [sys.executable, str(plugin / "skills" / skill / "scripts" / script), "--selftest"]
        if subprocess.run(cmd, env=env).returncode:
            raise SystemExit("Self-test failed. Nothing should be published.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mirror", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--zip", type=Path)
    args = ap.parse_args()
    if args.out.exists():
        raise SystemExit(f"{args.out} already exists. Choose a new folder or remove it first.")

    shutil.copytree(SOURCE, args.out, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "data"))
    built = add_data(args.mirror, args.out)
    version = set_version(args.out)
    selftest(args.out)

    files = sorted(f for f in args.out.rglob("*") if f.is_file())
    size = sum(f.stat().st_size for f in files) / 1e6
    if size > MAX_MB:
        raise SystemExit(f"The plugin is {size:.0f} MB; the limit set here is {MAX_MB} MB.")
    print(f"Built version {version}: {len(files)} files, {size:.1f} MB, data from {built}")
    if args.zip:
        args.zip.mkdir(parents=True, exist_ok=True)
        target = args.zip / f"horizon-europe-consortium-finder-{version}.plugin"
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
            for f in files:
                z.write(f, f.relative_to(args.out).as_posix())
        print(f"Installation file: {target} ({target.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
