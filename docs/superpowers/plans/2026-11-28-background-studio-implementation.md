# Background Studio B-2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 승인된 B-2 명세에 따라 Photoshop 비의존형 Windows 11 x64 배경 제작 프로그램을 구현하고 검증한다.

**Architecture:** UI는 immutable ProjectState 스냅샷을 렌더/저장 작업자에 전달한다. Qt와 무관한 엔진에서 원본 8종의 LayerRecipe를 순차 생성하고, 제한된 메모리로 RGBA 합성한다. 저장·배치는 별도의 IO 계층으로 분리한다.

**Tech Stack:** Python 3.12, PySide6, Pillow, NumPy, pytest, pytest-qt, PyInstaller, GitHub Actions Windows runner(저장소 지정 시).

**Spec:** `docs/superpowers/specs/2026-11-28-background-studio-design.md` (사용자 승인: 2026-11-28)

## Global Constraints

- 원본 ZIP 변경 금지; 외부 이미지, 인터넷, Photoshop, 생성형 AI 의존성 금지.
- 기본 캔버스 6000×4000, 300 PPI, sRGB; 가로/세로 각각 256~8192, 총 33,177,600px 이하; PPI 72~600; seed 0~2^32−1.
- 원본 8종 레이어 45개(5/7/6/5/7/5/5/5), Normal/Screen/Overlay/Multiply 지원. 모든 편집은 비파괴 상태로 표현.
- 미리보기 긴 변 최대 960px, 150~250ms 디바운스, 최신 요청만 표시. 단일 최종 작업 큐 및 협력적 취소.
- 일괄 최대 8 디자인×100 변형×5 해상도=4000장. 100장 초과 시 확인. 기본 출력 PNG/JPG/WebP. JSON 프로젝트 스키마 v1.
- 자동 덮어쓰기 금지, 동일 파일시스템에서 원자적 저장, 한글/공백 경로 지원.
- Windows 11 x64 실제 테스트를 완료 전 필수로 한다. Python/Photoshop 없는 환경 및 오프라인 실행. Qt/의존성 라이선스, SHA-256 기록.
- Git 원격 저장소 미지정. 공개 저장소 또는 원본 업로드 금지. 별도 작업 공간에서 진행하며 원격 저장소 지정 시에만 원격 커밋/CI/릴리스.
- 수신자 `neardyona@gmail.com`; 최종 검증 통과 전 발송 금지. Gmail은 EXE/EXE 포함 ZIP 첨부를 차단하므로 실행 파일은 변경 없이 제공하며 접근 권한이 확인된 다운로드 링크를 사용해야 함. 임의 공개 게시 금지.

## Review Focus

1. 악성/손상 프로젝트, 중복 레이어, 미래 버전, NaN, seed 범위 위반은 실행 전 거부(Task 1).
2. 모든 레이어 숨김 및 반투명 바탕/전경의 색 합성, JPG matte 처리(Task 2, 4).
3. 편집 중 늦게 도착한 미리보기, 작업 중 창 닫기 및 취소(Task 5).
4. 경로 충돌·한글·권한 거부·취소 후 파일 확정 금지, 실패 후 배치 지속(Task 4, 6).
5. 8K 장시간 반복 작업의 메모리, 깨끗한 Windows에서 설치 없이 실행(Task 7, 8).

---

## Task 1: 상태 모델, 검증 및 원본 레시피 등록

**Files:** `src/background_studio/model.py`, `validation.py`, `templates/registry.py`, `tests/test_model.py`, `tests/test_registry.py`.

**Interfaces:** `CanvasSpec(width:int,height:int,ppi:int=300)`, `LayerState(id:str,name:str,kind:str,visible:bool,opacity:int,blend:str,params:dict)`, `ProjectState(design_id:str,canvas:CanvasSpec,seed:int,layers:tuple[LayerState,...])`, `original(design_id:str)->ProjectState`, `validate(state:ProjectState)->None`, `DESIGN_IDS:tuple[str,...]`.

- [ ] 작성: `test_dimensions` (6000×4000, 7680×4320 성공; 8192×8192, 255×256, PPI 601 거부), `test_invalid_project` (duplicate ID, NaN, seed=-1/4294967296, unknown blend/id 거부), `test_registry` (8 ID, 원본 레이어 수 5/7/6/5/7/5/5/5 및 실제 JSX 색·모드·순서 검증).
- [ ] 실패 확인: `pytest tests/test_model.py tests/test_registry.py -q`.
- [ ] 위 인터페이스 구현; 원본 JSX와 대조한 불변 기본값 제공, 개별 설정은 복사 후 편집.
- [ ] 동일 명령 통과; 변경 및 테스트 기록.
- [ ] 격리된 저장소에서 `git commit -m "feat: validate project and register original templates"`.

## Task 2: 공통 렌더러/합성 엔진

**Files:** `engine/primitives.py`, `engine/compositor.py`, `engine/noise.py`, `engine/coordinates.py`, `engine/renderer.py`, `tests/test_engine.py`.

**Interfaces:** `composite(base:Image.Image,source:Image.Image,opacity:int,blend:str)->Image.Image`, `render(state:ProjectState,*,preview:bool=False,cancel:Callable[[],bool]|None=None,progress:Callable[[int,int],None]|None=None)->Image.Image`, `RenderCancelled`.

- [ ] 작성: `test_blends` (opaque 64/128 픽셀 Normal=128, Screen≈160, Overlay≈64, Multiply≈32; transparent source/base 및 alpha 128 검증), `test_gradient` (양끝/중간 정확, 960px preview 비율 유지), `test_opacity` (0/100), `test_cancel` (렌더 진입 전/레이어 사이 취소).
- [ ] `pytest tests/test_engine.py -q` 실패 확인.
- [ ] 3색 연속 그라데이션, 축별 좌표와 min-scale, L mask blur, polygon/ellipse/line, 안정 해시 seed 및 grain 구현; RGBA 알파 합성은 블록 단위 float32, 투명 RGB 처리. 순차 레이어 처리 및 cancel/progress.
- [ ] 동일 테스트 통과, `git commit -m "feat: implement deterministic compositing engine"`.

## Task 3: 8종 템플릿 및 디자인 품질 검증

**Files:** `templates/registry.py`와 개별 템플릿 모듈, `tests/test_templates.py`, `tools/render_reference.py`, `docs/qa/template-check.md`.

**Interfaces:** `render_layer(layer:LayerState,state:ProjectState,size:tuple[int,int])->Image.Image`; `randomize(state:ProjectState,mode:str,seed:int)->ProjectState` (색/효과/전체, 해상도 변경 금지).

- [ ] 작성: `test_eight_designs` (8종 3000×2000 및 6000×4000 디코딩, 레이어 수), `test_seed_reproduction`, `test_reorder_hide`, `test_aspect_ratio` (16:9,9:16,1:1,A4), `test_glow_independent`, `test_randomize` (모드별 변경 범위, 재현 가능).
- [ ] 작은 크기 회귀 테스트 실패 확인 `pytest tests/test_templates.py -q -k 'not full_size'`.
- [ ] JSX 색, 레이어·순서, 점/선/섬유 공식 및 blur를 이식; grain은 근사임을 문서화. 원본 기본 설정 유지; 8종별 조절 파라미터 schema 검증. 파생 glow는 레이어 ID 기반 원본 선 설정 사용.
- [ ] 전체 출력 생성·디코딩/썸네일 시각 검토, 결과 보고서와 이미지 골든 픽스처 작성. Photoshop 실제 결과 없음 명시.
- [ ] `git commit -m "feat: migrate eight background recipes"`.

## Task 4: 프로젝트 및 이미지 저장

**Files:** `project/storage.py`, `export/image_writer.py`, `tests/test_storage.py`, `tests/test_export.py`.

**Interfaces:** `load_project(path:Path)->ProjectState`, `save_project(state:ProjectState,path:Path)->Path`, `write_image(image:Image.Image,path:Path,*,ppi:int=300,quality:int=95,lossless:bool=True,cancel:Callable[[],bool]|None=None)->Path`.

- [ ] 작성: `test_roundtrip` (8종 상태 동일), `test_bad_json` (손상·미래 schema·중복 ID·과도한 파일 크기), `test_output_formats` (PNG RGBA, JPG RGB 흰 matte, WebP alpha/ICC), `test_no_overwrite`, `test_unicode`, `test_cancel_and_failure` (기존 파일 보존·임시 파일 정리).
- [ ] `pytest tests/test_storage.py tests/test_export.py -q` 실패 확인.
- [ ] `.bgstudio.json` schema v1, ICC sRGB 및 DPI 메타데이터 지원, 동일 파일시스템 내 temp 인코딩 후 no-clobber 확정, 지원 확장자/권한 검사.
- [ ] 동일 테스트 통과; `git commit -m "feat: save project and export images atomically"`.

## Task 5: 데스크톱 GUI와 최신 미리보기

**Files:** `ui/main_window.py`, `ui/library_panel.py`, `ui/preview.py`, `ui/settings_panel.py`, `ui/layer_panel.py`, `ui/worker.py`, `__main__.py`, `tests/test_gui.py`.

**Interfaces:** `MainWindow(state:ProjectState|None=None)`, `RenderWorker.submit(request_id:int,state:ProjectState,preview:bool)`, `result(request_id,image)`, `error(request_id,message)`, `cancel()`; latest-request gate.

- [ ] 작성: `test_selection`, `test_layer_controls` (show/hide/opacity/order/blend/default), `test_resolution_and_validation`, `test_latest_preview`, `test_unsaved_close`, `test_close_during_render`.
- [ ] Qt offscreen `pytest tests/test_gui.py -q` 실패 확인.
- [ ] 한국어 OS 테마 연동(라이트/다크 선택), 좌측 8종 thumbnail, 중앙 Fit/100%/zoom/checkerboard, 우측 색상·효과·seed·레이어·해상도, 프로젝트 열기/저장, 내보내기. QThread worker, 200ms debounce, 요청 ID와 취소, 미리보기 캐시 상한, 비동기 결과만 UI thread에서 반영.
- [ ] 테스트 통과; 실제 GUI 수동 QA 및 DPI/스크롤 검증; `git commit -m "feat: integrate desktop editor and live preview"`.

## Task 6: 랜덤 및 일괄 작업

**Files:** `export/batch.py`, `ui/batch_dialog.py`, `tests/test_batch.py`.

**Interfaces:** `BatchRequest(design_ids:tuple[str,...],variations:int,canvases:tuple[CanvasSpec,...],format:str,directory:Path,seed:int,mode:str)`, `run_batch(request:BatchRequest,*,cancel,progress)->BatchResult`.

- [ ] 작성: `test_batch_twelve` (2×3×2 파일 12개와 manifest), `test_maximum` (4000 허용/초과 거부), `test_partial_failure`, `test_collision`, `test_cancel_preserves_completed`.
- [ ] `pytest tests/test_batch.py -q` 실패 확인.
- [ ] 순차 작업, seed와 프로젝트 스냅샷 기록, 파일 충돌 새 번호/건너뜀, 원자적 manifest 체크포인트, 진행률/성공/실패/취소/시간·추정 ETA, 100장 초과 확인.
- [ ] 동일 테스트 통과; `git commit -m "feat: add deterministic variation and batch export"`.

## Task 7: 성능 및 안정성

**Files:** `tools/benchmark.py`, `tests/test_integration.py`, `docs/qa/benchmark.md`, `docs/qa/acceptance.md`.

- [ ] 작성: 8종×2 원본 해상도, 대표 비율과 8K, 20회 연속 렌더/배치, 취소, 잘못된 입력 및 파일 저장 실패 테스트.
- [ ] `pytest -q` 및 benchmark 실행; 환경/CPU/RAM/라이브러리 버전, 경과 시간, peak RSS 기록.
- [ ] 미리보기 중위 ≤500ms, 6000×4000 ≤15초/1GiB, 8K ≤30초/1.5GiB 목표 비교 및 필요한 최적화; 실패 원인과 재검증을 기록. 실측값만 보고.
- [ ] `git commit -m "test: verify rendering performance and resilience"`.

## Task 8: Windows 패키징 및 릴리스 검증

**Files:** `pyproject.toml`, `build/BackgroundStudio.spec`, `.github/workflows/windows.yml`, `README.md`, `LICENSES/`, `docs/qa/windows-release.md`.

- [ ] Windows x64 runner에서 Python 3.12, 고정 의존성 설치; `pytest -q` 확인.
- [ ] PyInstaller one-dir 및 one-file 빌드, executable smoke test. clean Windows 11 x64 VM/실기에서 Python/Photoshop 없이 오프라인으로 실행하여 8종 미리보기, export, 프로젝트 저장/복원, GUI DPI, batch, cancel 검증. runner smoke test만으로 clean Windows 검증을 대체하지 않는다.
- [ ] 단일 `BackgroundStudio.exe`, SHA-256, 사용설명, 변경이력 및 라이선스 고지 작성. 서명 여부/SmartScreen 가능성 명시.
- [ ] 사전 code review 및 fresh verification, 명세의 모든 필수 기준 통과 후에만 v1.0.0 릴리스. 공개 여부 및 원격 저장소 승인 없이는 외부 게시 금지.
- [ ] 승인된 배포 위치에 있는 실제 다운로드 권한/링크 확인 후 Gmail `neardyona@gmail.com`으로 완료 통지; EXE 첨부는 Gmail 정책상 불가. 미완성 파일, 검증되지 않은 링크 및 가짜 완료 메일 발송 금지. 동일 릴리스에 중복 발송하지 않는다.

## Checkpoint

- [x] B-2 설계 사용자 승인.
- [x] 구현 계획 작성.
- [ ] 제품 개발/검증, Windows 빌드, 전달 위치 확인 및 이메일 발송.
- 현재 환경: Linux x86_64; Pillow/NumPy/pytest 설치 확인, PySide6/PyInstaller 및 Windows/Wine 미확인. Windows EXE 네이티브 검증 불가.
- 원본 실제 Photoshop 출력 부재; 픽셀 완전 일치 미검증.
- 원격 저장소 없음; 임의의 저장소 생성·공개 게시 금지. 다음 작업은 Task 1 실패 테스트부터 진행.
