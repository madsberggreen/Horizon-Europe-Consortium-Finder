---
name: html-report
description: Converts pipeline outputs into a self-contained interactive HTML report with tabs for profile, intelligence, matched calls, collaboration institutions, and action plan. Use when asked to generate a report, briefing, or HTML output for a researcher.
---

# HTML Briefing Report

Renders a self-contained, offline HTML briefing from the researcher's pipeline files. **The layout is frozen inside `scripts/build_report.py`** (canonical 2026-04-15 design) — you produce only a content JSON; the script owns all CSS, tabs, components, and runs link verification before writing. Never hand-write the HTML.

## Inputs

Read the researcher's latest files (newest date wins): `profil.md` / `profile/*.md`, `intelligence/*.md`, `calls/*.md`, `cordis/*.md`, `pitches/*.md`.

## Build the content JSON

Schema and block types (`h3`, `p`, `kv`, `ul`/`ol`, `table`, `callout`, `pills`, `letter`) are documented at the top of `scripts/build_report.py`. Five fixed tabs — English labels are hardcoded in the script: Profile | Proposal Intelligence | Matched Calls | Partner Institutions | Action Plan.

Content rules per tab:

1. **profile** — kv block (name, title, institution, ORCID as link, career stage), research areas, methods, keyword pills, current projects, EU-funding history. Start the tab with a `callout` stating the sources: "Based on publicly available data only" (Simple mode) or "Based on public data and your own input: [file names]" (Advanced mode). In Advanced mode, add the INTENDED DIRECTION section right after the kv block.
2. **intelligence** — the five PI sections; COST Actions first among networks; portfolio as a table with linked acronyms.
3. **calls** — scoring-note paragraph, top-matches table (score cells as "NN/20" — auto-badged), one "Why it fits" h3+ul per shortlisted call (policy anchors + recommended role), monitoring table. Call IDs and titles as markdown links to the topic page.
4. **partners** — headline callout, candidate tables (institution linked, country, evidence, role fit), consortium-gaps list, brokerage-events summary.
5. **actions** — time-phased to-do lists with concrete names and dates, a highest-leverage-action callout, and **exactly 3 `letter` blocks**. Write the to-do lists and the callout for the person who requested the run (`Requested by:` in the request, or the `Requested by:` line in `profil.md`; default Advisor):
   - **Advisor** — addressed to a research advisor or grants officer who supports the researcher: refer to the researcher by name in the third person, and include the advisor's own steps (book a briefing meeting with the researcher, walk them through the findings, confirm their interest in each call, register them for brokerage events, update their profile afterwards).
   - **Researcher** — addressed directly to the researcher as "you": no briefing or "confirm the researcher's interest" steps; instead concrete steps the researcher takes themself (choose the target call, review and send the pitch letters, contact the named coordinators, register for brokerage events, contact their own institution's research support office for budget and administrative help).
   The pitch letters are always written by and signed by the researcher, whichever perspective is used.
   Letter blocks, one per Top-3 organisation from the CORDIS "TOP COORDINATOR CANDIDATES" section:
   - Letter bodies come from `pitches/*.md` if present; otherwise invoke the **wp-pitch** skill to draft them (it owns the four-argument letter format — do not re-specify it here).
   - Fewer than 3 ranked organisations → still render 3 letter blocks, marking missing ones with `"insufficient_data": true`. Never silently drop a letter.
   - Each letter block: `chips` (CORDIS rank, relevance ratio, EU experience), `policy_note` linking the PI document cited.

All text fields support markdown links — every call ID, title, project acronym, COST Action, policy document, and institution must be a link. The script hard-fails the build on bare URLs or unlinked HORIZON-*/CAxxxxx tokens.

## Render

```bash
python "<skill-dir>/scripts/build_report.py" content.json \
    "researchers/[Name]/reports/[name]-briefing-[YYYY-MM-DD].html" \
    "researchers/[Name]/calls/verified-calls-[YYYY-MM-DD].json" \
    "researchers/[Name]/cordis/cordis-analysis-[YYYY-MM-DD].json"
```

The last two files are the unchanged output of `fetch_calls.py` and `analyse_cordis.py`. The script stops if one is missing or changed, or if a call in the Matched Calls tables or a pitch letter isn't verified. It adds the data sources, dates and any warning about old data itself. If it stops, run the data script again. Never write the HTML another way.

Always today's date in the filename; never overwrite an existing report. The file is fully self-contained (works from OneDrive/SharePoint double-click).
