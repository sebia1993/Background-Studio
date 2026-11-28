# User QA handoff checkpoint — 2026-11-28

Base commit: ce98519; branch: feature/b2-development. User explicitly takes responsibility for real Windows 11 acceptance testing. This does not waive native build-time automated tests or make a source ZIP an EXE.

## Changes
- BUILD-WINDOWS.cmd: local Windows Python 3.12 x64 prerequisite; isolated per-run venv and candidate directory; pinned package install, pip check, full native candidate build and evidence checks; stop on errors, no global install or overwrite.
- `.github/workflows/windows-candidate.yml`: manually triggered Windows x64 build template with read-only repository permissions, no release publication or mail; not deployed or run. Connected GitHub search for `Background-Studio in:name` returned no accessible project repository. No remote repository was created or changed.
- `tools/release_materials.py`: records actual installed distributions, copies available declared license/notice files, records Python license if available, and hashes onedir files. Packages the onefile candidate plus diagnostic evidence and SHA-256 into a ZIP after automated builder success. Missing evidence/failed ZIP writes leave no final ZIP. Package metadata is not license clearance.
- `docs/qa/MANUAL-QA.md`, `THIRD-PARTY-NOTICES.md`: Windows clean/offline QA, 13 manual acceptance checks, diagnostics and hash procedure, licensing review checklist. Qt source/relink obligations and original JSX redistribution rights remain unresolved. Official Qt references are included. Actual build dependency versions remain unchanged from approved requirements.
- Ruling: separate a QA candidate from v1.0.0 final release so user can perform the real acceptance checks; no waived automated checks or false completion. Use local .cmd/optional private CI rather than modifying an unrelated remote. Keep original dependency pins until native testing. Do not label package as signed or licensed for final distribution before evidence exists.

## Verification
- Initial baseline `python -m pytest -q -rs`: 152 passed, 1 module skipped (8 GUI cases, PySide6 absent).
- New test-first coverage: installed distribution notices, missing notices, actual artifact hashes, candidate packaging/hash check, incomplete package prevention. Four initial missing-module failures, one independent red failure on incomplete ZIP. Final `python -m pytest -q -rs`: 157 passed, 1 skipped module (8 GUI cases), 0 failed; 13.04 s (Linux Python 3.13). See task8-handoff-suite.log and red/green logs.
- `python -m compileall -q src tools tests`, `git diff --check`, YAML parse and workflow key inspection passed. Native builder explicitly refused Linux (exit 2). No Windows, Wine, PySide6 or PyInstaller available. Neither .cmd nor Actions workflow executed on Windows. No native EXE or verified frozen license inventory exists.
- Original SHA-256 unchanged: dbb9bc40ab99dd803dc40272788ea4f35eb8d54bd5278bc079acd114235f8c5b.
- Focused author self-review of build/handoff/GUI wiring (no independent subagent). Candidate package integrity improved; manual Windows GUI tests, native build, clean offline QA, actual library license mapping and original-output visual comparisons remain. No final merge or publication.

## Next action
Provide an authorized project-specific Windows CI repository with Actions enabled, or run BUILD-WINDOWS.cmd on an internet-connected Windows x64 build machine with Python 3.12. After build succeeds, the QA candidate EXE can be tested by the user on a clean Windows PC. Keep Google Drive final delivery and neardyona@gmail.com notification conditional on actual artifact and approved status. No completion mail sent.
