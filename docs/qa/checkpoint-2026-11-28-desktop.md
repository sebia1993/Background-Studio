# Background Studio B-2 — Desktop development checkpoint (2026-11-28)

Status: **development source, not a verified executable or release**. Parent checkpoint: 6b2670d. Approved design and plan remain unchanged.

## Actual progress
- Task 5: Added transactional Editor, preview invalidation/cancellation gate, and bounded 32 MiB LRU composite-preview cache. 7 new Qt-independent tests observed RED (missing implementation), then GREEN.
- Task 5: Added PySide6 three-panel desktop source, 8 thumbnails, scrollable settings and layer controls, seed/size input, parameter colors (HEX/color chooser) and numeric fields, layer order/reset/blend/visibility, fit/zoom/checkerboard preview, 200ms debounce, QThread job dispatch, stale-result rejection, error status, theme selection, project open/save, export, unsaved-change and close handling. Source syntax compiled. **Real Qt behavior has not been tested.** Eight GUI test cases written; pytest skips the whole module because PySide6 is unavailable. Task 5 remains open.
- Task 6: Batch dialog, output folder/format/quality, mode and count, collision policy, 100+ confirmation and raw-size/free-space estimate, elapsed/ETA, cooperative cancellation and result integration added as Qt source. Engine tested previously; GUI integration remains unverified. Task 6 remains open.
- Task 8 preparation: Windows-only Python 3.12 x64 guard, separate PyInstaller onedir/onefile commands, thumbnail resource inclusion, smoke-test command, real artifact SHA-256 and candidate manifest. Three packaging orchestration tests RED→GREEN. No real EXE built. Native Windows guard returned 2 on Linux. Proposed pinned Windows dependency versions are not resolved/tested. No remote repo/CI release is configured.
- Fresh full suite: `python -m pytest -q -rs` -> **141 passed, 1 skipped in 7.77s**. `python -m compileall -q src tools tests` exit 0. Prior 131 core tests plus 7 editor and 3 build orchestration tests; skipped Qt module contains 8 test cases. `PYTHONPATH=src python -m background_studio --smoke-test` -> exit 2 (no PySide6).
- Original ZIP SHA-256 remains dbb9bc40ab99dd803dc40272788ea4f35eb8d54bd5278bc079acd114235f8c5b. Original remains untouched and is not in the source archive.

## Rulings / known limits
- Existing local feature branch reused; no remote, no public upload, no merging. Inline implementation and self-review only; no independent reviewer.
- Full-preview LRU rather than per-layer cache invalidation; avoids keeping 8K layer buffers; may recompute more on edits. Selective layer caching is not implemented.
- RenderWorker is a one-request QThread instance rather than a reusable submit() method. MainWindow serializes jobs, invalidates on editing before debounce, and delays final jobs until cancelled previews finish. Actual Qt signal ordering and close behavior must be tested.
- Small bounded JSON project open/save is synchronous on UI thread; image/batch rendering and export are QThread operations. Slow filesystem effects on project open/save remain to be tested.
- Final export/batch disables editing while a job is pending/running. This avoids concurrent mutations; cancellation is cooperative and previously committed output remains intact. Actual final-job GUI behavior not tested.
- `tools/build_windows.py` uses PyInstaller CLI to generate separate spec files under the output directory rather than committing a fixed `build/BackgroundStudio.spec`, because build/ is ignored and commands can be exercised independently. No `.github` workflow created without an approved remote.
- GUI source cannot satisfy RED→GREEN for Qt tests until desktop dependencies are installed. Linux compile and headless tests are not substitutes. Need actual Windows and Qt GUI QA, including accessibility and DPI, before any completion claim.
- Version remains 0.1.0.dev0; no v1.0.0 tag, EXE, final upload, or completion email. Do not share source checkpoint with the final recipient as completed product.

## Resume order
1. Restore this commit from the Git bundle, verify HEAD and run full tests with `PySide6` and `pytest-qt` installed. Fix any GUI errors via RED→GREEN; no skips accepted for desktop test gate.
2. Verify actual GUI interactions, Windows DPI/scroll/theme, live preview/cache, batch/cancel/close, save failure behavior and all templates. Continue remaining Task 7 performance tests on target Windows and review all requirement gaps.
3. Use `tools/build_windows.py` in Python 3.12 x64 Windows; both onedir/onefile must pass smoke tests. Complete actual clean Windows 11 offline tests and license compliance per `docs/qa/windows-release.md`.
4. Only after all release gates pass, deliver the real executable through the user's authorized Google Drive share (recipient-only reader access) and email the confirmed link to neardyona@gmail.com once.
