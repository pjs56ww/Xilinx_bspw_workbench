# CLAUDE.md — bspw 프로젝트 작업 규칙

> 이 파일은 Claude Code가 매 세션 처음에 읽는 프로젝트 헌장이다. 짧고 강한 신호만 담는다.
> 전체 요구사항은 `docs/PRD_v4_2.md`, 의사결정은 `DECISIONS.md`, 역할 분담은 `ROLES.md`, 작업 단위는 `tasks/`에 있다.

## 1. 한 줄 목적

Vivado가 export한 XSA를 **Vitis 없이** 직접 파싱해, Zynq-7000 standalone BSP의 `xparameters` 계열 헤더와 driver config를 생성하고, **동결된 Vitis 산출물(golden)과 diff**로 정확도를 검증하는 폐쇄망용 CLI 도구.

## 2. 절대 규칙 (위반 금지)

- **제품에 네트워크/AI 기능을 넣지 않는다.** 외부 API 호출, 외부 AI 연동, 텔레메트리 전부 금지. 제품은 오프라인에서 100% 동작해야 한다.
- **MVP는 외부 패키지 없이 동작해야 한다.** core 파싱/생성/diff는 **표준 라이브러리만** 사용한다 (`zipfile`, `xml.etree.ElementTree`, `json`, `csv`, `pathlib`, `argparse`, `dataclasses`, `enum`, `typing`, `unittest`).
- **테스트는 `unittest`로 작성한다. pytest 등 외부 러너 금지.** 실행: `python scripts/run_tests.py`.
- **설정 파일은 MVP에서 JSON.** (catalog/profiles). YAML은 D-009 확정 후에만 도입한다.
- **`lscript.ld` 생성은 M0 범위가 아니다.** M1+에서 다룬다.
- **golden/ 안의 Vitis 산출물·실제 XSA는 절대 코드로 합성/위조하지 않는다.** 그 데이터는 사용자가 Vitis PC에서 직접 채운다. 없으면 관련 테스트는 `skipTest`로 건너뛴다.

## 3. 파서 필수 주의 (과거 구현에서 깨진 부분)

- **architecture 판별**: `*.xsa.xml`의 `<SYSTEMINFO>` 태그를 최우선 신뢰. 파일명/문자열 추측 금지.
- **`.hwh` 선택**: `sysdef.xml`에서 `Type="HW_HANDOFF"` 엔트리를 기준으로 고른다. 후보가 여러 개일 수 있다.
- **ElementTree falsiness**: 자식 없는 `Element`는 falsy다.
  - 금지: `if elem:`
  - 필수: `if elem is not None:`
- **unsupported 구조는 fatal이 아니라 warning.** 분석을 중단하지 말고 `HardwareModel.warnings`에 쌓는다. fatal과 warning을 명확히 구분.

## 4. 코딩 컨벤션

- Python 3.12, 타입 힌트 필수, 경로는 `pathlib.Path`, 파일 입출력 인코딩은 항상 `encoding="utf-8"`.
- 데이터 구조는 `bspw/core/hardware_model.py`의 `@dataclass`를 **단일 진실원본**으로 쓴다. 새 필드가 필요하면 거기 먼저 추가하고 DECISIONS.md에 남긴다.
- 전역 상태 금지. 작은 순수 함수 우선. 모듈은 한 가지 책임만.
- Windows 경로(드라이브 문자, 공백 포함)를 깨지 않게 처리.
- 모든 공개 함수에 docstring. 관련 PRD 섹션 번호를 docstring에 적는다.

## 5. 작업 리듬 (반드시 지킬 것)

이 프로젝트는 **단계별 + PASS 카운트 검증** 방식으로 진행한다.

1. task 문서(`tasks/*.md`)의 단계(Step)를 **순서대로** 한 번에 하나씩 구현한다.
2. 각 Step이 끝나면 `python scripts/run_tests.py`를 돌리고 결과를 `Step N: X/Y PASS` 형식으로 보고한다.
3. **테스트가 green이 아니면 다음 Step으로 넘어가지 않는다.**
4. 마일스톤(S0, M0...) 경계에서는 멈추고 사용자/지시자 검토를 받는다. 임의로 다음 마일스톤을 시작하지 않는다.
5. 범위 밖 작업(§2, PRD §3.2 Out of Scope)은 하지 않는다. 필요해 보이면 먼저 제안만 한다.

## 6. 지금 할 일

- 타겟 보드: **PYNQ-Z2** (Zynq-7020 `xc7z020clg400-1`, 개인 보유) (D-013).
- 툴체인/golden: **Vitis 2025.2 Unified (System Device Tree)**. golden은 SDT 포맷이며 고전 2023.1 가정은 supersede됨 (D-014).
- 개발 단계 보안 후순위 — 공개 보드라 외부 AI 제약 없음 (D-012). 단 제품 자체는 §2대로 오프라인 유지.
- **S0 완료 ✅** — HWH net 추적 → `IRQ_F2P` → `gic_id`, golden 일치 검증 (18/18 PASS).
- 현재 마일스톤: **M0**. 다음 작업: `tasks/M0_mvp_slice.md`의 **T1**(XSA 해제/인벤토리)부터.
- M0의 interrupt_map / 생성 / diff는 **D-016** 규약을 따른다(인터럽트 ID는 절대값 보관·diff/emit 시 ±32 정규화, 컨트롤러는 이름이 아니라 주소 `0xf8f01000`로 식별).

## 7. 실행 방법

```bash
python -m bspw version          # 동작 확인
python -m bspw --help           # CLI 표면 확인
python scripts/run_tests.py     # 전체 테스트 (unittest)
python -m bspw spike-s0 <path/to/system.hwh>   # S0 대상
```

## 8. 핵심 결정 요약 (상세는 DECISIONS.md)

- Vitis-free 생성이 메인. golden은 **Vitis 2025.2 (SDT)** 로 생성하는 oracle (런타임 의존 아님) (D-014).
- 성공 기준은 byte 일치가 아니라 **macro Tier A(100%) / B(95%) / C(제외)** (D-005).
- 주소/인터럽트는 "0 누락"이 아니라 **fixture에서 supported로 정의한 대상 100% 일치** (D-006).
- **2025.2 SDT golden 규약 (D-016)**: 인터럽트 ID는 절대값으로 보관, emit/diff 시 ±32 정규화(`gic_id = 32 + (interrupts & 0xFF)`); 컨트롤러는 이름이 아니라 interrupt-parent 주소 `0xf8f01000`로 식별. 인스턴스 식별은 `DEVICE_ID` 대신 `COMPATIBLE`+`reg` (D-014).
