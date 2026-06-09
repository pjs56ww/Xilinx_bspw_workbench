# DECISIONS.md — 의사결정 로그 (ADR-lite)

형식: `D-NNN | 상태 | 결정 | 근거`. 상태는 `locked`(확정) / `open`(미정, 확인 필요).
새 결정이 생기면 줄을 추가하고, 기존 결정을 바꿀 때는 새 D 번호로 supersede한다.

---

## 확정 (locked)

- **D-001 | locked | BSP 생성은 Vitis-free가 메인, XSCT는 golden 생성 oracle로만 사용.**
  근거: 폐쇄망에서 PC마다 Vitis seat를 까는 부담 회피 + 재현성/CI. (PRD §1)

- **D-002 | locked | 제품에 AI/네트워크 기능을 넣지 않는다.**
  근거: 폐쇄망 반출 제약 + 핵심 가치와 무관. AI는 개발 도구로만. (PRD §18)

- **D-003 | locked | MVP core(파싱/생성/diff)는 표준 라이브러리만으로 동작.**
  근거: "외부 패키지 없이 동작" 하드 제약. (PRD §5.4, §6.2)

- **D-004 | locked | 테스트는 stdlib `unittest`. pytest 등 외부 러너 미사용.**
  근거: D-003의 직접 귀결.

- **D-005 | locked | 성공 기준은 byte 일치가 아니라 macro Tier A/B/C.**
  A(컴파일 필수)=100%, B(기능 설정)≥95%, C(timestamp/주석 등)=제외. (PRD §13.7)

- **D-006 | locked | 주소/인터럽트 성공 기준은 "0 누락"이 아니라 "fixture의 supported 대상 100% 일치".**
  근거: 미구현 IP까지 0 누락을 보장하는 건 비현실적. (PRD §13.8)

- **D-007 | locked | M0 이전에 interrupt connectivity 추적 spike(S0)를 먼저 검증.**
  근거: 가장 불확실하고 interrupt_map 전체를 막는 리스크. (PRD §13.1, §10.4)

- **D-008 | locked | `lscript.ld` 생성은 M0 제외, M1+로.**
  근거: 핵심 가설 검증에 불필요하고 메모리 영역/heap·stack 때문에 의외로 까다로움. (PRD §8.4)

- **D-012 | locked | 개발 단계에서 사내 보안/폐쇄망 대응은 후순위.**
  공개 보드(PYNQ-Z2 등) 데이터로 개발·테스트를 충분히 한 뒤, 사내 확장 시 보안을 고려한다.
  이 기간에는 외부 AI 활용·데이터 핸들링에 제약을 두지 않는다.
  단 **제품 자체가 오프라인이라는 D-002는 유지**한다(제품 설계 결정이지 개발 보안 이슈가 아님).
  사내 board 도입 시 ROLES §2의 반출 규칙을 다시 켠다.

- **D-013 | locked | 기준 타겟 보드 = PYNQ-Z2 (Zynq-7020, `xc7z020clg400-1`, 개인 보유).**
  MVP와 golden fixture는 PYNQ-Z2로 진행한다.

- **D-014 | locked | golden 기준 포맷 = Vitis 2025.2 SDT (System Device Tree). 폴더 = `golden/pynq_z2/vitis_2025_2/`.**
  근거: 2023.1 seat/용량을 확보하지 못했고 보유 환경이 2025.2다. PRD §8.7·로드맵 M7이 이미 "Vitis Unified 2025.x / SDTgen·Lopper"를 후속으로 예고했으므로 기준을 앞당겨 채택한다.
  영향(고전 2023.1 포맷 가정을 supersede):
  · driver `_g.c`가 `{ "compatible", reg, ... }` SDT 구조다 (고전의 `XPAR_*_DEVICE_ID` 인덱스 방식 아님).
  · `xparameters.h`가 `COMPATIBLE` 문자열 + `0x40NN` 인터럽트 인코딩을 쓴다.
  · PRD §13.7 Tier A의 `DEVICE_ID`는 SDT에서 `COMPATIBLE`+`reg`로 대체해 "컴파일 필수" 기준을 재해석한다.
  검증은 D-005 Tier A/B/C 그대로 유지하되, 비교 대상 매크로/필드를 SDT 산출물 기준으로 맞춘다.

- **D-015 | locked | S0 interrupt fixture는 "인터럽트가 배선된" 재-export로 채운다 (옵션 A 채택). ✅ 완료.**
  근거: 최초 export는 PS7 `IRQ_F2P` 포트만 enable되어 미연결이고 두 `axi_gpio` 모두 `C_INTERRUPT_PRESENT=0`이라 추적할 PL 인터럽트 경로가 없었다.
  완료(2026-06-06): 사용자가 `axi_gpio_1` Enable Interrupt + `ip2intc_irpt → IRQ_F2P[0]` **직결** 후 재-export.
  fixture = `golden/pynq_z2/vitis_2025_2/pynq_z2_text_v0_1.xsa`(파일명 오타 `text`→`test` 권장), `extracted/system.hwh` 재추출 완료. golden `XPAR_AXI_GPIO_1_INTERRUPT_PRESENT=0x1` 확인.
  비고: 이 디자인은 **직결**이라 S0 Step 4(xlconcat 통과)는 fixture로 검증 불가 → 단위테스트로 보강. Step 3/5는 이 fixture로 검증.

- **D-016 | locked | (S0 검토 승인) 인터럽트 ID·컨트롤러 식별 규약 — Q1/Q2.**
  근거(2025.2 SDT golden 실측): `XPAR_FABRIC_AXI_GPIO_1_INTR=29`, 모든 페리페럴 `INTERRUPT_PARENT=0xf8f01000`, scugic = `XSCUGIC_0` / compatible `"arm,cortex-a9-gic"` / reg `{0xf8f01000(GICD), 0xf8f00100(GICC)}`. 고전 `ps7_scugic_0`·`DEVICE_ID`는 golden에 없음.
  · **인터럽트 ID (Q2 — D-010 핵심 승인)**: `gic_id`는 **절대 GIC ID**(예 61)를 단일 canonical로 보관.
    - diff: `gic_id == 32 + (interrupts & 0xFF) == 32 + XPAR_FABRIC_*_INTR` 로 정규화 비교 (SPI base 32는 rule로 분리).
    - generator: 2025.2 SDT emit 시 `XPAR_FABRIC_<inst>_INTR = gic_id-32`(오프셋) + `interrupts = 0x40NN`(NN = gic_id-32)로 내보내 Tier-A byte 일치.
  · **컨트롤러 식별 (Q1 판정)**: golden은 GIC를 이름이 아니라 **interrupt-parent 주소 `0xf8f01000`**(+ compatible `"arm,cortex-a9-gic"`, 정규 인스턴스 `XSCUGIC_0`)로 식별한다.
    - `InterruptMapEntry`에 `interrupt_parent_addr: int` 추가 → **diff 매칭 키로 사용**(이름 아님). `controller`는 사람용 라벨로 두되 SDT 정규명 `XSCUGIC_0`로 맞춘다. `ps7_scugic_0`(classic)은 diff에 쓰지 않는다.
    - generator: `XSCUGIC_0`(BASEADDR `0xf8f01000`, HIGHADDR `0xf8f01fff`, COMPATIBLE `"arm,cortex-a9-gic"`) + 각 페리페럴 `INTERRUPT_PARENT 0xf8f01000`, xscugic_g.c reg 2개(`0xf8f01000`, `0xf8f00100`).
  · M0(단일 GIC): 모든 인터럽트 parent=`0xf8f01000` → 컨트롤러 per-name 매칭 불필요. Tier-A 인터럽트 비교의 본질은 ID(±32 정규화)다.

---

## 열린 결정 (open — 사용자 확인 필요)

- **D-009 | open | 설정 파일 포맷: MVP는 JSON, YAML은 보류.**
  잠정: catalog/profiles를 JSON으로 시작(zero-dep). 사내 wheelhouse에 PyYAML이 있으면 YAML 전환 검토.
  → 확인 필요: 사내 환경에서 PyYAML 확보 가능 여부.

- **D-010 | open (핵심 규약은 D-016에서 locked) | GIC ID 매핑 규칙.**
  → **locked (D-016)**: `gic_id` 절대값 보관 · diff/emit 시 ±32 정규화 · 컨트롤러는 주소 `0xf8f01000`로 식별.
  → **여전히 open**: `IRQ_F2P[1..15]`(특히 [8:15]→84–91) 실측 · trigger(LEVEL/EDGE) 인코딩 · 다단/부분범위 concat의 RIGHT offset.
  잠정: `IRQ_F2P[n]` → GIC SPI 매핑을 rule/catalog로 분리하고, 실제 숫자는 golden diff로 교차검증.
  PYNQ-Z2는 Zynq-7000 family이므로 시작 규칙은 `IRQ_F2P[7:0]→SPI 61–68`, `IRQ_F2P[15:8]→84–91`.
  **SDT 디코드 규칙(검증됨, D-014):** golden(2025.2 SDT)의 `interrupts` 값은 Zynq-7000에서 `0x40NN` 형태이며 `GIC_ID = 32 + (값 & 0xFF)`다.
  PS 페리페럴 4개로 교차검증: DEVCFG `0x4008`→40, QSPI `0x4013`→51, ps7 GPIO `0x4014`→52, GEM0 `0x4016`→54 (전부 일치).
  **PL forward 매핑 end-to-end 검증됨(2025.2 v0_1 golden, D-015):** `axi_gpio_1.ip2intc_irpt → IRQ_F2P[0]` 직결 →
  golden `interrupts=0x401d`(low byte 0x1d=29), `INTERRUPT_PARENT=0xf8f01000`(ps7_scugic). `gic_id = 32 + 29 = 61` = `IRQ_F2P[0]→GIC 61`. ✅
  **⚠️ SDT 매크로 주의:** `XPAR_FABRIC_AXI_GPIO_1_INTR = 29`는 **절대 GIC ID가 아니라 SPI 오프셋(=gic_id−32)**이다(고전 포맷은 여기 61U를 박았음).
  → S0/diff 규약: `InterruptMapEntry.gic_id`는 **절대값(61)**으로 산출하고, SDT golden 대조 시 `gic_id == 32 + XPAR_FABRIC_*_INTR == 32 + (interrupts & 0xFF)`로 변환 비교한다.
  → 아직 확인 필요: `IRQ_F2P[1..15]`(특히 [8:15]→84–91 구간)와 trigger type(LEVEL/EDGE) 인코딩. xlconcat 경유 경로는 이 디자인에 없음(직결만) — Step 4 xlconcat 통과는 단위테스트(in-memory)로 검증.
  → 핵심 규약(절대값 보관 · diff/emit ±32 정규화 · 컨트롤러 주소 식별)은 **D-016**에서 지시자 승인·확장됨.

- **D-011 | open | embeddedsw 드라이버 소스 확보 방식.**
  잠정(개발 단계): 로컬 Vitis 설치의 embeddedsw 경로를 참조하면 충분(라이선스/vendoring은 D-012로 후순위).
  사내 확장 시 version-fixed vendoring을 재검토.
  → 확인 필요: 사내 확장 시점에 라이선스 + wheelhouse/vendor 정책.
