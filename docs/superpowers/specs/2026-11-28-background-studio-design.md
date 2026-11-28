# Background Studio — B-2 상세 개발 설계 명세서

- 작성일: 2026-11-28 (KST)
- 문서 버전: 0.1 / 상세 설계 승인 대기
- 확정 범위: B-2 배경 디자인 전문 제작 도구, Python 독립 실행형
- 프로젝트 가칭: Background Studio
- 원본: `simple_photoshop_backgrounds_8.zip` (16,695 bytes, 9개 파일)
- 원본 SHA-256: `dbb9bc40ab99dd803dc40272788ea4f35eb8d54bd5278bc079acd114235f8c5b`
- 원본 무결성: `unzip -t` 통과. 원본은 변경하지 않는다.
- 현재 범위: 설계 문서 작성 및 자체 검토. 제품 코드, Git 저장소, EXE는 아직 생성하지 않는다.

## 1. 목적 및 범위

Photoshop과 ExtendScript에 의존하는 8종 배경 생성 스크립트를 Python의 절차적 렌더링 엔진과 통합 GUI로 재구성한다. 외부 이미지, 네트워크 연결, AI API 및 Photoshop 없이 배경을 생성·조절·재현·내보낼 수 있어야 한다. 사용자는 코드를 수정하지 않고 디자인을 반복 제작할 수 있어야 한다.

### 1.1 접근 방식 비교 및 선택

| 방식 | 장점 | 한계 | 결정 |
|---|---|---|---|
| A: JSX 유지 | 기존 레이어와 Photoshop 기능 재사용 | Photoshop 필수, 자체 배포 곤란 | 제외 |
| C: Python GUI + JSX | 기존 렌더링 재사용, GUI 확장 | Photoshop 의존성 존속 | 제외 |
| B-1: 단순 Python 생성기 | 작고 빠르게 구현 | 레이어, 편집, 반복 작업 요구 미충족 | 제외 |
| B-2: 전문 배경 제작 도구 | 자체 렌더링, 설정·레이어·일괄 생성 및 재현 | 자체 이미지 합성 엔진과 품질 검증 필요 | **사용자 선택** |
| B-3: 범용 이미지 편집기 | 편집 자유도 확대 | 개발 범위 급증, 본 목적과 다름 | 제외 |

### 1.2 v1.0 목표와 제외 범위

필수: 원본 8종, GUI, 낮은 해상도 미리보기, 사용자 정의 색·효과·해상도, 레이어 표시/숨김·불투명도·순서, 디자인별 설정 초기화, Seed 기반 랜덤 변형, 일괄 작업, JSON 프로젝트, PNG/JPG/WebP 출력, 진행률 및 취소, Windows EXE.

후속 검토: TIFF, OpenRaster(ORA), 개별 레이어 PNG 묶음, 사용자 프리셋 가져오기/내보내기 개선, macOS 배포, 고급 블렌딩 UI. PSD 읽기/쓰기, Photoshop 수준의 레이어 호환성은 별도 기술 검증 후 결정한다.

제외: 범용 사진 보정, 자유 브러시·텍스트 편집, 벡터 편집기, 생성형 AI 모델, 계정/클라우드 서비스, 외부 이미지 다운로드, 온라인 기능 강제, 원본 파일 변경, 자동 덮어쓰기.

### 1.3 사용자 승인 사항과 설계자 제안

- 사용자 확정: B안(Python 독립형) 중 B-2(전문 제작 도구), Superpowers 기반 개발 절차.
- 아래는 설계자가 채택을 제안한 기본값이다. 문서 전체 승인 전에는 확정 요구사항으로 간주하지 않는다: 가칭, Windows 11 x64 우선, Python 3.12 기준, CPU 렌더링, PySide6/Pillow/NumPy, 해상도 제한, 메모리·속도 목표, 저장 규칙, 후속 기능 분리.
- macOS는 소스 이식성을 고려하되 v1.0의 Windows 검증과 분리한다. 사용자가 macOS 동시 배포를 원할 경우 별도 승인 기준을 추가한다.

## 2. 원본 분석 및 변환 기준

README에는 Photoshop File > Scripts > Browse로 실행, 확인 시 6000×4000, 취소 시 3000×2000, 편집 가능한 래스터 레이어, 외부 에셋 및 자동 저장/닫기 없음, Add Noise 불가 시 grain 숨김, 실제 Photoshop 실행 미검증이 명시되어 있다. 8개 JSX는 1500×1000 좌표계와 S=4 또는 2를 사용하며 공통 `gradient`, `mist`, `grain`, `poly`, `ellipse`, `line`, `glow` 함수 등을 반복 정의한다. 출력은 RGB 8bit/channel, 300 PPI, sRGB IEC61966-2.1로 선언한다. JSX는 Photoshop에서 직접 실행해야 하며 Python 코드가 아니다.

원본과 동일한 기본 디자인은 고정 프리셋으로 유지한다. 색, 레이어 순서, 불투명도, 블렌딩, 위치/비율, 패턴 공식은 소스에서 이식한다. 원본 JSX는 참조용으로만 보존하며 런타임에 실행하지 않는다. Photoshop 픽셀 결과가 제공되지 않았으므로 완전한 픽셀 일치는 검증 또는 약속할 수 없다. 특히 원본의 64개 색 띠+블러, 24각형 타원, Photoshop 블러/노이즈 수치 해석은 Python 렌더링 결과와 차이가 날 수 있다. 기본 모드는 부드러운 연속 그라데이션을 사용하고, 레퍼런스 비교 시 필요하면 호환 알고리즘을 별도 검토한다.

### 2.1 디자인 및 원본 레이어 인벤토리

모든 좌표는 원본 1500×1000 기준. 아래 레이어는 아래에서 위 순서이며 괄호는 원본 레이어 opacity(%) 및 비기본 blend 모드이다. Normal과 100%는 생략했다. 원본의 흰색 문서 배경은 별도의 디자인 레이어로 계산하지 않는다.

| ID / 원본 파일 | 디자인 레이어 (총 45개) | 사용자 조절 파라미터 |
|---|---|---|
| `navy_cyan` / 01_navy_cyan_gradient.jsx | Deep ocean gradient; Indigo atmosphere(48); Soft turquoise light(45); Midnight shading(48); Fine grain / optional(22, Overlay) | 3점 색상·방향, 조명 위치·반경·색·강도, 음영, grain |
| `white_diagonal` / 02_white_diagonal.jsx | Pearl gradient; Upper plane shadow(24); Upper pearl plane; Lower plane shadow(20); Lower cool plane; Fold edge highlight(70); Fine grain / optional(17, Overlay) | 사선 각도/면적, 면 색, 그림자, 하이라이트, grain |
| `glowing_lines` / 03_thin_glowing_lines.jsx | Midnight gradient; Blue atmosphere(45); Soft diagonal lines(78, Screen); Diffused light(58, Screen); Fine highlights(80, Screen); Fine grain / optional(18, Overlay) | 선 개수·간격·각도·두께·색, glow, 조명, grain |
| `blue_halftone` / 04_blue_halftone.jsx | Blue gradient; Gentle center light(35); Upper left halftone(78, Screen); Lower right halftone(78, Screen); Fine grain / optional(19, Overlay) | 도트 크기·간격·밀도·감쇠, 대칭/색, 조명, grain |
| `pastel_mesh` / 05_pastel_mesh.jsx | Lavender base; Periwinkle(65); Peach light(65); Aqua haze(58); Rose haze(50); Soft cream center(65); Fine grain / optional(20, Overlay) | 3점 바탕 색, 5개 조명 색·중심·크기·강도, grain |
| `black_gold` / 06_black_gold_frame.jsx | Charcoal gradient; Warm charcoal light(20); Warm metallic frame; Delicate gold highlight(80); Fine grain / optional(20, Overlay) | 금속 색, 모서리 길이·여백·선 수·간격·굵기, grain |
| `digital_grid` / 07_digital_grid.jsx | Deep blue gradient; Central blue light(44); Soft grid(65, Screen); Quiet grid junctions(70, Screen); Fine grain / optional(18, Overlay) | 격자 간격·굵기·중심 감쇠, 교차점, 조명, grain |
| `beige_paper` / 08_beige_paper_grain.jsx | Warm ivory paper; Soft natural daylight(63); Warm edge shading(25); Fine grain / optional(32, Overlay); Fine paper fibers(18) | 종이 색, 섬유 밀도/길이, 질감, 자연광 |

### 2.2 기본값 추적표

원본 값은 변경하지 않는 `original` 프리셋에 저장한다. 좌표·다각형·선 공식과 레이어별 정확한 색상은 JSX와 대조하여 구현한다. 아래 표는 특히 중요한 변환 기준이다.

| 디자인 | 바탕 3색 RGB 및 방향 | 핵심 기본값 |
|---|---|---|
| Navy Cyan | (8,18,49) → (16,46,89) → (16,105,132), 가로 | 조명 중심 (330,200), (1090,670), 음영 (730,900); grain 3/22 |
| White Diagonal | (250,251,252) → (237,242,247) → (215,225,234), 세로 | 원본 다각형 좌표와 그림자 반경 26/30; grain 2/17 |
| Glowing Lines | (9,15,38) → (15,36,68) → (8,22,46), 세로 | 기본 사선 8+7개, 강조선 2개, 확산 blur 9; grain 3/18 |
| Blue Halftone | (12,29,62) → (25,70,126) → (32,106,151), 세로 | 각 코너 13×19 후보, stagger 21, 간격 42, 거리 기반 감쇠; grain 3/19 |
| Pastel Mesh | (206,204,245) → (235,218,245) → (247,215,226), 가로 | 5개 mist 중심과 색상 유지, blur 125~150; grain 2.8/20 |
| Black Gold | (13,15,19) → (30,32,38) → (10,12,16), 세로 | 3중 모서리 프레임, 간격 16, 굵기 1.7; grain 3/20 |
| Digital Grid | (8,21,42) → (17,47,79) → (9,27,50), 세로 | 15×23 지점마다 가로/세로 세그먼트(690회 호출), 간격 66, 중심 거리 감쇠; grain 3/18 |
| Beige Paper | (249,244,232) → (239,230,212) → (219,202,177), 세로 | 섬유 180개, 원본 LCG seed=8719, grain 7/32 |

주의: `grain amount`는 Photoshop Add Noise 인자이며 Pillow/NumPy의 표준편차와 동일하지 않다. Python 변환 계수는 캘리브레이션 및 시각 검수 후 명세에 기록한다. 기본 섬유는 원본 LCG 공식을 재현하고 사용자 seed는 변형용으로 사용한다.

## 3. 시스템 구성

- Python 3.12 (초기 지원 기준 제안; 의존성 및 패키징 검증에 따라 고정 버전 조정)
- PySide6: Qt Widgets 기반 데스크톱 GUI, Qt signal/slot, QColorDialog, QThread 작업자
- Pillow: 래스터 도형, 필터, RGBA 합성, 인코딩, ImageCms 색 프로파일
- NumPy: 연속 그라데이션, 거리 감쇠, 알파·블렌딩 및 난수 연산. CPU 우선, GPU는 필수 아님.
- pytest + pytest-qt: 엔진/GUI 자동화 테스트, 수동 이미지 검수 및 실행 파일 검증 별도
- PyInstaller: Windows 11 x64 독립 실행형 패키징; GitHub Actions Windows runner에서 빌드/테스트 예정

GUI → 디자인 상태(불변 스냅샷) → RenderRequest → TemplateRegistry → LayerRecipe[] → Renderer/Compositor → Preview 또는 Export.

GUI는 상태 변경과 결과 표시를 담당하고 파일 저장·연산 로직을 직접 호출하지 않는다. 엔진은 Qt에 의존하지 않아 CLI 테스트 및 향후 다른 UI에 재사용 가능해야 한다. 모든 템플릿은 동일한 레이어 생성·렌더링·합성·내보내기 인터페이스를 구현한다. 원본 코드를 8번 반복 번역하지 않는다.

### 3.1 모듈 책임 (제안)

```text
Background-Studio/
  pyproject.toml
  src/background_studio/
    __main__.py
    model.py                 # CanvasSpec, ProjectState, LayerState, RenderRequest
    validation.py            # 범위·스키마 검증
    engine/
      renderer.py            # 레이어별 순차 렌더링, cancel/progress
      primitives.py          # gradient, polygon, line, ellipse, mist
      compositor.py          # 알파 합성, blend mode
      noise.py               # 고정 seed, grain, fiber
      coordinates.py         # 좌표/해상도 스케일
    templates/
      registry.py            # 디자인 등록 및 schema
      navy_cyan.py
      white_diagonal.py
      glowing_lines.py
      blue_halftone.py
      pastel_mesh.py
      black_gold.py
      digital_grid.py
      beige_paper.py
    project/
      storage.py             # JSON 열기/저장, 버전 마이그레이션
    export/
      image_writer.py         # 파일 형식, ICC, 원자적 저장
      batch.py                # 작업 큐, seed 및 manifest
    ui/
      main_window.py
      library_panel.py
      preview.py
      settings_panel.py
      layer_panel.py
      batch_dialog.py
      worker.py
    resources/               # 아이콘, 기본 설정, 번들 라이선스
  tests/                     # unit, integration, gui, fixtures
  reference/original/        # 수정하지 않은 JSX 및 README (공개 권리 확인 후 등록)
  docs/superpowers/specs/
  docs/superpowers/plans/
  .github/workflows/
```

실제 모듈·함수 시그니처, 패키지 설치 방식 및 테스트 경로는 승인된 명세를 기준으로 Writing Plans 단계에서 구체화한다.

## 4. 렌더링 상세 설계

### 4.1 해상도 및 좌표

| 프리셋 | px |
|---|---|
| FHD | 1920×1080 |
| QHD | 2560×1440 |
| 4K UHD | 3840×2160 |
| 8K UHD | 7680×4320 |
| 원본 테스트 | 3000×2000 |
| 원본 정식 | 6000×4000 (초기 기본값) |
| SNS | 1080×1080 |
| 세로 | 1440×2560 |
| A4 인쇄 | 2480×3508, 300 PPI |
| 사용자 지정 | 가로/세로 각각 256~8192, 총 33,177,600px 이하 |

초기 제안 한계는 8K UHD 총 화소수 기준이다. 초과 입력은 생성 전에 거부하고 이유를 표시한다. 사용 가능한 RAM에 따른 추가 제한은 벤치마크 후 확정한다. DPI/PPI는 기본 300, 직접 지정 72~600; 실제 픽셀 수를 자동으로 변경하지 않는다.

원본 좌표를 x/1500, y/1000의 정규화 좌표로 저장한다. 사선 도형의 꼭짓점과 조명 중심은 캔버스의 가로·세로 비율에 따라 배치하며, 원형 도트·선 두께·blur·격자 간격은 min(W/1500,H/1000)을 기준으로 스케일하여 타원 찌그러짐을 방지한다. 타원형 조명의 x/y 반경은 각각의 축 기준으로 배치한다. 3:2에서는 원본 비율을 유지하고, 16:9/9:16/1:1에서는 가장자리 여백·패턴 밀도를 안전하게 재계산한다. 단순 크롭/리사이즈가 아니라 대상 해상도에서 직접 재렌더링한다. 다른 비율의 사선 각도는 원본과 달라질 수 있다.

### 4.2 레이어와 합성

- 레이어 상태: 안정적인 ID, 표시 이름, 종류, visible, opacity(0~100 정수), blend mode, template-specific parameters, 순서.
- v1.0의 합성 모드: Normal, Screen, Overlay, Multiply. 원본에서 사용하는 Normal/Screen/Overlay는 필수 회귀 검증. 선택된 레이어의 모드 변경은 UI로 지원한다.
- 8bit RGBA 출력, 합성 중 필요한 정밀도는 float32 블록 또는 동등 구현으로 확보한다. 올바른 알파 합성·클램핑을 적용한다. 색역 밖 값, NaN 및 무효 수치는 생성 전에 처리한다. 기본 sRGB 성분 기준으로 원본 모드를 근사하며 색관리 및 정밀도 차이는 알려진 제한으로 표시한다.
- 모든 레이어는 생성 설정으로 표현하는 비파괴 편집 방식. 최종 렌더 시 레이어를 순차 생성/합성 후 해제한다. 미리보기만 제한된 용량의 캐시를 사용한다.
- 레이어 가시성, 불투명도, 순서, 기본값 복원 제공. 바탕 레이어까지 숨기면 투명 영역이 나타나며 미리보기는 체크무늬로 표현. PNG/WebP는 알파 유지, JPG는 흰색 matte로 합성.
- glow 파생 레이어는 원본 선 생성 파라미터와 연동하되 가시성/불투명도/blur는 독립 설정으로 유지한다. 레이어 표시를 끄더라도 별도 켜진 파생 glow는 자체적으로 출력된다. 순서 변경 시 파생 레이어는 원본의 이미지 배열 위치가 아니라 안정적인 ID에 의존한다.
- 레이어 추가/삭제, 직접 래스터 수정과 임의 브러시는 초기 범위에서 제외한다.

### 4.3 반복 가능한 렌더링

프로젝트별 seed를 기본 제공하며 디자인 변형 시 새 seed를 명시적으로 생성한다. seed와 모든 파라미터를 저장한다. 디자인별/레이어별 seed는 안정적인 해시로 파생하며 Python 런타임의 랜덤 해시값에 의존하지 않는다. 동일 엔진 버전·의존성·해상도·설정·seed에서 동일한 디코딩 픽셀을 재생성하는 것을 목표로 한다. 서로 다른 해상도나 Pillow/NumPy 버전 사이의 픽셀 동일성은 보장하지 않는다. 미리보기와 최종은 같은 디자인과 상대적 배치·색을 공유하지만 입자/안티앨리어싱 차이가 날 수 있다.

## 5. GUI 및 사용자 작업 흐름

기본 언어 한국어, 원본 디자인 영문 이름 병기. 기본 테마는 OS 연동, 밝은/어두운 테마 선택. 메뉴/컨트롤은 키보드와 스크롤 접근 가능하게 한다. 작은 창/높은 DPI 배율에서 패널이 잘리지 않도록 한다. GUI 배치는 이전에 제시한 3패널 개념 시안을 기준으로 한다.

| 영역 | 요구사항 |
|---|---|
| 좌측 디자인 라이브러리 | 8종 썸네일, 이름, 선택 상태 |
| 중앙 미리보기 | Fit/100%/확대·축소, 해상도·상태, 투명 체크무늬, 렌더 중 표시 |
| 우측 설정 | 공통 색상/해상도/Seed와 템플릿별 파라미터; 수치 범위 및 기본값; 색상 선택창/HEX |
| 레이어 패널 | 눈 아이콘(표시/숨김), 불투명도, 모드, 이동, 순서, 초기화 |
| 상단·하단 | 새 프로젝트, 열기, 저장, 내보내기, 일괄 생성, 설정; 진행 상태와 오류 메시지 |

기본 플로우: 디자인 선택 → 파라미터 편집 → 저해상도 미리보기 자동 갱신 → 레이어 편집 → 출력 해상도/형식 선택 → 출력 생성 → 지정 경로 저장. 변경사항이 남은 프로젝트를 닫거나 전환하면 저장/버리기/취소 선택. 프로젝트 전환 시 다른 작업의 늦은 결과가 현재 화면을 덮어쓰면 안 된다.

설정 변경 시 150~250ms 디바운스를 기본값으로 한다. 미리보기 최대 긴 변 960px(비율 유지), 최종 출력과 분리된 worker에서 렌더링. 요청 ID와 취소 토큰을 사용해 최신 요청만 UI에 표시한다. 캐시는 제한된 메모리에서 유지하며 설정 변경에 관련된 레이어만 무효화할 수 있도록 한다. 이미지 생성 중 GUI 이벤트는 계속 처리되어야 한다. 최종 출력 작업 중 디자인 편집이 허용되더라도 이미 시작한 작업은 불변 스냅샷을 사용한다. 미리보기 캐시를 최종 출력에 재사용하지 않는다.

## 6. 랜덤·일괄 생성

- 랜덤 모드: 색상만, 효과만, 전체 변형. 원본 프리셋의 구조는 유지하고 각 템플릿의 안전한 범위에서만 변형한다. 해상도와 출력 폴더는 랜덤 변경하지 않는다.
- 사용자 지정 seed 입력 범위: 0~2^32−1 정수. 각 변형의 seed는 저장하고 개별 생성 재현을 지원한다. 선택된 레이어/설정의 잠금은 후속 고도화로 분리 가능하다.
- 배치 설정: 하나 이상 디자인(최대 8), 변형 수 1~100/디자인, 해상도 1~5종, 단일 형식, 폴더. 기본 1디자인×1변형×1해상도, 최대 4,000장. 100장 초과는 총 수와 디스크 공간 안내 및 추가 확인.
- 큐는 처음에 단일 최종 렌더 작업만 순차 실행한다. 현재 항목, 전체 성공/실패/취소 수, 진행률, 경과시간, 남은 시간(추정임 표시)을 제공한다. 실제 소요 시간 자료가 없으면 ETA는 미표시.
- 배치 중 실패 시 해당 항목 오류 기록 후 나머지 실행. 취소 시 현재 렌더의 협력적 취소 지점에서 정리하고 대기 항목 실행 금지. 이미 저장 완료한 정상 파일은 삭제하지 않는다.
- 파일명 기본 예: `navy_cyan_s0000008719_6000x4000_0001.png`. 기존 파일명 충돌 시 자동으로 새 번호 부여하거나 저장 건너뜀(사용자 선택), 기본값은 새 번호. 파일 생성 순서 및 경로를 manifest에 기록한다.
- manifest(JSON 또는 CSV): job ID, design ID, engine/schema version, params 또는 프로젝트 스냅샷 참조, seed, 해상도, 형식, 결과 경로, 성공/실패/취소, 오류 메시지. 비정상 종료 시 정상 완료한 결과가 남아야 하며 마지막 완료 항목까지의 manifest는 저장한다. 완전한 자동 재개 기능은 후속 범위로 둔다.

## 7. 프로젝트 저장 및 내보내기

### 7.1 JSON 프로젝트

기본 확장자 `.bgstudio.json` (제안). 최소 필드:

```json
{
  "schema_version": 1,
  "engine_version": "1.0.0",
  "design_id": "navy_cyan",
  "canvas": {"width": 6000, "height": 4000, "ppi": 300, "color_space": "sRGB"},
  "seed": 8719,
  "parameters": {},
  "layers": [],
  "export": {"format": "png", "quality": 95}
}
```

위 JSON은 필드 구조 설명용으로, 실제 저장 시에는 템플릿 파라미터와 모든 레이어 상태가 채워져야 한다. 스키마 및 수치/색상 범위 확인, 누락/알 수 없는 템플릿 ID·중복 레이어 ID·미래 스키마 버전·손상 JSON은 명시적 오류로 안내한다. 기존 프로젝트를 조용히 덮어쓰거나 무효 기본값으로 대체하지 않는다. 구버전은 지원된 명시적 마이그레이션으로만 읽고 원본 보존. 임의 코드나 pickle 실행 금지. 프로젝트 파일 경로·이름에 한글과 공백을 지원한다.

### 7.2 파일 출력

| 형식 | 기본 저장 정책 |
|---|---|
| PNG | 무손실, RGBA(필요 시), ICC sRGB, DPI 메타데이터 |
| JPG | RGB, 흰색 matte, 품질 기본 95(1~100), ICC sRGB 및 DPI |
| WebP | 기본 무손실, 사용자 lossy 품질 선택(1~100), 알파/ICC 지원 확인; PPI 메타데이터는 형식 지원 범위에 한함 |
| JSON | 설정을 저장, 나중에 동일 디자인 편집 가능. 이미지 자체는 포함하지 않음 |

출력 폴더의 접근권한, 형식/확장자, 디스크 부족을 확인한다. 같은 파일시스템 내 임시 파일에 완전 인코딩 후 원자적으로 확정(덮어쓰지 않는 경로 확보 포함). 실패 또는 취소 시 임시 파일 정리, 기존 사용자 파일 유지. 파일 경로나 오류 로그에 민감정보/계정 정보가 없어야 한다. 외부 네트워크 전송 없음. ICC sRGB 프로파일 생성 또는 번들 방식의 호환성과 라이선스를 확인한다.

## 8. 성능·안정성·보안

6000×4000의 RGBA 버퍼 한 개는 96,000,000 bytes(약 91.6 MiB), 8K UHD는 132,710,400 bytes(약 126.6 MiB)이다. 여러 레이어 및 float 연산 배열을 동시에 유지하면 메모리가 급격히 늘므로 순차 합성, 가능한 작은 연산 블록, 브로드캐스트 좌표, 재사용 버퍼, 미리보기 캐시 제한을 사용한다. 연산이 캔버스 가장자리를 넘는 도형은 안전하게 클리핑한다. 작은 선·도트의 계단 현상은 마스크 안티앨리어싱 또는 국소 supersampling으로 완화하며 전체 8K를 무조건 2~4배 확대 생성하지 않는다.

제안 성능 목표(실측 전 확정 보장 아님): Windows 11 x64, 16GB RAM, 일반 4~8코어 데스크톱 CPU, SSD의 기준 테스트 환경을 기록. 미리보기 960px의 중위 렌더 시간 500ms 이하, 6000×4000 단일 디자인 15초 이하, 8K UHD 30초 이하, 6000×4000 peak RSS 1GiB 이하, 8K peak RSS 1.5GiB 이하를 목표로 설정한다. 첫 측정 후 검증용 목표 조정이 필요하면 결과·이유를 기록하고 승인을 받는다. 20회 연속 렌더/배치 중 캐시로 인한 메모리 증가 추세를 확인한다. 시간이 긴 Pillow 호출은 즉시 중단되지 않을 수 있으므로 취소 대기 상태 표시 후 안전하게 정리한다.

GUI 작업은 main thread에서만, CPU/IO 작업은 worker에서 실행. Qt 스레드에 결과만 전달하고 worker에서 위젯을 직접 수정하지 않는다. 취소 요청 후 새 파일 확정 금지(이미 확정된 파일 제외). 오류/디스크 부족/취소/창 닫기에서 교착 또는 파일 손상이 없어야 한다. 스키마 입력에 대한 크기·개수 제한을 적용하고 JSON을 실행 코드로 해석하지 않는다.

## 9. 테스트 및 승인 기준

| 영역 | 승인 기준 |
|---|---|
| 원본 기능 | 8개 프리셋 등록, 원본 디자인 레이어 45개(5/7/6/5/7/5/5/5), 기본 색과 순서·불투명도·모드가 원본과 일치 |
| 이미지 검증 | 8종 × 3000×2000 및 6000×4000 총 16개 생성·디코딩 성공; 16:9, 9:16, 1:1, A4, 8K 대표 출력의 크기·레이아웃 수동 검수 |
| 합성 | Normal/Screen/Overlay/Multiply의 알려진 픽셀 예제, 알파=0/1 및 중간값, opacity 0/100, layer visibility 및 순서 변경 테스트 |
| 미리보기 | 최신 요청만 반영, 오래된 렌더 폐기, 미리보기 스케일 비율 유지, GUI 응답성 및 DPI 배율 검수 |
| 설정·재현 | 8종 설정/JSON round-trip, 동일 seed+버전의 픽셀 재현, 색상/숫자 유효성, 원본 복원 |
| 파일 | PNG/JPG/WebP 이미지 재열기, 폭·높이·색공간/알파·지원되는 ICC/DPI 확인, 경로 충돌/한글/공백/읽기전용/디스크 부족 처리 |
| 일괄 | 최소 2디자인×3변형×2해상도 12건의 파일·manifest 일치, 취소 시 완료 파일 보존 및 신규 파일 확정 금지, 일부 실패 후 후속 처리 |
| 경계값 | 잘못된 해상도/화소수/색상·Seed, 손상 JSON, 미지원 스키마, 레이어 ID 중복, 큰 작업 제한 및 취소 테스트 |
| 성능 | 기준 환경/CPU/RAM/버전/8종별 속도 및 peak RSS를 측정·기록; 목표 대비 차이와 조치 명시 |
| 배포 | Windows 11 x64 깨끗한 환경에서 Python/Photoshop 설치 없이 EXE 실행, 디자인 미리보기·출력·프로젝트 재열기, 인터넷 차단 상태 확인 |

시각 승인: 원본 실제 Photoshop 출력이 없으면 JSX 기본값 비교 및 Python 첫 출력에 대한 육안 검수까지만 완료 가능하다. 원본과 픽셀 수준 일치했다고 주장하지 않는다. 실제 Photoshop 레퍼런스가 제공되면 별도 색상/구조 비교 보고서를 작성한다. 엔진의 승인된 초기 출력은 버전이 지정된 작은 골든 이미지 및 구조적 검사(색 범위, 위치, 레이어 가시성)에 사용한다. 단순 이미지 해시를 모든 플랫폼 공통의 정답으로 간주하지 않는다.

## 10. 개발 순서 및 Superpowers 운영

이 표의 가중치는 이전 제안과 동일한 예상 작업 비중이며 현재 진행률이 아니다. 후속 구현 계획은 엔진·편집기·출력/배포 등 각 검증 가능한 단계로 분리한다.

| 단계 | 작업 | 비중 | 완료 산출물/게이트 |
|---|---|---:|---|
| 1 | 요구사항 및 상세 설계 | 5% | 이 문서 승인, 모호한 결정 기록 |
| 2 | 공통 렌더링 엔진 | 15% | gradient/mist/noise/geometry/blend 단위 테스트 통과 |
| 3 | 원본 8종 이식 | 15% | 레이어 인벤토리 일치, 16개 출력·시각 검수 |
| 4 | 통합 GUI | 15% | 디자인 선택/패널/해상도/기본 설정 조작 |
| 5 | 실시간 미리보기 및 설정 | 15% | 최신 결과·디바운스·취소 검증, 8종 파라미터 동작 |
| 6 | 레이어 관리 | 10% | 표시·opacity·순서·모드·초기화 검증 |
| 7 | 랜덤 및 일괄 생성 | 10% | 동일 seed 재현, 12개 배치·취소·manifest 검증 |
| 8 | 프로젝트 및 이미지 저장 | 5% | JSON round-trip·PNG/JPG/WebP·오류 경로 검증 |
| 9 | 성능 최적화 및 테스트 | 5% | 통합 테스트, 벤치마크, 수동 QA 기록 |
| 10 | EXE 패키징 및 릴리스 | 5% | 깨끗한 Windows 실기/VM 검증, 산출물·SHA-256·릴리스 노트 |

운영 원칙:

1. **brainstorming**: B-2 선택 이후 상세 설계 문서 작성·검토. 본 문서 승인 전 제품 구현 금지.
2. **writing-plans**: 승인된 명세를 바탕으로 실제 경로·인터페이스·실패 테스트·구현·검증·커밋 단위 계획 작성. 계획 승인 이후 구현.
3. **using-git-worktrees**: Git 저장소 생성/연결 승인이 있을 경우 원본 및 기본 브랜치 보호, 격리된 기능 브랜치에서 진행. 현재 제공된 Git 저장소 주소는 없음. 기존 ZIP은 그대로 보존한다.
4. **test-driven-development**: 각 기능은 실패 테스트 → 최소 구현 → 통과 → 리팩토링 → 검증. 이미지 기반 테스트는 승인된 레퍼런스와 허용 오차를 사용.
5. **executing-plans** 또는 **subagent-driven-development**: 세부 계획에 맞춘 구현. 실제 서브에이전트 사용 가능 여부에 따라 선택한다.
6. **systematic-debugging**: 테스트 실패 또는 예상치 못한 결과의 재현·근본 원인 분석 후 수정. 무근거 반복 수정 금지.
7. **requesting-code-review**: 요구사항 대비 변경 검토. 독립 리뷰가 불가능하면 자체 검토임을 명시.
8. **verification-before-completion**: 실제 명령/출력/환경/성능 검증 근거로만 완료 판단.
9. **finishing-a-development-branch**: 모든 필수 테스트·검토 통과 후 승인된 방식으로 브랜치 통합 및 릴리스. 원본/권한/라이선스 확인 전 공개 업로드 금지.

## 11. 배포 및 유지보수

Windows 11 x64의 단일 EXE를 목표로 한다. PyInstaller one-dir로 먼저 진단 및 안정성 검증 후 one-file 배포를 별도 테스트한다. one-file EXE의 임시 압축 해제, 실행 지연, 보안 솔루션 오탐 가능성을 확인하고 릴리스 노트에 명시한다. OS별 빌드가 필요하므로 Windows EXE를 macOS에서 그대로 실행하지 않는다. macOS 지원은 추후 별도 네이티브 빌드 및 서명/공증 검토. 사용자는 Python·Photoshop을 별도 설치할 필요가 없어야 한다.

릴리스 파일: EXE, SHA-256, 사용설명, 변경이력, 지원 환경, 알려진 제한, 의존성·Qt 관련 라이선스 고지. GitHub 저장소/공개 범위/릴리스 배포 대상은 별도 지정 필요. 업로드된 JSX의 재배포 권리가 확인되기 전 공개 리포지토리에 원본을 게시하지 않는다.

## 12. 설계 검토 결과 및 현재 상태

원본 ZIP을 직접 열어 README와 8개 디자인 블록을 대조했다. 45개 디자인 레이어, 원본 색상·좌표·모드·노이즈, 1500×1000 좌표계 및 두 해상도를 확인했다. 사전 자체 검토에서 해상도 상한, 취소 처리, 늦은 미리보기 결과, 출력 충돌, seed 재현 범위, 파생 glow, JSON 오류, 투명 배경, Photoshop 시각 검증 부재를 명시했다.

독립 서브에이전트 리뷰는 수행하지 않았다. 설계 문서는 자체 검토 기준이며, 구현·성능 측정·실제 GUI 검증·Windows EXE 생성·릴리스는 아직 수행되지 않았다. 원본 Photoshop 실행 결과가 없는 상태에서 원본과 픽셀 동일성을 주장할 수 없다.

다음 게이트: 사용자가 이 설계 명세서를 승인하면 `superpowers:writing-plans`로 테스트 중심의 상세 구현 계획을 작성한다. 이 문서는 로컬 제공용이며 기존 Git 저장소가 제공되지 않아 커밋 또는 원격 게시하지 않았다.
