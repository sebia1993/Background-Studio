# Background Studio B-2 — 개발 체크포인트 (2026-11-28)

**상태: 엔진 개발 중. 배포 파일 아님. Windows EXE 빌드·검증 미완료.**

## 실제 구현 및 확인
- Task 1: 불변 프로젝트/캔버스/레이어 모델, 범위 검증, 원본 8종·45레이어 등록. 로컬 commit a0a9dbf.
- Task 2: Pillow/NumPy RGBA 렌더링 및 4종 블렌딩, 순차 합성, 진행률/취소, 축별 좌표. commit aafc8e4.
- Task 3: 8종 절차적 렌더링, Seed 및 랜덤화, 16개 원본 해상도 PNG 렌더·재열기, 썸네일 검수. commit d89b061. 원본 Photoshop 결과와 픽셀 일치 검증은 불가능했으며 grain, 선/도트 안티앨리어싱과 blur는 근사 구현.
- Task 4: JSON 프로젝트 저장/복원, PNG/JPEG/WebP 출력·ICC·DPI·알파, 기존 파일 덮어쓰기 방지와 취소 시 임시 파일 정리. commit c5c4043. 실제 읽기전용/디스크 부족 환경과 Windows 파일시스템 검증 남음.
- Task 6: 순차 배치 엔진, 최대 4,000장 설정 검증 및 100장 초과 확인, 재현 가능한 Seed, manifest, 파일명 충돌·부분 실패·취소 처리; 12장 실제 생성. commit 4eb9633. UI 미구현이므로 Task 6 전체 완료 아님.
- Task 7: 기초 통합/성능 테스트 진행. `python -m pytest -q`: 131 passed. 20회 미리보기 및 대표 8K PNG 생성/재열기. `docs/qa/benchmark-linux.json` 확인. 20회 연속 전체 해상도, Windows 목표 환경의 성능, 장시간 배치/디스크 부족/GUI 안정성 시험은 남음.

## 차단 사항 및 다음 작업
- Task 5: PySide6, pytest-qt가 현재 Linux 런타임에 없음. 설치 시도에서 No matching distribution found. `docs/qa/qt-install.log`. PySide6 GUI/최신 요청 반영/QThread/200ms 디바운스/실제 DPI·스크롤 검증은 미착수. 다른 GUI 프레임워크로 임의 변경하지 않음.
- Qt 확보 후 Task 5부터 이어서 구현하고 Task 6 UI 연동, Task 7 미완료 검증 및 Task 8 수행. 소스가 있는 지속 개발 환경 또는 사용자 승인 원격 저장소, Windows 11 x64 빌드·실행 환경 필요.
- Task 8: PyInstaller 미설치, Windows 환경 없음, 원격 저장소 미지정. 아직 EXE/릴리스/메일 발송 없음. 독립 코드 리뷰 및 보안/라이선스 검증 필요.
- 배포: 최종 실제 검증된 단일 EXE를 사용자 지정 Google Drive에 업로드, 수신자에게만 읽기 권한 부여 및 링크 확인, SHA-256 포함 이메일 1회 발송. 미검증 파일은 완료본으로 공유/발송하지 않음.
- 원본 JSX ZIP은 변경하지 않았으며 체크포인트에 포함하지 않음. 기존 원본은 SHA-256 dbb9bc40ab99dd803dc40272788ea4f35eb8d54bd5278bc079acd114235f8c5b와 일치해야 함.
- 로컬 git branch feature/b2-development, 원격 없음. 사용자가 승인한 원본 설계와 구현 계획은 docs/superpowers/에 보존. 기존 체크박스를 무조건 모두 완료로 변경하지 말 것. 이 파일 및 테스트 로그를 근거로 이어서 작업.

## 실행 / 재검증 (개발자용)
```sh
python -m pip install -e '.[test,desktop]'
python -m pytest -q
PYTHONPATH=src python tools/benchmark.py
PYTHONPATH=src python tools/render_reference.py
```
Python 3.12가 계획 기준이지만 이번 테스트는 Linux Python 3.13.5, Pillow 12.3.0, NumPy 2.3.5. Windows 및 Python 3.12 호환성은 추후 검증. Git 기록을 보존하려면 checkpoint 내 git bundle을 새 경로에 복원하고 최신 상태를 확인. 원격 저장소에는 업로드하지 않음.
