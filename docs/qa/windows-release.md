# Windows 11 x64 release checklist (not yet verified)

The following commands prepare a **candidate** on a Windows 11 x64 build machine. A Windows GitHub runner is possible only after an authorized repository is selected; runner verification alone is not clean Windows 11 verification.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r packaging\requirements-windows.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
$env:QT_QPA_PLATFORM = 'offscreen'
.\.venv\Scripts\python.exe -m pytest -q -rs
Remove-Item Env:QT_QPA_PLATFORM
.\.venv\Scripts\python.exe tools\build_windows.py --output dist\windows-candidate-001
```

Candidate paths: `dist/windows-candidate-001/onedir/BackgroundStudio/BackgroundStudio.exe` and `dist/windows-candidate-001/onefile/BackgroundStudio.exe`, plus `candidate-build.json`. Use a new empty output folder for each attempt; prior build evidence is not overwritten. The builder refuses skipped/missing GUI tests and invalid x64 PE headers, then requires executable GUI smoke tests and frozen workflow diagnostics. The manifest includes the JUnit XML hash and each executable diagnostic report hash. These checks are not a substitute for clean Windows 11 QA. `--smoke-test` opens a Qt window and waits for the first rendered preview; it does not certify all workflows. `BackgroundStudio.exe --self-check <new empty folder>` exercises all eight designs, project round-trip, PNG/JPG/WebP codecs, batch and cancellation without opening Qt. Run it again on the clean offline Windows 11 machine. Inspect `self-check.json` for `status: passed`, `frozen: true`, eight SHA-256 design hashes and batch counts; this diagnostic does not replace actual GUI/manual or full-resolution verification.

## Remaining gates
- [ ] Windows build dependencies resolve and all tests including eight GUI tests pass, without Qt skips.
- [ ] Onedir and onefile native builds, actual executable smoke tests, artifact size and SHA-256 checked.
- [ ] Fresh Windows 11 x64 VM or physical machine with no Python or Photoshop installed: launch both candidates, disconnected from network.
- [ ] Test all eight templates, editable parameters and layers, preview updates, zoom/checkerboard, theme, 100/125/150/200% DPI, keyboard/scroll, project close/discard/save.
- [ ] Verify 6000x4000, 8K, custom resolution, PNG/JPG/WebP re-open; JSON round trip, same seed reproducibility; batch 12 files, cancellation, existing files, Korean/spaces paths, denied writes, disk full.
- [ ] Measure Windows target performance and long-run memory against approved limits; review remaining Task 7 acceptance.
- [ ] Independent review if available, otherwise documented self-review. Resolve critical/important findings.
- [ ] Inventory actual frozen dependencies and all licenses, including PySide6/Qt LGPL obligations (notices, license texts, corresponding library source/access and replace/relink rights as applicable), Pillow/NumPy/Python/PyInstaller and bundled libraries. Confirm single-file distribution method is compliant before distributing; adjust packaging if required. No license compliance claim at this checkpoint.
- [ ] Verify signing/SmartScreen status and disclose if unsigned. Prepare user guide, version, release notes, SHA-256.
- [ ] Publish only verified final file to authorized private Google Drive location; grant recipient neardyona@gmail.com reader permission, confirm accessibility, send link once. No source checkpoint or unverified binary as final.

## 2026-11-28 사용자 인수 검증 인계

사용자가 실제 Windows 실행 검증을 직접 수행하기로 했으므로, 빌드 환경에서 필요한 자동 테스트와 frozen 진단을 통과한 **QA 후보**는 사용자 검증 대상으로 구분한다. 실제 인수 검증은 `MANUAL-QA.md`를 사용하고 최종 완료 조건을 거짓으로 충족시키지 않는다. `BUILD-WINDOWS.cmd` 또는 승인된 프로젝트 전용 GitHub 저장소의 `windows-candidate.yml`을 사용할 수 있다. 해당 빌드 환경은 아직 확보되지 않았다. 후보 생성 시 의존성·라이선스 자료와 onedir 파일 인벤토리를 생성하지만 이는 최종 법적 검토 완료가 아니다.
