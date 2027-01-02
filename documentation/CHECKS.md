# DataForge-AI regression and accuracy report

## Scope

The starting tree was clean at aafb9a4. No changes had to be undone. The old fixtures, answers and prior scores are unchanged. All 28 new regression cases failed before the relevant fixes. The seven data-loss cases were addressed first.

## Data integrity

The read-only audit in audit_placeholders.py scans module values, saved approvals, version rows, current run rows, issue replacements and audit changes. It reports object IDs and locations without printing contact details. No matching entries were found before the fixes. No database reset, cleanup of business records or schema migration was needed.

Private fields stay out of the planner. Text processing may use reversible tokens internally. Only a fully restored output can enter review. Unsafe script values and unresolved markers are rejected again at approval and apply. Financial changes and possible merges require individual decisions. Masking is heuristic and ambiguous free text can still require manual redaction.

## Frozen evaluation

The independent inputs and labelled answer key were committed in 42a8ccf. Each of four datasets has 90 rows comprising 30 clean rows and 60 rows with one seeded error. The test covers products, supplier prices, customers and orders. Ambiguous missing contacts, unverified prices and repeated identifiers have no assumed target. Currency and unit conversions, unambiguous spelling and formatting changes have explicit targets. The evaluator verifies the SHA-256 manifest, allowing Windows or Unix line endings, before scoring. The first preflight halted on a line-ending difference before predictions. Only one scoring pass was executed. See [results](../holdout-results.json).

| Measure | Count | Result |
|---|---:|---:|
| Column mapping | 18 / 18 | 100% |
| Detection precision | 221 / 251 | 88.05% |
| Detection recall | 221 / 240 | 92.08% |
| Exact fix accuracy on fixable errors | 130 / 138 | 94.20% |
| Flagged without proposing a value on unfixable errors | 91 / 102 | 89.22% |
| Old overall fix accuracy | 130 / 240 | 54.17% |
| False flags on correct cells | 30 | 15 of 120 clean rows affected |
| Wrong proposed replacements | 0 / 130 | 0% |

The old denominator includes every seeded error. A correct abstention therefore earns no credit in that metric. Missed unfixable errors are not counted as successful review decisions. Detection compares row and canonical column, counting a cell once even if more than one check fired. A low-confidence possible duplicate is still a flag. It is not a replacement when no change was suggested. All 30 false flags were on customer data. The local rules missed 19 seeded errors. Performance on synthetic fixtures is not an estimate of arbitrary real-world performance.

This evaluation used local rules only. It does not measure live model quality. The provider ledger was already at 32 of 40 rolling-day slots when work started. Automated checks use simulated provider responses, including injected server errors and timeouts.

## Reproduction

Run these from the project directory. The last two commands require the running site and Chrome.

```powershell
.\verify.ps1
.\.venv\Scripts\python.exe audit_placeholders.py
.\node_modules\.bin\playwright.cmd test flow.spec.ts controls.spec.ts
.\check-browser.ps1
```

check-browser.ps1 uses an isolated SQLite test backend on loopback with a fake SDK client and no keys. The regular browser flows use PostgreSQL. The printable report is available from a run alongside the JSON download. Choose Print / Save as PDF in the report and select the PDF destination.

Do not regenerate the holdout or reuse it for tuning. The frozen generator refuses to overwrite the existing directory and the scorer refuses to overwrite the published results.


## DataForge-AI redesign, 31 December 2026

- 56 backend tests passed, including new tests for teams, invites, settings, passwords and column matching.
- 6 browser checks passed on a temporary database: full flow on desktop and phone, duplicates, rollback, SQL and Python scripts, PDF report, Balanced and High Accuracy with simulated AI.
- PostgreSQL smoke test passed after migration 0003. One live Gemini column-matching call succeeded.
- The column matcher now gives each meaning to one column only and knows more headings, such as Rate and Item Code. The frozen 360-row evaluation above was not rerun after this change.

## Your own Claude or ChatGPT, 2 January 2027

- 100 backend tests passed, 30 of them new. They use stand-in programs, and conftest.py stops any test from starting the real ones.
- 6 browser checks passed on a temporary database: full flow on desktop and phone, duplicates, rollback, and Balanced and High Accuracy with simulated AI. The Python script step was left out because Docker was off.
- The installed Claude Code 2.1.358 and Codex 0.180.0 were run through the app with a stand-in AI service on the same computer, so no plan was used. Three runs went from upload to review: Fast with Claude, Balanced with ChatGPT, and High Accuracy with Claude checked by ChatGPT.
- With the same stand-in service, a signed-out account, a used-up limit, a busy service, no internet and an outdated program each gave a clear message.
- The real sign-in check found both programs ready. It asks no AI question.
- accuracy.py --live was checked with simulated answers. It used the free web AIs only.
- Not tested yet: a real question to Claude or ChatGPT. The frozen 360-row evaluation was not rerun, because the built-in rules did not change.

## Windows app, 2 January 2027

These checks used the finished DataForge-AI.exe, unless a row says otherwise. It had no Docker, Python or Node.js within reach and started with an empty data folder. The AI steps used a stand-in service on the same computer, so no plan was used.

| Check | Result |
|---|---|
| Start | Usable after 5 to 10 seconds on this computer, and once after 16 seconds while other work was running. A start picture appears after about one second. |
| Use | Sign-up, CSV and both Excel formats, an SQL script, duplicates, undo, reports, team invite, settings, desktop and phone size. No errors. |
| AI | Claude, ChatGPT, and both together in High Accuracy. "Only free web keys" contacted Google and nobody else. |
| Second start | Signed in automatically, earlier files were there. |
| Second double-click | Opens another window of the same copy. |
| Closing | Nothing keeps running and no temporary files stay behind. |
| Closing during an AI step | The AI program stops. The file went on by itself at the next start. |
| Closing and opening again at once | The new start waits for the old copy and then works. |
| Ended by force | The next start works and keeps the data. One folder of unpacked files stays behind. |
| Shutdown | With the signal that Windows sends at a shutdown, the app stops and removes its unpacked files. At the next start the interrupted file finished by itself. |
| Unusual folder name | A folder with accents, Hindi letters and symbols works. |
| Other unusual situations | A port in use, a damaged data file, and no Edge or Chrome each worked or gave a clear message. These three were run from the source code. |
| Your own sign-in | With this computer's normal settings, Settings found the real Claude Code and Codex on this computer. No question was asked. |
| Normal double-click | Opens and closes with the computer's own settings, and leaves no extra Edge process. |
| Virus scan | Windows Defender found nothing. |
| Contents | No keys and no data inside the file. It was compared with five real keys from this computer. |

- 111 backend tests passed, 11 of them new. The same tests pass without the time zone tables, which are left out of the file.
- The website version was checked again on PostgreSQL 17, with the settings of the live site and with those of a developer. A new database, a database from the version before, sign-up, import, SQL, approval, download and undo all worked. This found that setting up a new database failed after the change. It is fixed, and a test covers it.
- The 6 browser checks of the website passed. The Python script step was left out because Docker was off.
- Every module that the tests load was compared with the packed file. This found a missing part for SQL scripts in an early build. It is fixed.
- Not tested: another computer, Windows 10, and a real question to Claude or ChatGPT.
