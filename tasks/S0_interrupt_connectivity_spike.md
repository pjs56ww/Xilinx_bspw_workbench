# Task S0 — Interrupt Connectivity 추적 Spike

> 상태: **✅ 완료 (2026-06-06) — 18/18 PASS**  ·  담당: Claude Code  ·  관련: PRD §10.4, §13.1, DECISIONS D-007/D-010/D-014/D-015
>
> 결과 요약은 아래 §9. golden 포맷은 **Vitis 2025.2 SDT** (D-014), fixture는 `axi_gpio_1 → IRQ_F2P[0]` 직결 배선(D-015).

## 0. 왜 이걸 먼저 하나

interrupt_map 산출의 핵심은 source IP의 인터럽트 출력 핀을 controller까지 **net으로 추적**하는 것이다.
이게 안 풀리면 M0의 interrupt_map 전체가 막힌다. 그래서 M0 본 구현 전에 **가장 위험한 가정 하나만** 먼저 검증한다.

## 1. 목표 (한 문장)

대표 XSA 1개의 `.hwh`에서, **최소 1개의 PL 인터럽트 경로**를
`source IP → (xlconcat 경유) → processing_system7 IRQ_F2P[n] → ps7_scugic` 로 끊김 없이 추적하고,
해당 `IRQ_F2P[n]` 인덱스로 `gic_id`를 산출한다.

## 2. 입력

- `golden/pynq_z2/vitis_2025_2/extracted/system.hwh` (사용자가 채움; D-014/D-015)
- fixture가 없거나 인터럽트 미배선이면 테스트는 자동 skip 되어야 한다. (절대 합성하지 말 것)

## 3. 구현 위치

- `bspw/core/hwh_parser.py` — `parse_modules()`, `build_net_map()`
- `bspw/core/interrupt_tracer.py` — `trace_interrupts()`, `resolve_gic_id()`
- 데이터 타입은 `bspw/core/hardware_model.py`의 `InterruptMapEntry` 사용

## 4. 알고리즘 (지침)

1. `.hwh`는 XML이다. `xml.etree.ElementTree`로 파싱한다. (`if elem is not None:` 규칙 준수)
2. `MODULES/MODULE`를 순회해 각 모듈의 `INSTANCE`, `MODTYPE`(또는 vlnv), `PORTS/PORT`를 수집한다.
3. **net map 구성**: 포트마다 net 이름(`SIGNAME` 등 연결 신호명)을 키로, 그 net에 연결된 `(instance, port, dir)` 목록을 값으로 모은다.
4. **추적**: source IP의 인터럽트 출력 포트(예: `ip2intc_irpt`)에서 시작해, 같은 net을 공유하는 다른 포트로 이동한다.
   - `xlconcat`을 만나면 입력 핀 → 출력 핀으로 통과시키고, 출력이 어느 `IRQ_F2P` 비트에 들어가는지 인덱스를 추적한다.
   - `processing_system7`의 `IRQ_F2P[n]`에 도달하면 종료. 도달 실패는 warning.
5. **gic_id 산출**: `resolve_gic_id(f2p_index)` — `IRQ_F2P[n]` → GIC SPI 매핑 규칙으로 계산.
   매핑 숫자는 코드에 하드코딩하지 말고 함수/상수로 분리하고, 값은 golden과 대조해 검증한다. (D-010)
   - forward 규칙(잠정): `IRQ_F2P[7:0]→GIC 61–68`, `IRQ_F2P[15:8]→84–91`.
   - golden(2025.2 SDT) 측 디코드 규칙(검증됨, D-010/D-014): `interrupts = 0x40NN`, `GIC_ID = 32 + (값 & 0xFF)`. 산출값을 이 디코드와 대조한다.

## 5. CLI

```bash
python -m bspw spike-s0 golden/pynq_z2/vitis_2025_2/extracted/system.hwh
```
- 추적된 경로(들)를 사람이 읽을 수 있게 출력하고, `InterruptMapEntry` 목록을 JSON으로도 찍는다.

## 6. 완료 조건 (Definition of Done)

- `tests/test_s0_interrupt_trace.py`가 fixture가 있을 때 **PASS** (없으면 skip).
- 최소 1개 경로가 `source → ps7_scugic`까지 추적되고 `gic_id`가 산출된다.
- 산출된 `gic_id`/`trigger`가 golden의 `expected/interrupt_map.csv`(있으면) 또는 Vitis `xparameters.h`의 해당 인터럽트 ID와 일치한다.
- net map / 추적이 실패한 경우 fatal 없이 warning으로 처리된다.

## 7. 범위 밖 (S0에서 하지 말 것)

- `axi_intc` cascade, 복수 controller, 복잡한 hierarchy traversal → 후속.
- 주소맵/드라이버/헤더 생성 → M0.
- 모든 IP에 대한 일반화 → S0는 "한 경로라도 된다"의 증명이다.

## 8. 단계 (PASS 카운트로 보고)

- **Step 1**: `.hwh` 파싱 + `parse_modules()` — 모듈/포트 수집. 테스트: 모듈 수 > 0, scugic/ps7 존재 확인.
- **Step 2**: `build_net_map()` — net→포트 맵. 테스트: 특정 net에 2개 이상 포트 연결 확인.
- **Step 3**: `trace_interrupts()` 단순 직결(concat 없는) 경로 1개 추적.
- **Step 4**: `xlconcat` 경유 경로 추적 + `resolve_gic_id()`.
- **Step 5**: golden 대조 검증 + warning 처리.

각 Step 후 `python scripts/run_tests.py` 실행하고 `Step N: X/Y PASS`로 보고. green 아니면 다음 Step 금지.
S0 완료 후 멈추고 검토 요청.

## 9. 결과 (2026-06-06, ✅ 완료)

fixture: `golden/pynq_z2/vitis_2025_2/` (v0_1, `axi_gpio_1.ip2intc_irpt → IRQ_F2P[0]` 직결).

| Step | 내용 | 결과 |
|---|---|---|
| 1 | `parse_modules()` 모듈/포트 수집 | 8/9 PASS (skip=DoD 대기) |
| 2 | `build_net_map()` net→포트 | 10/11 PASS (skip=DoD 대기) |
| 3 | 직결 추적 + `resolve_gic_id()`¹ | 13/13 PASS |
| 4 | `xlconcat` 통과 (in-memory 단위테스트²) | 14/14 PASS |
| 5 | golden 대조 + warning + `run_spike()` | **18/18 PASS** |

- **추적 결과**: `axi_gpio_1.ip2intc_irpt → ps7_scugic_0.IRQ_F2P[0]`, **gic_id=61**, trigger=`LEVEL_HIGH`.
- **golden 일치**: `XPAR_FABRIC_AXI_GPIO_1_INTR=29` → `gic_id = 32+29 = 61`; `XPAR_AXI_GPIO_1_INTERRUPTS=0x401d`; `expected/interrupt_map.csv`와도 일치 (D-006/D-010).
- ¹ `resolve_gic_id()`는 직결 경로 결과 완성에 필요해 Step 3에서 함께 구현(Task 라벨상 Step 4). Step 4는 xlconcat 통과에 집중.
- ² 이 fixture는 직결이라 xlconcat이 없음 → concat 통과는 손으로 만든 Module/Port 단위테스트로 검증(golden 합성 아님).
- **관찰**: 이 `.hwh`에 `ps7_scugic`은 별도 MODULE이 아님(GIC는 PS7 내부). controller는 `processing_system7_0` 도달 시 논리명 `ps7_scugic_0`로 매핑.

### M0로 넘길 후속 (S0 범위 밖)
- `axi_intc` cascade, 복수 controller, 다단 concat, hierarchy traversal.
- IRQ_F2P[1..15] 실측(특히 [8:15]→84–91)과 trigger(EDGE) 인코딩은 해당 디자인 golden 확보 시 교차검증.
