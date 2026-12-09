#!/usr/bin/env python3
"""Fetch OPEN/FORTHCOMING Horizon Europe calls from the EU Funding & Tenders API.

Usage:
    python fetch_calls.py --out calls_verified.json "keyword one" "keyword two" ...
    python fetch_calls.py --details TOPIC-ID [TOPIC-ID ...]    # full topic text incl. Expected Outcome
    python fetch_calls.py --selftest                           # test the built-in data, no network needed

Prints a compact table (identifier | status | deadline | title) — summaries are
stored in the JSON only, so the chat context is not flooded. Read summaries
selectively for the calls you shortlist.

Sources, in this order: the EU servers (live), the repository's weekly GitHub mirror, and the
copy built into this skill (data/). The last one needs no network at all, so call search works
in every Claude setup. The copies hold all open and forthcoming topics with full descriptions.

Next to the output file the script writes <out>.source.json. The report scripts require it.
"""
import argparse
import datetime as dt
import gzip
import html
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

import provenance

try:
    import requests
except ImportError:  # only the live search needs it; the mirror and the built-in data don't
    requests = None

for _stream in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252 and crash on EU text
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

API_URL = "https://api.tech.ec.europa.eu/search-api/prod/rest/search"
TOPIC_URL = "https://ec.europa.eu/info/funding-tenders/opportunities/data/topicDetails/{}.json"
MIRROR_BASE = os.environ.get(  # override only for testing
    "RF_MIRROR_BASE", "https://raw.githubusercontent.com/madsberggreen/Horizon-Europe-Consortium-Finder/data/")
MIRROR_URL = MIRROR_BASE + "calls/open-calls.json.gz"
MIRROR_MANIFEST = MIRROR_BASE + "manifest.json"
BUILT_IN = Path(__file__).resolve().parent.parent / "data"
TIMEOUT = (8, 30)  # seconds to connect / to answer; a blocked network must fail fast
# OPEN=31094502, FORTHCOMING=31094501, CLOSED=31094503 (never include)
ALLOWED = {"31094502": "OPEN", "31094501": "FORTHCOMING"}
HORIZON_EUROPE = "43108390"  # frameworkProgramme id of Horizon Europe
# The same filter the Funding & Tenders portal sends. Without it the search returns
# organisations, news and closed calls, and the open topics drown in them.
QUERY = {"bool": {"must": [
    {"terms": {"type": ["1"]}},                     # calls for proposals (topics)
    {"terms": {"status": list(ALLOWED)}},           # open + forthcoming only
    {"term": {"programmePeriod": "2021 - 2027"}},
    {"terms": {"frameworkProgramme": [HORIZON_EUROPE]}},
]}}


def first(m, *keys):
    for k in keys:
        v = m.get(k)
        if v:
            return v[0] if isinstance(v, list) else v
    return ""


def search(keyword, page):
    if requests is None:
        raise RuntimeError("the Python package 'requests' is not installed")
    files = {"query": ("blob", json.dumps(QUERY), "application/json"),
             "languages": ("blob", json.dumps(["en"]), "application/json")}
    params = {"apiKey": "SEDIA", "text": keyword, "pageSize": 50, "pageNumber": page}
    resp = requests.post(API_URL, params=params, files=files, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json().get("results", [])


def fetch(keywords):
    """Live search. Returns (calls, reached) — reached is False when every request failed."""
    today = dt.date.today().isoformat()
    all_calls = {}  # keyed by topic identifier — deduplication built in
    reached = False
    for keyword in keywords:
        for page in (1, 2):  # 2 pages = up to 100 results per keyword
            try:
                results = search(keyword, page)
                reached = True
            except Exception as e:
                print(f"ERROR '{keyword}' p{page}: {e}", file=sys.stderr)
                if not reached:
                    break  # first request failed: the API is most likely blocked, don't hammer it
                continue
            for item in results:
                m = item.get("metadata", {})
                raw_status = first(m, "status", "sortStatus")
                if raw_status not in ALLOWED:
                    continue  # discard CLOSED and everything else
                if first(m, "frameworkProgramme") != HORIZON_EUROPE:
                    continue  # discard non-Horizon Europe
                ident = first(m, "identifier")  # the topic, not the call it belongs to
                if not ident or ident in all_calls:
                    continue
                # Multi-stage topics list several deadlines; the last one decides whether it is still live.
                deadlines = sorted(d[:10] for d in (m.get("deadlineDate") or []) if d)
                if deadlines and deadlines[-1] < today:
                    continue  # portal still says OPEN/FORTHCOMING, but every deadline has passed
                # Always build the topic URL deterministically — never trust the API's URL field.
                topic_url = ("https://ec.europa.eu/info/funding-tenders/opportunities/portal/"
                             f"screen/opportunities/topic-details/{ident}")
                all_calls[ident] = {
                    "identifier": ident,
                    "call_identifier": first(m, "callIdentifier"),
                    "title": first(m, "title") or item.get("title") or item.get("summary") or "",
                    "status_label": ALLOWED[raw_status],
                    "deadline": next((d for d in deadlines if d >= today), deadlines[-1] if deadlines else ""),
                    "opening_date": first(m, "startDate", "openingDate")[:10],
                    "budget_raw": str(first(m, "budgetOverview", "budget")),
                    "type": first(m, "typesOfAction", "typeOfAction"),
                    "url": topic_url,
                    "summary": (item.get("summary") or item.get("content") or "")[:500],
                    "matched_keyword": keyword,
                }
            time.sleep(0.3)
        if not reached:
            break
    return list(all_calls.values()), reached


_mirror = None


def download_mirror():
    agent = {"User-Agent": "horizon-europe-consortium-finder-plugin"}
    with urllib.request.urlopen(urllib.request.Request(MIRROR_MANIFEST, headers=agent), timeout=10) as r:
        built = json.load(r)["built"]
    with urllib.request.urlopen(urllib.request.Request(MIRROR_URL, headers=agent), timeout=30) as r:
        topics = json.loads(gzip.decompress(r.read()).decode("utf-8"))
    return topics, built, "weekly copy of the EU Funding & Tenders Portal (GitHub)"


def load_built_in():
    built = json.loads((BUILT_IN / "manifest.json").read_text(encoding="utf-8"))["built"]
    topics = json.loads(gzip.decompress((BUILT_IN / "open-calls.json.gz").read_bytes()).decode("utf-8"))
    return topics, built, "copy of the EU Funding & Tenders Portal built into the plugin"


def load_mirror():
    """All open/forthcoming topics, the date of the copy and its name: the mirror, else the built-in copy."""
    global _mirror
    if _mirror is None:
        try:
            _mirror = download_mirror()
        except Exception as e:
            print(f"GitHub mirror not reachable ({type(e).__name__}). Using the data built into the plugin.",
                  file=sys.stderr)
            _mirror = load_built_in()
    return _mirror


STOP = {"and", "of", "the", "for", "in", "on", "to", "a", "with"}


def stem(w):
    # Crude English normalisation so "textiles" matches "textile" and "studies" matches "study".
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def words(text):
    return {stem(w) for w in re.findall(r"[a-z0-9]+", str(text).lower()) if w not in STOP}


def fetch_from_mirror(keywords):
    """Local keyword search over the mirror, shaped like the live results."""
    topics, built, name = load_mirror()
    today = dt.date.today().isoformat()
    if not any((t.get("deadlines") or [""])[-1] >= today for t in topics):
        raise RuntimeError(f"the copy from {built} is too old: every deadline has passed. Update the plugin")
    all_calls = {}
    for keyword in keywords:
        kw = words(keyword)
        if not kw:
            continue
        scored = []
        for t in topics:
            deadlines = t.get("deadlines") or []
            if deadlines and deadlines[-1] < today:
                continue
            title, tags, body = words(t["title"]), words(" ".join(t.get("keywords") or [])), words(t.get("description", ""))
            in_head = len(kw & (title | tags))
            in_body = len(kw & body)
            if in_head == 0 and in_body < len(kw):
                continue  # a single word buried in a long description is not a match
            scored.append((in_head * 3 + in_body, t))
        for _, t in sorted(scored, key=lambda x: -x[0])[:100]:
            if t["identifier"] in all_calls:
                continue
            deadlines = t.get("deadlines") or []
            all_calls[t["identifier"]] = {
                "identifier": t["identifier"],
                "call_identifier": t.get("call_identifier", ""),
                "title": t["title"],
                "status_label": t["status_label"],
                "deadline": next((d for d in deadlines if d >= today), deadlines[-1] if deadlines else ""),
                "opening_date": t.get("opening_date", ""),
                "budget_raw": t.get("budget_raw", ""),
                "type": t.get("type", ""),
                "url": t["url"],
                "summary": t.get("description", "")[:500],
                "matched_keyword": keyword,
            }
    return list(all_calls.values()), built, name


def details(ids):
    """Print each topic's full description (scope and Expected Outcome), live or from the mirror."""
    live = requests is not None
    missing = []
    for ident in ids:
        text, source = "", ""
        try:
            if not live:
                raise RuntimeError("live portal not available")
            try:
                r = requests.get(TOPIC_URL.format(ident.lower()), timeout=TIMEOUT)
            except requests.RequestException:
                live = False  # blocked: don't wait for it again for every topic
                raise
            r.raise_for_status()
            raw = r.json().get("TopicDetails", {}).get("description", "")
            text = re.sub(r"\n{3,}", "\n\n", re.sub(r"<[^>]+>", "\n", raw))
            source = "EU Funding & Tenders Portal"
        except Exception:
            try:
                topics, built, name = load_mirror()
                t = next((t for t in topics if t["identifier"].lower() == ident.lower()), None)
                if t:
                    text, source = t.get("description", ""), f"{name}, {built}"
            except Exception as e:
                source = f"not available ({e})"
        print(f"===== {ident}  [source: {source or 'not found'}]")
        text = html.unescape(text).strip()
        if not text:
            missing.append(ident)
        print(text[:12000] or "No description found for this identifier.")
        print()
    if missing:
        print("ERROR: no topic text for " + ", ".join(missing) + ". Do not use these topics in a shortlist "
              "and do not replace the text with web search.")
        sys.exit(1)


def parse_budget(raw, ident):
    """This topic's own budget from the API's raw budget JSON.

    The JSON lists every topic of the parent call, so only the actions whose name starts
    with this topic's identifier count. Returns e.g. "EUR 20.0M (about 5 grants of EUR 3.5-4.0M)".
    """
    if not raw or raw in ("", "None", "[]", "{}"):
        return "See portal"
    try:
        data = json.loads(raw) if isinstance(raw, str) else raw
    except Exception:
        return "See portal"
    total, grants, lo, hi = 0, 0, None, None
    seen = set()  # some topics repeat one shared budget for each action type (e.g. MSCA DN / DN-JD / DN-ID)
    for actions in (data.get("budgetTopicActionMap") or {}).values():
        for action in actions or []:
            name = str(action.get("action", "")).strip().upper()
            if not (name == ident.upper() or name.startswith(ident.upper() + " ")):
                continue
            shared = tuple(sorted((str(k), str(v)) for k, v in (action.get("budgetYearMap") or {}).items()))
            if shared in seen:
                continue
            seen.add(shared)
            for v in (action.get("budgetYearMap") or {}).values():
                try:
                    total += int(float(v))
                except Exception:
                    pass
            try:
                grants += int(action.get("expectedGrants") or 0)
            except Exception:
                pass
            for key, pick in (("minContribution", min), ("maxContribution", max)):
                try:
                    val = float(action.get(key) or 0)
                except Exception:
                    val = 0
                if val > 0:
                    if key == "minContribution":
                        lo = val if lo is None else pick(lo, val)
                    else:
                        hi = val if hi is None else pick(hi, val)
    if total <= 0:
        return "See portal"
    text = f"EUR {total/1_000_000:.1f}M"
    if grants and lo and hi:
        size = f"EUR {lo/1e6:.1f}M" if lo == hi else f"EUR {lo/1e6:.1f}-{hi/1e6:.1f}M"
        text += f" (about {grants} grant{'s' if grants != 1 else ''} of {size})"
    return text


CLUSTER_PREFIXES = [
    ("HORIZON-MISS", "Missions"), ("HORIZON-CL2", "Cluster 2 (Culture, Creativity, Society)"),
    ("HORIZON-CL3", "Cluster 3 (Civil Security)"), ("HORIZON-CL4", "Cluster 4 (Digital, Industry, Space)"),
    ("HORIZON-CL5", "Cluster 5 (Climate, Energy, Mobility)"),
    ("HORIZON-CL6", "Cluster 6 (Food, Bioeconomy, Environment)"),
    ("HORIZON-CL1", "Cluster 1 (Health)"), ("HORIZON-NEB", "New European Bauhaus"),
    ("HORIZON-EIE", "Innovation Ecosystems"), ("HORIZON-ERC", "ERC"),
    ("HORIZON-MSCA", "MSCA"), ("HORIZON-WIDERA", "Widening/ERA"), ("HORIZON-INFRA", "Research Infrastructures"),
]


def cluster(ident):
    for prefix, name in CLUSTER_PREFIXES:
        if ident.startswith(prefix):
            return name
    return "Other"


def selftest():
    """Prove that call search works here without any network: built-in data only."""
    global _mirror
    try:
        _mirror = load_built_in()
        topics, built, _ = _mirror
        calls, _, _ = fetch_from_mirror(["education", "artificial intelligence", "climate"])
        with_text = sum(1 for t in topics if "Expected Outcome" in t.get("description", ""))
        if len(topics) < 50 or len(calls) < 5 or with_text < len(topics) * 0.5:
            raise RuntimeError(f"incomplete data ({len(topics)} topics, {with_text} with text, {len(calls)} matches)")
    except Exception as e:
        print(f"FAIL calls: {type(e).__name__}: {e}")
        return 1
    print(f"OK calls: {len(topics)} built-in topics from {built}, {len(calls)} found in a test search")
    return 0


def main():
    if "--selftest" in sys.argv[1:]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="calls_verified.json")
    ap.add_argument("--details", action="store_true", help="Treat the arguments as topic IDs and print their full text")
    ap.add_argument("keywords", nargs="+")
    args = ap.parse_args()

    if args.details:
        details(args.keywords)
        return

    provenance.clear(args.out)
    calls, reached = fetch(args.keywords)
    source, data_date = "EU Funding & Tenders API (live)", dt.date.today().isoformat()
    if not reached:
        print("The EU Funding & Tenders API is not reachable from here. Using a copy ...", file=sys.stderr)
        try:
            calls, data_date, source = fetch_from_mirror(args.keywords)
        except Exception as e:
            print(f"ERROR: no verified calls available ({e}). Stop here. Do not search the web for calls.")
            sys.exit(1)
    for c in calls:
        c["budget"] = parse_budget(c.pop("budget_raw"), c["identifier"])
        c["cluster"] = cluster(c["identifier"])
    calls.sort(key=lambda c: (c["deadline"] or "9999"))

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(calls, f, indent=2, ensure_ascii=False)
    provenance.stamp(args.out, "calls", source, data_date)

    print(f"Verified OPEN/FORTHCOMING Horizon Europe calls: {len(calls)}  (saved to {args.out})")
    print(f"Source: {source}, data from {data_date}")
    print(f"{'IDENTIFIER':<50} {'STATUS':<12} {'DEADLINE':<11} TITLE")
    for c in calls:
        print(f"{c['identifier']:<50} {c['status_label']:<12} {c['deadline']:<11} {c['title'][:70]}")
    print("\nThese identifiers are the ONLY valid identifiers. Never use one that is not in this list.")


if __name__ == "__main__":
    main()
