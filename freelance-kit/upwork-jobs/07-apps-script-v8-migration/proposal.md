# Proposal: Google Apps Script Rhino to V8 migration

**Find the job on Upwork:** search "Google Apps Script Rhino to V8 Migration".

---

Hi, I've written a tool for exactly this migration, so the work starts on day one instead of with hours of manual reading. v8_audit.py and a sample report are attached.

It scans your whole Apps Script project and flags every Rhino-only pattern with the file, the line, and the fix:
- `for each (... in ...)` loops: fixed automatically
- conditional `catch (e if ...)` blocks
- `getYear()`, which changes meaning in V8: fixed automatically
- non-ISO date strings that V8 parses differently
- `toLocaleDateString()` output changes
- E4X/XML, `__defineGetter__`, reserved words used as variable names, `const` loop counters
- globals that call functions defined in later files (load order changes in V8)

On the sample project it found 8 issues and auto-fixed the safe ones into a separate copy, so the original stays untouched.

**My process:**
1. Run the audit on a copy of your code and send you the full report.
2. Fix everything, including the manual cases and anything touching MySQL/JDBC.
3. Switch to V8 and test every trigger and function against your real sheets before going live, with a one-click way back to Rhino if anything differs.

**Suggested rate:** $30/hr, typically 4–10 hours depending on code size
