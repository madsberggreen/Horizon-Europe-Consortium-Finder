"""Proof that a result file was produced by the plugin's own data scripts.

fetch_calls.py and analyse_cordis.py write `<result>.source.json` next to their result. The PDF and
HTML report scripts refuse to run without it, so calls or partners found any other way (for example
by web search) cannot end up in a report.

This file is identical in the horizon-matching, cordis-analysis and html-report skills, because each
skill folder must work on its own. Change all three copies together.
"""
import datetime as dt
import hashlib
import json
from pathlib import Path

SCRIPTS = {"calls": "fetch_calls.py", "cordis": "analyse_cordis.py"}
NAMES = {"calls": "Horizon Europe calls", "cordis": "CORDIS"}
MAX_AGE_DAYS = {"calls": 14, "cordis": 45}  # older data still works, but the report says so


def stamp_path(result):
    return Path(str(result) + ".source.json")


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clear(result):
    """Remove an earlier result, so a failed run can never be mistaken for a new one."""
    for p in (Path(result), stamp_path(result)):
        if p.exists():
            p.unlink()


def stamp(result, kind, source, data_date):
    stamp_path(result).write_text(json.dumps({
        "kind": kind, "script": SCRIPTS[kind], "source": source, "data_date": data_date,
        "generated": dt.date.today().isoformat(), "sha256": _sha256(result),
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load(result, kind):
    """Return (data, stamp). Raises ValueError with a clear message if the result can't be trusted."""
    result, proof = Path(result), stamp_path(result)
    how = f"Run {SCRIPTS[kind]} again and use its output file unchanged. Never write this file by hand."
    if not result.is_file() or not proof.is_file():
        raise ValueError(f"NO VERIFIED {kind.upper()} DATA: {result} or {proof.name} is missing. {how}")
    info = json.loads(proof.read_text(encoding="utf-8"))
    if info.get("kind") != kind or info.get("sha256") != _sha256(result):
        raise ValueError(f"NO VERIFIED {kind.upper()} DATA: {result} was changed or belongs to another step. {how}")
    data = json.loads(result.read_text(encoding="utf-8"))
    if kind == "calls" and not data:
        raise ValueError("NO VERIFIED CALLS DATA: the search found no calls. Try broader keywords.")
    if kind == "cordis" and not data.get("top_organisations"):
        raise ValueError("NO VERIFIED CORDIS DATA: the analysis ranked no organisations. Try broader keywords.")
    return data, info


def age_warning(info):
    """A sentence for the report when the data is older than it should be, otherwise ''."""
    kind = info["kind"]
    try:
        age = (dt.date.today() - dt.date.fromisoformat(info["data_date"])).days
    except (KeyError, TypeError, ValueError):
        return f"The date of the {NAMES[kind]} data is unknown."
    if age <= MAX_AGE_DAYS[kind]:
        return ""
    return f"The {NAMES[kind]} data is {age} days old. Update the plugin to get current data."


def source_line(info):
    return f"{NAMES[info['kind']]}: {info['source']}, data from {info['data_date']}"


def check_calls(items, verified):
    """Every listed call must exist in the verified data with the same deadline. Returns the problems."""
    known = {c["identifier"]: c for c in verified}
    problems = []
    for item in items:
        ident = item.get("identifier", "")
        if ident not in known:
            problems.append(f"{ident or '(no identifier)'} is not in the verified calls")
        elif item.get("deadline") and item["deadline"] != known[ident]["deadline"]:
            problems.append(f"{ident}: deadline {item['deadline']} should be {known[ident]['deadline']}")
    return problems
