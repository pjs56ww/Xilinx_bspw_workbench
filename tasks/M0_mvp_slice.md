# Task M0 — MVP 단일 슬라이스 (작업 분해)

> 상태: **S0 통과 후 시작**  ·  담당: Claude Code  ·  관련: PRD §13, DECISIONS D-005/D-006

## 목표

대표 XSA 1개(PYNQ-Z2)를 Vitis 없이 파싱 → 핵심 header/config 생성 → golden과 diff하여
**컴파일 필수 정보(Tier A)가 100% 재현**되는지 검증한다.

## 산출물 (PRD §13.4)

`hardware.json`, `address_map.csv`, `interrupt_map.csv`, `driver_plan.json`,
`xparameters.h`, `xparameters_ps.h`, 최소 driver `_g.c`, `diff_report.md`, `validation.json`.
(`lscript.ld`는 M0 제외 — D-008)

## 작업 순서 (각 항목은 도달 시 지시자가 개별 지시서로 확장)

| ID | 작업 | 의존 | 핵심 모듈 |
|----|------|------|-----------|
| T1 | XSA 압축 해제 + 내부 파일 인벤토리 (sysdef/xsa.xml/hwh/ps7_init/bitstream 위치) | — | `core/xsa_reader.py` |
| T2 | `sysdef.xml`에서 `Type="HW_HANDOFF"` 기준 `.hwh` 선택 | T1 | `core/sysdef_parser.py` |
| T3 | `*.xsa.xml`의 `<SYSTEMINFO>`로 architecture 판별 | T1 | `core/sysdef_parser.py` |
| T4 | `.hwh`에서 AXI 주소맵 추출 (`AddressMapEntry`) | T2 | `core/hwh_parser.py` |
| T5 | interrupt_map 추출 (**S0 결과 일반화**) | S0,T2 | `core/interrupt_tracer.py` |
| T6 | driver 후보 분류/매핑 (catalog JSON 기반) | T4 | `catalog/driver_catalog.py` |
| T7 | `hardware.json` + `address_map.csv` + `interrupt_map.csv` + `driver_plan.json` 출력 | T4,T5,T6 | `generators/report.py` |
| T8 | `xparameters.h` 생성 (Tier A 우선) | T7 | `generators/headers.py` |
| T9 | `xparameters_ps.h` 생성 | T7 | `generators/headers.py` |
| T10 | driver `_g.c` config 생성 (gpio/uartps/gpiops/scugic) | T6 | `generators/headers.py` |
| T11 | golden diff: macro/address/interrupt/config + Tier 분류 | T8,T9,T10 | `diff/validator.py` |
| T12 | `diff_report.md` + `validation.json` 출력 | T11 | `diff/validator.py`, `generators/report.py` |
| T13 | CLI end-to-end 연결 (`init`→`import-xsa`→`analyze`→`gen-headers`→`diff`→`validate`→`report`) | T1..T12 | `cli.py`, `workspace` |

## MVP 지원 범위 (PRD §13.5/§13.6)

- IP 필수: `processing_system7`, `ps7_cortexa9`, `ps7_ddr`, `ps7_scugic`, `ps7_uart`, `ps7_gpio`
- PL 후보: `axi_gpio`, `axi_timer`, `axi_bram_ctrl`
- interrupt: `IRQ_F2P→scugic`, `PS peripheral→scugic`, 단순 `xlconcat` 경유만.
- fixture에 포함된 supported IP/interrupt는 **100%** 처리. 그 외는 warning.

## 성공 기준 (PRD §13.7/§13.8)

- **Tier A 매크로 100%** (인스턴스 식별자, BASEADDR, HIGHADDR, interrupt ID, driver config entry, processor/DDR, stdin/stdout). 실패 시 M0 실패.
  - **SDT 주의 (D-014/D-016)**: 2025.2 SDT golden엔 `DEVICE_ID`가 없다 → 인스턴스 식별은 `COMPATIBLE`+`reg`. interrupt ID는 절대 `gic_id`를 `XPAR_FABRIC_*_INTR = gic_id-32` / `interrupts = 0x40NN`로 정규화해 비교한다.
- Tier B ≥ 95%, 차이는 `diff_report.md`에 설명.
- Tier C는 참고 diff로만.
- supported 주소/인터럽트 100% 일치.

## 리듬

각 T를 단계로 쪼개 PASS 카운트로 보고. T 경계에서 검토. CLAUDE.md §5 준수.
