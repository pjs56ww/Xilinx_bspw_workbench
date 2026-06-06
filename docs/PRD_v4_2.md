# PRD v4.2 — XSA-to-BSP Workbench

> 버전 계보: v3(초안) → v4(틀 재정립: Vitis-free 우선) → v4.1(범위·성공기준 정교화) → **v4.2(최종 정리)**
>
> v4.2 변경:
> 1. "전체 대체 아님" 범위 한정 메시지를 §1.1 한 곳으로 단일화하고 본문 곳곳의 반복 narration 제거(방어적 톤 완화).
> 2. "Claude 리뷰 요청 체크리스트"는 제품 스펙이 아니라 개발 프로세스 메모이므로 본문에서 빼고 **부록 A**로 분리.
> 3. interrupt connectivity 추적을 **최대 리스크로 격상** → M0 이전에 검증하는 **선행 spike(S0)** 신설, HWH net 추적 방식 명시.
> 4. `driver_version` 데이터모델 ↔ driver catalog 불일치 해소(catalog에 version match 추가, MVP는 best-effort).
> 5. `lscript.ld` 생성을 MVP(M0)에서 제외하고 **M1+**로 이동.

---

## 0. 한 줄 정의

Vivado가 export한 XSA를 직접 파싱해 **Zynq-7000 standalone BSP에 필요한 하드웨어 메타데이터, `xparameters` 계열 헤더, driver config 산출물**을 Vitis 런타임 의존 없이 생성하고, 동결된 Vitis 산출물과 diff로 정확도를 검증하는 **폐쇄망 친화 CLI 도구**.

---

## 1. 제품 thesis

```text
Vitis가 자동 생성하는 BSP header/config 산출물을
XSA 기반으로 직접 재현하고,
동결된 Vitis 결과와 diff하여 신뢰도를 검증한다.
```

### 1.1 Vitis-free의 의미 (범위의 단일 기준점)

**Vitis-free가 의미하는 것 (초기 범위)**

- 일상적인 분석·생성·검증 실행 시 Vitis를 호출하지 않는다.
- XSA를 직접 파싱해 `hardware.json`, `address_map.csv`, `interrupt_map.csv`, `driver_plan.json`을 만든다.
- `xparameters.h`, `xparameters_ps.h`, driver `_g.c` config를 직접 생성한다.
- 동결된 Vitis golden fixture와 diff하여 정확도를 검증한다.

**Vitis-free가 의미하지 않는 것 (초기 범위에서 안 함)**

- Vitis 없이 `libxil.a` 전체를 컴파일한다.
- Vitis 없이 FSBL 전체 프로젝트를 완전 생성한다.
- Vitis 없이 BOOT.BIN 패키징까지 완전 대체한다.
- 모든 Xilinx IP 드라이버 빌드 시스템을 자체 구현한다.

> 즉 초기 목표는 **BSP 전체 빌드 시스템 대체**가 아니라 **BSP header/config 생성과 검증 가능한 기반 확보**다. 본 문서에서 "범위"에 대한 판단이 필요하면 이 절을 기준으로 한다.

### 1.2 Vitis의 역할 — backend가 아니라 oracle

- Vitis(2025.2 Unified)가 설치된 별도 PC에서 대표 XSA에 대한 Vitis BSP 산출물을 한 번 생성한다.
- 이 산출물을 golden fixture로 동결한다.
- 이후 제품은 Vitis 없이 자체 생성 결과와 golden fixture를 diff한다.
- Vitis 버전이 바뀌거나 fixture를 갱신해야 할 때만 Vitis를 다시 사용한다.

이 결정은 폐쇄망 배포, 라이선스 seat, 재현성, CI 구성에 직접 영향을 준다.

---

## 2. 배경 및 문제 정의

대상 환경은 방산/사내 폐쇄망이다. 예상 제약:

- GitHub 및 외부 패키지 저장소 접근 제한
- 외부 AI / 외부 API / 외부 SaaS 사용 제한
- 개발 PC별 Vitis 설치 및 라이선스 seat 부담
- 오프라인 툴체인 중심 개발, Windows 기반 가능성 높음
- Python 패키지 설치가 자유롭지 않을 수 있음

현재 Vitis/Vivado 기반 BSP 개발의 문제:

1. Vitis가 생성하는 BSP 구조와 설정이 불투명하다.
2. 불필요한 드라이버·예제·라이브러리·selftest가 포함되어 BSP가 무거워지기 쉽다.
3. XSA 내부의 IP·주소맵·인터럽트·클럭·리셋 정보를 한눈에 보기 어렵다.
4. BSP를 목적별로 반복 생성하거나 비교하기 어렵다.
5. Vitis 버전에 따라 산출물이 달라질 수 있다.
6. 폐쇄망에서 개발 PC마다 Vitis를 설치·유지하는 부담이 크다.
7. BSP 생성 결과를 회귀 테스트하기 어렵다.

본 도구는 XSA를 직접 읽고, 산출물을 생성하고, Vitis golden과 diff하여 위 문제를 줄인다.

---

## 3. 제품 범위

### 3.1 In Scope — 초기 범위

- XSA(zip) 해제 및 내부 파일 인벤토리 생성
- `.hwh`, `sysdef.xml`, `*.xsa.xml` 파싱
- `ps7_init.c/h` 및 bitstream 존재 여부 확인
- Zynq-7000 하드웨어 모델 생성
- PS/PL IP 목록, AXI 주소맵, 인터럽트맵 추출
- 클럭/리셋 정보 일부 추출
- 드라이버 후보 분류 및 매핑 (`SKIP` / `META_ONLY` / `HAS_DRIVER` / `EMBEDDEDSW` / `FALLBACK`)
- `xparameters.h` / `xparameters_ps.h` / driver `_g.c` config 생성
- Vitis golden fixture와 diff (macro / address / interrupt / driver config)
- Full / Lightweight / Bootloader-only BSP Profile 및 profile diff
- 분석/생성 리포트 생성, 로컬 변경 이력 기록
- `lscript.ld` 초안 생성 *(M1+)*

### 3.2 Out of Scope — 명시적 비목표

- 제품 내 Claude/ChatGPT/Codex 연동, 외부 AI로 XSA·소스·로그 전송
- Linux/PetaLinux BSP 생성
- FPGA bitstream 합성·구현 자동화, HDL 자동 수정
- `.bit` 파일만으로 하드웨어 구조 역공학
- Vitis를 완전히 대체하는 독립 BSP 빌드 시스템
- `libxil.a` 전체 컴파일 / FSBL 전체 생성 / BOOT.BIN 패키징 완전 대체
- ZynqMP / MicroBlaze 정식 지원
- 모든 Xilinx IP driver mapping 자동화

> `libxil.a`, FSBL, BOOT.BIN, ZynqMP, SDT/Lopper는 후속 로드맵(§14)에서 다룬다.

---

## 4. 타겟 사용자

- **Primary**: Zynq-7000 펌웨어 개발자, 보드 bring-up 담당자, standalone BSP를 반복 생성하는 개발자, 폐쇄망에서 BSP 절차를 자동화하려는 개발자
- **Secondary**: 검증 엔지니어, 신규 입사자 교육 담당, 사내 개발 도구 담당, XSA 구조를 빠르게 확인해야 하는 시스템 엔지니어

---

## 5. 제품 원칙

1. **Vitis-free 우선** — 실행 시 Vitis를 매번 호출하지 않는다. Vitis는 golden 생성·교차검증 용도로만.
2. **Golden으로 검증** — 정확도는 주장하지 않고 동결된 Vitis 산출물과의 diff로 증명한다.
3. **폐쇄망 로컬 우선** — 모든 입출력·로그·이력은 로컬. 외부 네트워크 호출 없음.
4. **표준 라이브러리 우선** — `zipfile`, `xml.etree.ElementTree`, `json`, `csv`, `pathlib`, `argparse`, `dataclasses`, `unittest` 범위부터 구현. 외부 패키지는 선택 의존.
5. **사람이 승인** — 경량화·driver 제외·profile 변경·생성 반영은 사용자 승인. 자동 확정 없음.
6. **회귀 가능** — 모든 parser/generator는 sample XSA corpus + golden fixture 기반 regression test를 가진다.

---

## 6. 실행 환경

### 6.1 MVP 기준

- OS: Windows 10/11 우선
- Python: 3.12 우선
- 설치: 외부 `pip install` 없이 실행 가능한 구조 우선
- CLI shell: PowerShell / CMD
- 경로: Windows path 및 공백 포함 경로 지원
- 인코딩: UTF-8 기본
- 네트워크: 오프라인 실행 가능

### 6.2 선택 의존성 정책

외부 패키지가 필요하면 (1) 사내 미러, (2) 오프라인 wheelhouse, (3) vendor directory, (4) optional extras 중 하나로 처리한다. **MVP에서는 외부 패키지가 없어도 핵심 기능이 동작해야 한다.**

---

## 7. 핵심 워크플로우

```text
design.xsa
   │ (1) XSA Analyzer: 압축 해제 / hwh·sysdef·xsa.xml 파싱 / ps7_init 확인
   ▼
hardware model
   │ (2) 구조화 산출: hardware.json / address_map.csv / interrupt_map.csv / driver_plan.json
   ▼
header/config generator
   │ (3) 생성: xparameters.h / xparameters_ps.h / driver _g.c
   │        (lscript.ld 초안은 M1+)
   ▼
diff & validation
   │ (4) golden 비교: macro / address / interrupt / config diff
   ▼
bsp_report.md
   │ (5) profile 적용: Full / Lightweight / Bootloader-only
   ▼
목적별 header/config 산출물
```

---

## 8. 기능 요구사항

### 8.1 Project Workspace

CLI 기반 프로젝트 폴더 관리: 프로젝트 생성, 타겟 선택(MVP: `zynq7000`), 보드명·Vivado/Vitis 버전 기록, 입력 XSA 등록, 산출물 폴더 관리, golden fixture 연결, 상태 조회, 리포트 생성.

```bash
bspw init zynq_motor
bspw import-xsa design.xsa
bspw analyze
bspw gen-headers --profile lightweight
bspw diff --against golden/pynq_z2/vitis_2025_2
bspw profile diff full lightweight
bspw report
```

### 8.2 XSA Analyzer

- 입력: `.xsa`
- 처리: 압축 해제 → 내부 파일 목록 → `sysdef.xml` 탐색 → `Type="HW_HANDOFF"` 기준 `.hwh` 선택 → `.hwh` 파싱 → `*.xsa.xml` 파싱 → `<SYSTEMINFO>` 기반 architecture 판별 → `ps7_init.c/h`·bitstream 존재 확인
- 출력: `hardware.json`, `address_map.csv`, `interrupt_map.csv`, `driver_plan.json`, `bsp_report.md`

### 8.3 Hardware Model Viewer

CLI 테이블 표시: Processor / Memory / PS peripheral / PL AXI IP / Base·High·Size / Interrupt source·controller / GIC ID / Clock·Reset / Driver 후보 / 지원 여부 / Warning.

### 8.4 Header/Config Generator

생성 대상: `xparameters.h`, `xparameters_ps.h`, driver `_g.c`(예: `xgpio_g.c`, `xuartps_g.c`, `xgpiops_g.c`, `xscugic_g.c`). `lscript.ld` 초안은 **M1+**.

> 초기 생성기는 Vitis 산출물을 문자 단위로 완벽 재현하는 것이 아니라, 컴파일과 driver config에 필요한 핵심 macro/config(§13.6 Tier A/B)를 우선 재현한다.

### 8.5 Diff & Validation *(MVP 핵심)*

검증 항목: macro diff / address map diff / interrupt map diff / driver config diff / unsupported IP 목록 / unknown driver mapping 목록 / 주소 중복 / 주소 정렬 이상 / 인터럽트 미연결 / GIC ID 충돌 / stdin·stdout 미설정 / DDR memory 미탐지 / profile include·exclude 충돌.

출력: `diff_report.md`, `macro_diff.csv`, `address_diff.csv`, `interrupt_diff.csv`, `validation.json`.

### 8.6 BSP Profile Manager

Profile: Full / Lightweight / Bootloader-only (App-only·Custom은 후속).
설정: 포함/제외 드라이버, stdin/stdout peripheral, linker memory, assert on/off, examples 포함, selftest·filesystem·network stack 포함, debug/release.

```json
{
  "profile": "lightweight_uart_gpio",
  "target": "zynq7000",
  "cpu": "ps7_cortexa9_0",
  "os": "standalone",
  "include_drivers": ["uartps", "gpiops", "scugic"],
  "exclude_drivers": ["lwip", "xilffs", "usbps"],
  "options": {
    "stdin": "ps7_uart_1",
    "stdout": "ps7_uart_1",
    "enable_assert": false,
    "generate_examples": false,
    "linker_memory": "ps7_ddr_0"
  }
}
```

### 8.7 BSP Generator Backend

- **초기**: Pure Python header/config generator
- **Oracle**: Vitis 2025.2 (System Device Tree 플로우) — golden fixture 생성 전용, 교차검증 전용, 제품 런타임 dependency 아님 (DECISIONS D-014)
- **후속**: SDTgen·Lopper adapter / Makefile·embeddedsw backend

> **golden 기준 포맷 = Vitis 2025.2 SDT (D-014).** 2023.1 seat 미확보로 기준을 앞당겨 채택했다. SDT 산출물은 고전 포맷과 달라(아래 §13.7 참고): driver `_g.c`가 `{ "compatible", reg, ... }` 구조이고, `xparameters.h`가 `COMPATIBLE` 문자열 + `0x40NN` 인터럽트 인코딩을 쓴다. 따라서 diff 비교 대상 매크로/필드를 SDT 기준으로 맞춘다.

---

## 9. 데이터 모델

### 9.1 address_map row

| 필드 | 예시 | 설명 |
|---|---|---|
| `instance` | `axi_gpio_0` | IP instance 이름 |
| `vlnv` | `xilinx.com:ip:axi_gpio:2.0` | IP 식별자 |
| `interface` | `S_AXI` | 다중 인터페이스 구분 |
| `base_addr` | `0x41200000` | 시작 주소 |
| `high_addr` | `0x4120FFFF` | 끝 주소 |
| `size` | `0x10000` | address range |
| `mem_type` | `REGISTER` | `REGISTER` / `MEMORY` |
| `access` | `RW` | `RW` / `RO` |
| `master` | `ps7_m_axi_gp0` | 연결 AXI master/segment |

### 9.2 interrupt_map row

| 필드 | 예시 | 설명 |
|---|---|---|
| `source_instance` | `axi_gpio_0` | interrupt source IP |
| `source_pin` | `ip2intc_irpt` | interrupt output pin |
| `controller` | `ps7_scugic_0` | interrupt controller |
| `controller_port` | `IRQ_F2P[0]` | 연결 port |
| `gic_id` | `61` | 계산된 GIC interrupt ID (예시값, 검증 대상) |
| `trigger` | `RISING_EDGE` | trigger type |
| `priority` | `0xA0` | optional |

> GIC ID 계산 규칙(`IRQ_F2P[n]`→SPI 매핑, trigger)은 code에 hardcoding하지 않고 catalog/rule file로 분리한다. 표의 숫자는 illustrative이며 실제 값은 golden diff로 교차검증한다.

### 9.3 driver_candidate row

| 필드 | 예시 | 설명 |
|---|---|---|
| `instance` | `ps7_uart_1` | IP instance |
| `vlnv` | `xilinx.com:ip:processing_system7:5.5` | IP 식별자 |
| `classification` | `HAS_DRIVER` | driver 처리 분류 |
| `driver_name` | `uartps` | embeddedsw driver 이름 |
| `driver_version` | `3.x` | **MVP: catalog 값 그대로(best-effort), unknown 허용** |
| `config_struct` | `XUartPs_Config` | `_g.c` config struct |
| `support_status` | `supported` | `supported` / `partial` / `unknown` |
| `warnings` | `[]` | warning 목록 |

> `driver_version`의 정밀 resolve(IP 버전 → embeddedsw 드라이버 버전)는 M1에서 MDD/Tcl 파싱으로 다룬다. MVP에서는 catalog에 적힌 값을 채우고, 없으면 `unknown`으로 둔다(§11.2와 일치).

### 9.4 Project metadata

```json
{
  "project_name": "zynq_motor_controller",
  "target": "zynq7000",
  "board": "pynq_z2",
  "vivado_version": "2025.2",
  "vitis_version": "2025.2",
  "python_version": "3.12",
  "created_at": "2026-06-05"
}
```

### 9.5 Hardware model

```json
{
  "architecture": "zynq7000",
  "processors": [],
  "memories": [],
  "peripherals": [],
  "address_map": [],
  "interrupt_map": [],
  "driver_candidates": [],
  "warnings": []
}
```

### 9.6 BSP profile

```json
{
  "profile_name": "lightweight",
  "included_drivers": [],
  "excluded_drivers": [],
  "options": {},
  "approval_status": "approved"
}
```

---

## 10. Parser 설계 노트

이전 구현/검토에서 확인된 함정은 반드시 반영한다.

### 10.1 Architecture 판별

`<SYSTEMINFO>` 태그를 우선 신뢰한다. 파일명이나 단순 문자열 검색보다 우선.

### 10.2 HWH 선택

XSA 안에 `.hwh` 후보가 여러 개일 수 있다. `sysdef.xml`의 `Type="HW_HANDOFF"` 엔트리를 기준으로 선택한다.

### 10.3 ElementTree falsiness

자식 없는 `Element`는 Python에서 falsy가 될 수 있다.

```python
# 금지
if elem:
    ...

# 권장
if elem is not None:
    ...
```

### 10.4 Interrupt connectivity 추적 (최대 난제)

interrupt_map의 핵심은 source IP의 interrupt 출력 핀을 controller 입력까지 **net으로 추적**하는 것이다.

- `.hwh`의 `MODULES`/`PORTS`를 파싱해 **net(SIGNAME) → 연결된 포트 집합** 맵을 만든다.
- source IP의 interrupt 출력 핀(예: `ip2intc_irpt`)의 net을 따라간다.
- `xlconcat` 같은 pass-through 노드를 통과해 `processing_system7`의 `IRQ_F2P[n]`(또는 `axi_intc` 입력)까지 도달시킨다.
- `IRQ_F2P[n]` 인덱스로 GIC ID를 계산하고, 도달 실패/미연결은 warning으로 표시한다.

> 이 traversal은 본 제품에서 가장 불확실성이 큰 부분이므로, 본격 구현 전에 **선행 spike(§13.1 S0)**로 먼저 검증한다.

### 10.5 XSA 내부 구조 다양성

Vivado/Vitis 버전에 따라 내부 파일 구조·XML 태그가 다를 수 있다. 대응: sample XSA corpus 확보, parser regression test, unsupported 구조는 error가 아니라 warning, fatal error와 warning을 명확히 구분.

### 10.6 외부 의존성 최소화

MVP parser는 표준 라이브러리 중심으로 구현한다.

---

## 11. embeddedsw / Driver Catalog 전략

### 11.1 기본 전략

- 설정 파일 포맷은 **MVP에서 JSON**이다(표준 라이브러리만으로 로딩; DECISIONS D-009). YAML은 후속 검토.
- MVP는 수동 JSON catalog로 시작하고, 이후 embeddedsw의 MDD/Tcl/data 파일 파싱으로 확장한다.
- embeddedsw는 개발 단계에서 로컬 Vitis 설치 경로 참조로 충분하다. version-fixed vendoring은 사내 확장 시 재검토한다 (DECISIONS D-011/D-012).

### 11.2 driver catalog 예시

```json
{
  "drivers": {
    "axi_gpio": {
      "match": { "vlnv_contains": "axi_gpio" },
      "driver_name": "gpio",
      "driver_version": "4.x",
      "config_struct": "XGpio_Config",
      "config_file": "xgpio_g.c",
      "classification": "HAS_DRIVER"
    },
    "ps7_uart": {
      "match": { "instance_prefix": "ps7_uart" },
      "driver_name": "uartps",
      "driver_version": "3.x",
      "config_struct": "XUartPs_Config",
      "config_file": "xuartps_g.c",
      "classification": "HAS_DRIVER"
    },
    "ps7_scugic": {
      "match": { "instance_prefix": "ps7_scugic" },
      "driver_name": "scugic",
      "driver_version": "",
      "config_struct": "XScuGic_Config",
      "config_file": "xscugic_g.c",
      "classification": "HAS_DRIVER"
    }
  }
}
```

> `driver_version`은 catalog의 선택 필드다(JSON엔 주석이 없으므로 값으로만 표현). 빈 문자열 `""`이면 `unknown`으로 본다.

> `driver_version`은 catalog의 선택 필드다. 채워져 있으면 `driver_candidate.driver_version`에 그대로 반영하고, 비어 있으면 `unknown`으로 둔다. 정밀 매핑은 M1.

### 11.3 custom IP

사내 custom IP는 `custom_ip_rules.json`으로 추가한다. unknown IP는 `FALLBACK` / `META_ONLY` / `UNSUPPORTED` 중 하나로 처리하고, unsupported IP가 있어도 전체 분석을 중단하지 않고 warning으로 표시한다.

---

## 12. Golden Fixture 전략

### 12.1 목적

Vitis가 생성한 산출물을 repo에 동결한 기준 데이터. 제품은 이 기준과 자체 생성 결과를 비교해 정확도를 검증한다.

### 12.2 생성/갱신 시점

대표 XSA 선정 시, Vitis 버전 변경 시, board preset 변경 시, driver catalog 기준 변경 시, regression 기준 갱신 필요 시. **자주 바꾸지 않으며, 변경 시 반드시 이유를 기록한다.**

### 12.3 추천 폴더 구조

```text
golden/
└─ pynq_z2/
   └─ vitis_2025_2/
      ├─ metadata.json
      ├─ input/
      │  └─ design.xsa
      ├─ vitis_output/
      │  ├─ xparameters.h
      │  ├─ xparameters_ps.h
      │  ├─ xgpio_g.c
      │  ├─ xgpiops_g.c
      │  ├─ xuartps_g.c
      │  └─ xscugic_g.c
      ├─ expected/
      │  ├─ address_map.csv
      │  ├─ interrupt_map.csv
      │  └─ driver_plan.json
      └─ notes.md
```

### 12.4 metadata.json 예시

```json
{
  "board": "pynq_z2",
  "target": "zynq7000",
  "vivado_version": "2025.2",
  "vitis_version": "2025.2",
  "os": "standalone",
  "cpu": "ps7_cortexa9_0",
  "created_by": "manual_vitis_export",
  "created_at": "2026-06-05",
  "notes": "Baseline golden fixture for MVP"
}
```

---

## 13. MVP — 단일 슬라이스

v4.1까지의 MVP를 그대로 유지하되, 가장 불확실한 부분을 먼저 찍는 **선행 spike(S0)**를 앞에 둔다.

### 13.1 선행 spike — S0 (interrupt connectivity)

본격 M0 일정 산정 전에 다음만 검증한다. 이게 안 풀리면 interrupt_map 전체가 막히므로, 리스크를 가장 먼저 해소한다.

- **입력**: 대표 XSA 1개의 `.hwh`
- **할 일**: `MODULES`/`PORTS` 파싱 → net(SIGNAME) 맵 구성 → 최소 1개의 PL interrupt source를 `xlconcat` 경유로 `IRQ_F2P[n]`까지 추적 → `gic_id` 산출
- **성공 기준**: 샘플에서 적어도 한 개 interrupt path가 source → controller까지 끊김 없이 추적되고, 산출된 `gic_id`가 golden과 일치
- **실패 시**: 추적 전략(net 매칭 vs hierarchy 기반)을 재설계하거나, 초기 interrupt 범위를 PS peripheral 전용으로 더 좁힌다

### 13.2 MVP 목표

```text
대표 XSA 1개를 Vitis 없이 파싱하고,
핵심 header/config 산출물을 생성한 뒤,
동결된 Vitis golden과 diff하여
컴파일 필수 정보가 정확히 재현되는지 검증한다.
```

### 13.3 MVP 입력

- 대표 XSA 1개 (1순위 PYNQ-Z2, 대안 사내 Zynq-7000 sample board)

### 13.4 MVP 출력

`hardware.json`, `address_map.csv`, `interrupt_map.csv`, `driver_plan.json`, `xparameters.h`, `xparameters_ps.h`, 최소 driver `_g.c`, `diff_report.md`, `validation.json`. (`lscript.ld`는 M1+)

### 13.5 MVP 지원 대상 IP

- 필수: `processing_system7`, `ps7_cortexa9`, `ps7_ddr`, `ps7_scugic`, `ps7_uart`, `ps7_gpio`
- PL 후보: `axi_gpio`, `axi_timer`, `axi_bram_ctrl`

> 위 IP 전체를 모두 지원할 필요는 없다. 단, **선택한 fixture에 포함된 supported IP는 100% 처리**해야 한다.

### 13.6 MVP 지원 interrupt pattern

- success target: `PL IP → IRQ_F2P[n] → ps7_scugic`, `PS peripheral → ps7_scugic`, 단순 `xlconcat` 경유 연결
- 후속: `axi_intc` cascade, 복수 interrupt controller, 복잡한 hierarchy traversal, dynamic priority/trigger config

### 13.7 MVP 성공 기준 — macro tier

**Tier A — 컴파일 필수 macro/config (목표 100%)**
`DEVICE_ID`, `BASEADDR`, `HIGHADDR`, interrupt ID, driver config array entry, processor/DDR 기본 macro, stdout/stdin 필수 macro.
→ 생성 실패 시 **MVP 실패**로 본다.

> **SDT 포맷 주의 (D-014):** 2025.2 SDT golden에는 `DEVICE_ID`가 없다. 대신 `COMPATIBLE`(문자열) + `reg`(=`BASEADDR`)가 인스턴스 식별/컴파일 필수 역할을 한다. 따라서 Tier A의 `DEVICE_ID`는 SDT 기준에서 `COMPATIBLE`+`reg`로 대체해 판정한다. interrupt ID는 SDT `interrupts` 인코딩(`0x40NN`, `GIC_ID=32+(값&0xFF)`)으로 비교한다 (D-010).

**Tier B — 기능 설정 macro/config (목표 95%+)**
clock frequency, peripheral option, driver-specific config, interrupt trigger type, memory attribute.
→ 일부 차이 허용하되, 차이는 diff report에 명확히 설명.

**Tier C — 비핵심/버전성 macro (성공 기준 제외, 참고 diff)**
generated timestamp, tool version metadata, comment formatting, unused example macro, Vitis 버전 부가 macro.

### 13.8 주소맵/인터럽트맵 성공 기준

```text
MVP fixture에서 supported 대상으로 정의한 IP와 interrupt path에 대해 100% 일치한다.
```

unsupported IP 또는 unsupported interrupt pattern은 실패가 아니라 warning으로 분류한다.

---

## 14. Roadmap

| 단계 | 내용 |
|---|---|
| **S0** | 선행 spike: HWH net 추적으로 interrupt 1개 path 검증 (§13.1) |
| **M0** | MVP: XSA 1개, parser core, header/config 생성, golden diff |
| **M1** | driver catalog 강화 + embeddedsw MDD/Tcl 기반 `driver_version` resolve, `_g.c` 확대, `lscript.ld` 초안 |
| **M2** | Full/Lightweight profile, profile diff, 경량화 rule |
| **M3** | sample XSA corpus 확대, regression test, IP coverage 확대 |
| **M4** | Register Map Exporter, FSBL hook template, BOOT.BIN helper, BSP Size Analyzer |
| **M5** | embeddedsw 기반 build 실험, `libxil.a` 선택 컴파일 |
| **M6** | ZynqMP 확장, `psu_init`, A53/R5 대응 |
| **M7** | Vitis Unified 2025.x, SDTgen/Lopper adapter |

---

## 15. 리스크 및 대응

| 리스크 | 설명 | 대응 |
|---|---|---|
| interrupt connectivity 추적 | `xlconcat`/hierarchy 경유 시 net 추적 복잡 | **S0 선행 spike**, MVP pattern 제한, rule file, golden diff |
| XSA/HWH 구조 다양성 | Vivado 버전·project 설정에 따라 구조 상이 | corpus + regression + warning 처리 |
| driver mapping/version 누락 | IP version ↔ driver version 매핑 난이 | MVP는 JSON catalog best-effort, custom rule, FALLBACK, 정밀 resolve는 M1 |
| Vitis-free 표현 과장 | BSP 전체 대체로 오해 가능 | §1.1을 단일 기준으로 범위 명시 |
| Golden 신선도 | Vitis 버전 변경 시 기준 흔들림 | metadata 태깅, 변경 시에만 갱신 |
| 폐쇄망 의존성 | 외부 package 설치 어려움 | 표준 라이브러리 우선, wheelhouse optional |
| 생성 정확도 과신 | diff 통과 전 신뢰는 위험 | tier 기준, validation gate, 사용자 승인 |
| embeddedsw 라이선스 | vendoring 시 라이선스 확인 필요 | version-fixed + 법무/사내 정책 검토 |

---

## 16. CLI 명령 초안

```bash
# 프로젝트 생성
bspw init pynq_z2_mvp --target zynq7000 --board pynq_z2

# XSA 등록
bspw import-xsa ./input/design.xsa

# 분석
bspw analyze

# 분석 결과 확인
bspw show hardware
bspw show address-map
bspw show interrupt-map
bspw show drivers

# 헤더/config 생성
bspw gen-headers --profile full

# golden diff / validation
bspw diff --against ./golden/pynq_z2/vitis_2025_2
bspw validate

# profile 생성 및 비교
bspw profile create lightweight --from full
bspw profile diff full lightweight

# 리포트 생성
bspw report
```

---

## 17. 산출물 폴더 구조

```text
workspace/
└─ pynq_z2_mvp/
   ├─ project.json
   ├─ input/
   │  └─ design.xsa
   ├─ extracted/
   │  ├─ system.hwh
   │  ├─ sysdef.xml
   │  └─ ps7_init.c
   ├─ model/
   │  ├─ hardware.json
   │  ├─ address_map.csv
   │  ├─ interrupt_map.csv
   │  └─ driver_plan.json
   ├─ profiles/
   │  ├─ full.json
   │  └─ lightweight.json
   ├─ generated/
   │  ├─ full/
   │  │  ├─ xparameters.h
   │  │  ├─ xparameters_ps.h
   │  │  └─ *_g.c
   │  └─ lightweight/
   ├─ diff/
   │  ├─ macro_diff.csv
   │  ├─ address_diff.csv
   │  ├─ interrupt_diff.csv
   │  └─ diff_report.md
   ├─ validation/
   │  └─ validation.json
   └─ reports/
      └─ bsp_report.md
```

---

## 18. 개발 방식 메모

제품 기능에는 Claude/ChatGPT/Codex 연동을 포함하지 않는다. 단, **개발 과정**에서는 AI를 다음과 같이 활용할 수 있다: Claude(PRD 검토·리스크 리뷰·문서 구조), ChatGPT(아키텍처·parser/generator 설계 검토), Codex(코드 생성·리팩토링·테스트·diff 수정).

원칙:
- 폐쇄망 산출물·실제 XSA·사내 소스·로그를 외부 AI로 전송하지 않는다.
- 외부 AI에는 샘플화/마스킹된 구조와 일반화된 코드만 제공한다.
- AI 결과는 제안일 뿐이며 최종 결정은 사용자가 한다.

---

## 19. 최종 정의

```text
XSA-to-BSP Workbench

= XSA 직접 파싱
+ Zynq-7000 hardware model 생성
+ xparameters / driver config 생성
+ Vitis golden diff 검증
+ profile 기반 경량화
+ 폐쇄망 로컬 실행
+ 사용자 승인 기반 변경
+ regression 가능한 CLI 도구
```

초기 목표는 Vitis 전체 대체가 아니라, Vitis가 생성하는 BSP header/config 산출물을 XSA 기반으로 재현하고 golden diff로 신뢰할 수 있는 자동화 기반을 만드는 것이다(§1.1).

---

## 부록 A. (참고) AI 리뷰 요청 체크리스트 — 제품 스펙 아님

> 이 부록은 제품 요구사항이 아니라 **문서를 AI에 재검토 요청할 때의 프로세스 메모**다. 구현 핸드오프 시에는 무시해도 된다.

- **범위**: "BSP 전체 생성"으로 과장돼 보이지 않는가? Vitis-free 정의가 충분히 제한적인가? AI 연동 제외 결정이 일관적인가?
- **MVP 현실성**: 1인 개발 기준으로 충분히 작은가? sample XSA 1개로 검증 가능한가? 성공 기준이 과하거나 느슨하지 않은가?
- **기술 리스크**: parser 설계의 누락 위험? interrupt 추적 범위 현실성? driver catalog 전략 적절성? embeddedsw vendoring 전략의 폐쇄망 적합성?
- **표현**: "Vitis-free / BSP 생성 / golden oracle" 표현이 오해 없이 전달되는가? 사내 제안서로서 핵심 가치가 한눈에 보이는가?
