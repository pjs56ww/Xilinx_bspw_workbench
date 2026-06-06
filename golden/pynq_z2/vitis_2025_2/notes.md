# PYNQ-Z2 / Vitis 2025.2 (SDT) golden fixture — notes

생성 절차와 특이사항을 기록한다. 포맷 결정은 DECISIONS D-014 (2025.2 SDT 채택), 인터럽트 배선은 D-015.

## 체크리스트

- [x] 소스 XSA 배치 — `input/pynq_z2_test_v0_1.xsa` (오타 `text`→`test` 정정, input/으로 이동)
- [x] `extracted/system.hwh` 재추출 (DEFAULT_BD HW_HANDOFF = `design_1.hwh`; S0 입력)
- [x] `extracted/sysdef.xml` (HW_HANDOFF 선택 테스트용)
- [x] Vitis 플랫폼 export (SDT BSP 포함)
- [x] `metadata.json` 버전 갱신 (2025.2)
- [x] **인터럽트 배선 재-export 완료** (D-015): `axi_gpio_1.ip2intc_irpt → IRQ_F2P[0]` 직결
- [x] `metadata.json`의 `created_at` 갱신 (2026-06-06)
- [x] golden 트림 적용 — flat `vitis_output/` (51MB → 1.9MB)
- [x] `expected/interrupt_map.csv` 작성 (검증값)

## 특이사항 / 관찰 (v0_1, 2026-06-06 분석)

- **architecture**: `sysdef.xml`/`xsa.xml` 모두 `zynq` (Zynq-7000), PART `xc7z020clg400-1`. 정상.
- **HW_HANDOFF 2개**: `design_1.hwh`(DEFAULT_BD) ← 선택, `design_1_axi_smc_0.hwh`(SCOPED_BD). `system.hwh`는 전자에서 복사.
- **모듈 6개**: axi_gpio_0, axi_gpio_1, axi_smc(smartconnect), led_pattern_gen_v1_0_0(user IP), processing_system7_0, rst_ps7_0_100M.
- **PL 인터럽트 1개 배선됨 (S0 대상)** ✅:
  - `axi_gpio_1.ip2intc_irpt`(DIR=O, SIGIS=INTERRUPT, SENSITIVITY=LEVEL_HIGH) — SIGNAME `axi_gpio_1_ip2intc_irpt`.
  - `processing_system7_0.IRQ_F2P[0]`(DIR=I) — **동일 SIGNAME** `axi_gpio_1_ip2intc_irpt` → 같은 net = **직결**(xlconcat 없음).
  - `axi_gpio_0`은 여전히 `C_INTERRUPT_PRESENT=0`(미연결). user IP/`xlconcat`/`axi_intc` 없음.
- **golden 교차검증** (모두 일치):
  - `xgpio_g.c` axi_gpio_1: `interrupt-present=0x1`, `interrupts=0x401d`, `interrupt-parent=0xf8f01000`(=ps7_scugic reg).
  - `xparameters.h`: `XPAR_AXI_GPIO_1_INTERRUPTS 0x401d`, `XPAR_FABRIC_AXI_GPIO_1_INTR 29`, `INTERRUPT_PARENT 0xf8f01000`.
  - **gic_id = 32 + (0x401d & 0xff) = 32 + 29 = 61** = `IRQ_F2P[0] → GIC 61`. (D-010)
  - ⚠️ `XPAR_FABRIC_*_INTR = 29`는 절대 GIC ID가 아니라 **SPI 오프셋(= gic_id − 32)**. diff 시 `gic_id = 32 + FABRIC_INTR` 변환 필요.
- **.hwh 실측 스키마** (파서 작성 기준):
  - root `<EDKSYSTEM EDWVERSION="1.2" VIVADOVERSION="2025.2">` → `SYSTEMINFO / EXTERNALPORTS / EXTERNALINTERFACES / MODULES`.
  - `<MODULE INSTANCE MODTYPE HWVERSION VLNV>` → `DOCUMENTS / ADDRESSBLOCKS / PARAMETERS / PORTS / BUSINTERFACES`.
  - `<PORT NAME DIR(I|O|IO) SIGIS(clk|rst|undef|INTERRUPT) SIGNAME LEFT RIGHT SENSITIVITY POLARITY CLKFREQUENCY>`.
  - net 추적 키 = `SIGNAME` (같은 SIGNAME = 같은 net). 인터럽트 포트는 `SIGIS="INTERRUPT"`, `SENSITIVITY`(예: LEVEL_HIGH).
- **golden은 SDT 포맷**: `XPAR_*_COMPATIBLE`(문자열) + `BASEADDR/HIGHADDR`, `DEVICE_ID` 없음. driver `_g.c`는 `{ "compatible", reg, ... }` 구조.

## S0 검증값 (expected/interrupt_map.csv 후보)

```
source_instance,source_pin,controller,controller_port,gic_id,trigger
axi_gpio_1,ip2intc_irpt,ps7_scugic_0,IRQ_F2P[0],61,LEVEL_HIGH
```
- `gic_id`는 절대 GIC ID(61). SDT golden 대조: `61 == 32 + XPAR_FABRIC_AXI_GPIO_1_INTR(29) == 32 + (XPAR_AXI_GPIO_1_INTERRUPTS(0x401d) & 0xff)`.

## golden 최소 구조 (권장; PRD §12.3) — "필요한 것만"

전체 Vitis 플랫폼 export(49MB)는 대부분 우리가 diff하지 않는 스캐폴딩이다. diff 대상은 **컴파일 필수 헤더 + driver `_g.c` config 테이블**뿐(~32KB).

```text
golden/pynq_z2/vitis_2025_2/
├─ metadata.json
├─ notes.md
├─ input/
│  └─ pynq_z2_test_v0_1.xsa       # 소스 XSA (bspw 입력). 1.6MB.
├─ extracted/
│  ├─ system.hwh                  # DEFAULT_BD handoff (파서/S0 입력)
│  └─ sysdef.xml                  # HW_HANDOFF 선택 테스트
├─ vitis_output/                  # diff 대상만, 평탄화 (~32KB)
│  ├─ xparameters.h
│  ├─ xparameters_ps.h            # cortexa9용
│  ├─ bspconfig.h
│  └─ <driver>_g.c × N            # xgpio_g.c, xscugic_g.c, xgpiops_g.c, xuartps_g.c, ... (전부, 각 <1KB)
└─ expected/                      # (선택) 사람이 정리한 기대표
   └─ interrupt_map.csv
```

**KEEP** (Vitis 플랫폼 export에서 골라 평탄화):
- `.../bsp/include/xparameters.h`, `bspconfig.h`
- `.../bsp/libsrc/standalone/src/arm/cortexa9/xparameters_ps.h`
- `.../bsp/libsrc/*/src/*_g.c` 전부 (단 `microblaze_*` 제외 — 우리 타겟은 cortexa9)

**DROP** (재생성 가능, repo에 두지 않음):
- `pynq_z2_platform/hw/`, `export/`, `sdt/`(dt-bindings 헤더), `zynq_fsbl/`(FSBL BSP), `resources/`, 중복 XSA
- `bsp/libsrc/**`의 드라이버 소스(`.c/.h`) 일체 — `_g.c` config만 남김

> 재생성 시 반복 절차: 플랫폼 빌드 → 위 KEEP 목록만 `vitis_output/`로 복사 → 나머지 삭제. provenance(원본 경로)는 이 문서로 갈음.

## 폐쇄망 주의

- PYNQ-Z2는 공개 보드라 이 데이터는 외부 AI 의뢰에 제약 없음 (ROLES §2, D-012). 제품 자체는 오프라인 유지(D-002).
