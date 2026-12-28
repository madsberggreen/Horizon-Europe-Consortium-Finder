---
description: Test in under a minute whether the Consortium Finder works in this Claude setup (call search and CORDIS analysis), without needing network access
---

# /selftest

Tests the two core functions with the data built into the plugin. It uses no network, so it shows whether the plugin works even in the strictest setup.

1. Run both commands. `<plugin>` is `${CLAUDE_PLUGIN_ROOT}`; if that isn't set, use the folders where the `horizon-matching` and `cordis-analysis` skills are installed. Use `python3` if `python` doesn't exist.

   ```bash
   python "<plugin>/skills/horizon-matching/scripts/fetch_calls.py" --selftest
   python "<plugin>/skills/cordis-analysis/scripts/analyse_cordis.py" --selftest
   python -c "import reportlab; print('OK reports')"
   ```

2. Report only what the commands printed. **Never answer OK for a command you didn't run or that didn't print `OK`.** Reply in the user's language with a three-row table (call search, CORDIS analysis, PDF reports), OK or FAIL for each, and the data date. Then one line:
   - **All OK:** the plugin works here.
   - **Any FAIL:** the plugin doesn't work here yet. Don't use it for real searches. Quote the exact `FAIL` line or error, and ask the user to send it to the person who shared the plugin.
   - **Commands can't be run, or the files can't be found:** that is a FAIL. Say which of the two it is. If code execution is off, the user can turn it on under **Settings → Capabilities** (on Team and Enterprise accounts, an owner does this).
3. Finish with a line saying where it ran (chat, Cowork or Claude Code) and the plugin version if you can read it from `<plugin>/.claude-plugin/plugin.json`.

Don't try to repair anything, don't install packages and don't use web search.
