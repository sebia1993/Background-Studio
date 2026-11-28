# Background Studio (B-2)

Photoshop 비의존형 Python 배경 이미지 제작 도구. 현재는 **개발 체크포인트(0.1.0.dev0)** 이며 Windows 배포본이 아닙니다.

- 승인 명세와 계획: `docs/superpowers/`
- 최신 진행·검증: `docs/qa/checkpoint-2026-11-28-frozen-selfcheck.md`
- 이전 엔진 체크포인트: `docs/qa/checkpoint-2026-11-28.md`
- 8종 Python 렌더링: `docs/qa/reference-contact-sheet.png`
- Python 3.12 환경에서 개발 실행: `python -m pip install -e '.[desktop,test]'`, `python -m background_studio`
- 테스트: `python -m pytest -q -rs` (Qt 설치 후 GUI 테스트 건너뛰기 없이 통과 필요)
- 소스 자체 진단: `python -m background_studio --self-check <새 빈 폴더>` (8종·3개 출력 형식·프로젝트·일괄 생성/취소)
- Windows 빌드/실행 검증: `docs/qa/windows-release.md`, `tools/build_windows.py`

Qt GUI 소스와 Windows 빌드 절차가 추가되었으나 실제 Qt/Windows 실행 및 EXE 빌드는 미검증입니다. 원본 Photoshop 출력과의 픽셀 수준 일치, Windows 성능, 라이선스 검토, 최종 배포가 남아 있습니다.

## Windows 후보 빌드와 사용자 인수 검증

- 빌드 PC에 Python 3.12 x64 및 인터넷 접속이 준비되어 있으면 `BUILD-WINDOWS.cmd`를 더블클릭합니다. 프로젝트 전용 새 가상 환경에 의존성을 설치하고 자동 테스트, onedir/onefile 빌드, 실행 파일 진단을 수행합니다. 실패 시 중단하며 최종판으로 표시하지 않습니다.
- 자동 검사 성공 시 `dist/windows-candidate-*/BackgroundStudio-QA-candidate.zip`이 생성됩니다. 압축 내부에는 단일 `BackgroundStudio.exe`, SHA-256, 검증표, 라이선스 검토 자료가 포함됩니다.
- 실제 Windows 11 검증은 `docs/qa/MANUAL-QA.md`의 기준으로 사용자가 직접 수행합니다. Python과 Photoshop은 실행 대상 PC에 불필요하도록 빌드하며, 이는 실제 후보 실행으로 확인해야 합니다.
- `.github/workflows/windows-candidate.yml`은 별도로 승인된 프로젝트 저장소의 수동 Windows CI 템플릿입니다. 이 체크포인트에서 실행하거나 게시하지 않았습니다.
- Qt LGPL/GPL 관련 최종 배포 의무 및 원본 권리 확인은 여전히 필요합니다. `docs/qa/THIRD-PARTY-NOTICES.md` 참조.
