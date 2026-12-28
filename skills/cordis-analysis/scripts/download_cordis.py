#!/usr/bin/env python3
"""Put current CORDIS Horizon Europe data in the workspace.

The released plugin has a compressed copy of the official extracts built in (data/ in this skill),
refreshed weekly. It is used first: it needs no network, takes seconds and gives every user the
same result. Only when that copy is missing or older than --max-age are newer data downloaded.

Usage:
    python download_cordis.py --data-dir "<workspace>/cordis-data" [--max-age 30] [--force]

Order: fresh copy in the workspace, fresh built-in copy, cordis.europa.eu, the repository's weekly
GitHub mirror, and finally the newest older copy there is (with a warning).

Exit codes: 0 = data ready, 1 = no data from any source.
"""
import argparse
import datetime as dt
import gzip
import json
import lzma
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252 and crash on EU text
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BASE_URL = "https://cordis.europa.eu/data/"
ZIPS = [
    "cordis-HORIZONprojects-csv.zip",             # project, organization, topics, policyPriorities, euroSciVoc, ...
    "cordis-HORIZONprojectDeliverables-csv.zip",  # projectDeliverables
    "cordis-HORIZONprojectPublications-csv.zip",  # projectPublications
    "cordis-HORIZONreports-csv.zip",              # reportSummaries
]
REQUIRED = ["project.csv", "organization.csv", "topics.csv", "policyPriorities.csv",
            "projectDeliverables.csv", "projectPublications.csv"]
STAMP = "SOURCE.txt"
BUILT_IN = Path(__file__).resolve().parent.parent / "data"
# Weekly copy of the same extracts (trimmed to the columns analyse_cordis.py reads), built by the
# repository's GitHub Action. Claude's "package managers only" setting allows github.com but NOT
# raw.githubusercontent.com, so this source is a bonus, never something to rely on.
MIRROR_URL = os.environ.get(  # override only for testing
    "RF_MIRROR_BASE", "https://raw.githubusercontent.com/madsberggreen/Horizon-Europe-Consortium-Finder/data/")


def read_stamp(data_dir):
    """The fields of SOURCE.txt: source, downloaded, data date."""
    stamp = Path(data_dir) / STAMP
    if not stamp.exists():
        return {}
    pairs = (line.split(":", 1) for line in stamp.read_text(encoding="utf-8").splitlines() if ":" in line)
    return {k.strip(): v.strip() for k, v in pairs}


def as_date(text):
    try:
        return dt.date.fromisoformat(text or "")
    except ValueError:
        return None


def data_date(data_dir):
    info = read_stamp(data_dir)
    return as_date(info.get("data date")) or as_date(info.get("downloaded"))


def built_in_date():
    """Date of the copy built into the plugin, or None when it is missing or incomplete."""
    try:
        built = json.loads((BUILT_IN / "manifest.json").read_text(encoding="utf-8"))["built"]
    except (OSError, ValueError, KeyError):
        return None
    return as_date(built) if all((BUILT_IN / f"{n}.xz").exists() for n in REQUIRED) else None


def install(data_dir, write_files, source, date):
    """Write all files to a temporary folder first, so a failure never leaves a mix of old and new."""
    data_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=data_dir) as tmp:
        write_files(Path(tmp))
        for f in sorted(Path(tmp).glob("*.csv")):
            os.replace(f, data_dir / f.name)
    (data_dir / STAMP).write_text(f"source: {source}\ndownloaded: {dt.date.today().isoformat()}\n"
                                  f"data date: {date}\n", encoding="utf-8")


def install_built_in(data_dir):
    def write_files(tmp):
        for name in REQUIRED:
            with lzma.open(BUILT_IN / f"{name}.xz") as src, open(tmp / name, "wb") as dst:
                shutil.copyfileobj(src, dst)
    install(data_dir, write_files, "official CORDIS extracts built into the plugin", built_in_date())


def has_required(data_dir):
    # Older workspaces may hold the main files under their pre-2026 names.
    alt = {"project.csv": "cordis-HORIZONprojects.csv",
           "organization.csv": "cordis-HORIZONorganizations.csv"}
    return all((data_dir / f).exists() or (data_dir / alt.get(f, f)).exists() for f in REQUIRED)


def download_all(data_dir):
    # A blocked network must fail in seconds, not after the long download timeout.
    urllib.request.urlopen(urllib.request.Request(BASE_URL + ZIPS[0], method="HEAD"), timeout=10).close()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for name in ZIPS:
            print(f"Downloading {name} ...", flush=True)
            target = tmp / name
            with urllib.request.urlopen(BASE_URL + name, timeout=300) as r, open(target, "wb") as f:
                shutil.copyfileobj(r, f)
            with zipfile.ZipFile(target) as z:
                for member in z.namelist():
                    if member.endswith(".csv") and "/" not in member:
                        z.extract(member, tmp / "csv")
        data_dir.mkdir(parents=True, exist_ok=True)
        for csv in (tmp / "csv").iterdir():
            shutil.move(str(csv), data_dir / csv.name)
    (data_dir / STAMP).write_text(
        f"source: {BASE_URL} (official CORDIS Horizon Europe bulk extracts)\n"
        f"downloaded: {dt.date.today().isoformat()}\n"
        f"data date: {dt.date.today().isoformat()}\n", encoding="utf-8")


def fetch_url(url, timeout=300):
    req = urllib.request.Request(url, headers={"User-Agent": "horizon-europe-consortium-finder-plugin"})
    return urllib.request.urlopen(req, timeout=timeout)


def download_mirror(data_dir):
    with fetch_url(MIRROR_URL + "manifest.json", timeout=10) as r:
        built = json.load(r)["built"]

    def write_files(tmp):
        for name in REQUIRED:
            print(f"Downloading {name} from the GitHub mirror ...", flush=True)
            with fetch_url(MIRROR_URL + f"cordis/{name}.gz") as r, gzip.open(r) as src, \
                    open(tmp / name, "wb") as dst:
                shutil.copyfileobj(src, dst)
    install(data_dir, write_files, "weekly copy of the official CORDIS extracts (GitHub)", built)
    return built


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--max-age", type=int, default=30, help="Refresh when older than this many days")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    data_dir = Path(args.data_dir).expanduser().resolve()

    present = has_required(data_dir)
    local, built_in = (data_date(data_dir) if present else None), built_in_date()

    def fresh(date):
        return date is not None and (dt.date.today() - date).days <= args.max_age

    if not args.force:
        if fresh(built_in) and (local is None or built_in > local):
            try:
                install_built_in(data_dir)
                print(f"CORDIS data ready in {data_dir} (built into the plugin, data from {built_in}).")
                return 0
            except Exception as e:
                print(f"WARNING: the built-in CORDIS data could not be read ({type(e).__name__}: {e}).")
                built_in = None
        if fresh(local):
            print(f"CORDIS data is fresh (data from {local}). Nothing to do.")
            return 0

    source = "cordis.europa.eu"
    try:
        download_all(data_dir)
    except Exception as e:  # network blocked, portal down, disk full ...
        print(f"cordis.europa.eu not reachable ({e}). Trying the GitHub mirror ...", flush=True)
        try:
            source = f"GitHub mirror, data from {download_mirror(data_dir)}"
        except Exception as e2:
            if built_in and (local is None or built_in > local):
                try:
                    install_built_in(data_dir)
                    print(f"WARNING: no newer data could be downloaded. Using the copy built into the plugin, "
                          f"data from {built_in}. Update the plugin to get current data.")
                    return 0
                except Exception as e3:
                    print(f"WARNING: the built-in CORDIS data could not be read ({type(e3).__name__}: {e3}).")
            if present:
                print(f"WARNING: refresh failed ({e2}). Using existing local copy"
                      + (f" from {local}." if local else "."))
                return 0
            print(f"ERROR: no CORDIS data. cordis.europa.eu: {e}. GitHub mirror: {e2}. Built-in copy: missing "
                  "or unreadable. Stop here. Do not replace the analysis with web search.")
            return 1

    if not has_required(data_dir):
        print("ERROR: download finished but expected files are missing: "
              + ", ".join(f for f in REQUIRED if not (data_dir / f).exists()))
        return 1
    print(f"CORDIS data ready in {data_dir} (downloaded {dt.date.today()}, source: {source}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
