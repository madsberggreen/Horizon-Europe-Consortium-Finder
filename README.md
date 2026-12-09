# Horizon Europe Consortium Finder
App that helps you identify and join a Horizon Europe consortium as a researcher

Delivered as a Claude plugin, `horizon-europe-consortium-finder` (called `research-funding` before version 3.0.0). For a named researcher it builds a funding profile, matches open Horizon Europe calls, writes a Proposal Intelligence briefing, finds consortium partners in CORDIS, drafts work package lead pitch letters and combines everything in one HTML report.

## How it works

![Horizon Europe Consortium Finder: six skills that work as a crew, from Profile Builder to Briefing Reporter](docs/how-it-works.png)

You fill in one form. Six skills then work through the search one after another, each building on the one before:

1. **Profile Builder** reads the researcher's public record (ORCID, the institution's research portal and web pages) and writes a funding profile with research areas, methods and keywords.
2. **Funding Scout** searches all open and forthcoming Horizon Europe calls on the EU Funding and Tenders Portal and scores each one against the profile. The best matches go on a shortlist.
3. **Policy Analyst** maps the EU policy landscape around the shortlisted calls: key policy documents, expert networks such as COST Actions, related projects and upcoming brokerage events.
4. **Consortium Builder** analyses CORDIS, the EU's database of funded projects, to find out which organisations win in this area and which of them could coordinate a bid.
5. **Pitch Crafter** drafts a short letter from the researcher to each of the three best coordinator candidates, offering to lead a work package.
6. **Briefing Reporter** collects everything in one HTML report with an action plan.

A full run takes 15–30 minutes. The pitch letters are drafts: nothing is sent on your behalf.

## Install

**Claude Code** (type in the chat):

```
/plugin marketplace add madsberggreen/Horizon-Europe-Consortium-Finder
/plugin install horizon-europe-consortium-finder@horizon-europe-consortium-finder
```

**Claude desktop app / Cowork** (paid plan required):

1. In Claude, open **Customize** in the left sidebar (in Cowork, open the **Cowork** tab first) and go to **Plugins**.
2. Click **Add** → **Add marketplace** → **Add from a repository**.
3. Enter `madsberggreen/Horizon-Europe-Consortium-Finder`.
4. Open the **Discover** tab and search for **Horizon Europe Consortium Finder**. Select it and click **Add**.
5. Type `/start` in a new chat. In Cowork the full command is `/horizon-europe-consortium-finder:start`.

**Updates** come from the marketplace, not from the plugin itself: on the **Plugins** page, select **Check for updates** on the marketplace `horizon-europe-consortium-finder`, or turn on **Sync automatically** so new versions arrive without you doing anything.

**Can't find it?**
- Select **Check for updates** on the marketplace first. Until it has been updated, the marketplace only knows the plugin by its old name, `research-funding`.
- **Had the old `research-funding` plugin installed?** From version 3.0.0 the plugin has a new technical name, so Claude sees it as a new plugin. Remove `research-funding` on the **Plugins** page and add **Horizon Europe Consortium Finder** instead.
- Check that the marketplace was added: it should be listed on the **Plugins** page. If adding it failed, your organization may restrict which marketplaces you can add. Ask your Claude administrator, or install from a file (below).
- Cowork requires a paid plan (Pro, Max, Team or Enterprise).

**Alternative: install from a file.** Download `horizon-europe-consortium-finder-<version>.plugin` from the latest release on the **Releases** page, then upload it under **Customize** → **Plugins**. To update, upload the new file.

If your organization restricts which marketplaces you may add, ask your Claude administrator to allow this repository or to add the plugin for everyone.

## Before first use: run the self-test

The plugin has the EU data it needs built in: all open and forthcoming Horizon Europe calls, and the CORDIS project data. Call search and the CORDIS analysis are designed to work without network access.

1. Code execution must be on: **Settings** → **Capabilities** → **Code execution and file creation**. On Team and Enterprise accounts, an owner controls this.
2. Type `/selftest` in a new chat. In Cowork the full command is `/horizon-europe-consortium-finder:selftest`.
3. If every line says **OK**, the plugin works in your setup. If one says **FAIL**, don't use the plugin yet. Send the message to the person who shared it with you.

If a core function can't run, the plugin is told to stop instead of finding calls or partners with web search, and its report scripts refuse calls and analyses that don't come from the EU data. A report made by the plugin shows the source and date of its data. If those are missing, don't rely on it.

**Keep the plugin updated.** New data is published every week and reaches you when the plugin updates, so turn on **Sync automatically**. The report warns you when call data is more than 14 days old or CORDIS data more than 45 days old. Always check a deadline on the EU portal before you act on it.

**Network access is optional.** It gives live call data and ORCID publication lists. The domains are `api.tech.ec.europa.eu`, `ec.europa.eu` and `pub.orcid.org`. The researcher profile, policy briefing and contact details use Claude's web search.

## Use

**Type `/start` in Claude.** A form appears in the chat. Choose **Simple search** (name, institution, optional ORCID iD; public data only) or **Advanced search** (adds your research idea and documents such as rejected applications or one-pagers), fill it in and press **Find me a consortium!**. Claude then generates the reports. In Advanced mode your input shapes the profile, the call matching, the policy briefing and the pitch letters. Documents are read in your browser and only reach Claude when you press the button.

In a regular chat, Claude gives you the reports as downloadable files at the end. In Cowork or Claude Code they are saved in your workspace folder.

You can also type commands directly in a workspace folder, for example:

- `/add-researcher Anne Jensen, <institution>` runs the full pipeline for one researcher.
- `/update-profiles` runs the full pipeline for every new folder you have created under `researchers/`. Existing researchers are left untouched.

Nothing runs automatically: a report is only generated when you ask for it.

Everything is saved in the workspace:

```
researchers/<Name>/   profile, calls, intelligence, cordis, pitches, reports
themes/               shared cache of theme landscapes (reused for 60 days)
cordis-data/          CORDIS data, unpacked from the plugin automatically
```

## EU data

| Data | Source | Updated |
|---|---|---|
| Open and forthcoming calls | [EU Funding & Tenders Portal](https://ec.europa.eu/info/funding-tenders/opportunities/portal/) | Weekly. Live when Claude can reach the portal |
| Projects, organisations, topics, deliverables and publications | [CORDIS Horizon Europe extracts](https://cordis.europa.eu/data/) | Weekly |

The plugin unpacks the CORDIS data into `cordis-data/`. The source and date are in `cordis-data/SOURCE.txt`. It only downloads data if the built-in copy is more than 30 days old.

**Source and changes.** Contains data from CORDIS and the EU Funding & Tenders Portal, © European Union. The [CORDIS Horizon Europe dataset](https://data.europa.eu/data/datasets/cordis-eu-research-projects-under-horizon-europe-2021-2027) is published under the European Commission reuse notice ([Decision 2011/833/EU](http://data.europa.eu/eli/dec/2011/833/oj)). Changes: only the columns and files the plugin uses are kept, call texts are converted to plain text and long ones shortened, and the files are compressed. The EU is not responsible for this plugin or its results.

**How it is published.** `main` holds the code. The `release` branch holds the finished plugin with its data and is replaced at every update, so old data versions are not kept. The `data` branch holds the weekly copy and works the same way.

## Requirements

Python 3 with `pandas` (CORDIS analysis) and `reportlab` (PDFs). `requests` is optional and only used for live call search. If one is missing, ask Claude to install it (`pip install pandas reportlab`).

## Privacy

Researcher data (CVs, profiles, reports) stays in each user's own workspace and is never part of this repository.

## License

The code, instructions and documentation are released under the [MIT License](LICENSE), © 2026 Mads Lykke Berggreen.

The EU data on the `data` and `release` branches is not covered by the MIT License. It stays under the European Commission's reuse terms; see [EU data](#eu-data).
