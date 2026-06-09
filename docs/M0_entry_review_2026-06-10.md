# M0 진입 준비도 코드 리뷰

> 검토일: 2026-06-10  
> 기준 문서: `docs/PRD_v4_2.md`, `AGENTS.md`, `DECISIONS.md`, `tasks/S0_interrupt_connectivity_spike.md`, `tasks/M0_mvp_slice.md`  
> 검토 범위: 현재 코드, 테스트, PYNQ-Z2 Vitis 2025.2 SDT golden fixture  
> 검토 성격: 구현 변경 없이 수행한 M0 진입 게이트 리뷰

## Verdict

- **수정 후 진행**
- M0 T1은 시작할 수 있다.
- D-016 데이터 계약과 SDT 생성/diff 계약을 반영하기 전에는 T5/T11로 넘어가면 안 된다.

## Test Results

검토 전 다음 명령을 실행했다.

```powershell
python -m compileall -q bspw tests scripts
python scripts/run_tests.py
python -m bspw spike-s0 golden/pynq_z2/vitis_2025_2/extracted/system.hwh
```

현재 PowerShell 세션에는 `python` 명령이 PATH에 없어 최초 실행은 실패했다. 환경 변경이나 설치 없이 Codex 번들 Python 3.12.13으로 동일한 명령을 재실행했다.

- `compileall`: 성공
- `scripts/run_tests.py`: **18/18 PASS**, skipped 0, failed 0
- `spike-s0`: 모듈 6개, interrupt source 1개, reached 1개, warning 0개
- 추적 결과: `axi_gpio_1.ip2intc_irpt -> ps7_scugic_0.IRQ_F2P[0]`
- canonical `gic_id`: `61`
- 검토 과정에서 프로젝트 파일 수정 없음

## PRD Alignment

### 잘 맞는 부분

- 제품 런타임의 네트워크/AI/텔레메트리 배제 원칙이 유지돼 있다.
- core는 표준 라이브러리만 사용하고 테스트는 `unittest`로 실행된다.
- 실제 golden fixture가 없을 때 관련 테스트를 `skipTest`로 건너뛰는 정책이 반영돼 있다.
- S0는 실제 PL 직결 경로를 추적하고 SDT golden의 SPI offset `29`를 절대 GIC ID `61`로 정규화해 검증했다.
- `gic_id`를 절대값으로 보관한다는 D-016의 ID 규약은 현재 tracer 결과에 반영돼 있다.
- `lscript.ld`, `libxil.a`, FSBL, BOOT.BIN은 M0 구현 범위에서 제외돼 있다.

### 어긋나거나 모호한 부분

1. `tasks/M0_mvp_slice.md`는 Tier A에 여전히 `DEVICE_ID`를 명시한다.
   - D-014에서는 SDT 기준 `COMPATIBLE` + `reg`로 대체됐다.
   - T8/T11 구현 전에 태스크의 성공 기준을 SDT 기준으로 갱신해야 한다.

2. 실제 fixture의 `xsa.xml`에는 `<SYSTEMINFO>`가 없다.
   - `<SYSTEMINFO ARCH="zynq" ...>`는 `sysdef.xml`과 `.hwh`에 존재한다.
   - `xsa.json`에는 구조화된 `devices[].part.architecture` 값도 존재한다.
   - 현재 T3 및 `detect_architecture(xsa_xml)` 계약만으로는 실제 fixture를 처리할 수 없다.
   - `<SYSTEMINFO>`를 최우선으로 신뢰하되, 부재 시 사용할 구조화된 fallback 순서를 결정해야 한다.

3. 실제 `sysdef.xml`에는 `Type="HW_HANDOFF"`가 2개다.
   - `design_1.hwh`: `BD_TYPE="DEFAULT_BD"`
   - `design_1_axi_smc_0.hwh`: `BD_TYPE="SCOPED_BD"`
   - `Type="HW_HANDOFF"`만으로는 하나를 안정적으로 선택할 수 없다.
   - M0 fixture에서는 `DEFAULT_BD` 우선 규칙이 필요하다.

4. `tasks/M0_mvp_slice.md` T13은 profile 명령을 end-to-end 범위에 포함하지만 PRD 로드맵은 profile 구현을 M2로 둔다.
   - M0에서는 profile 명령을 스텁으로 유지하거나 T13 범위에서 제외하는 편이 일관적이다.

5. `README.md`는 아직 S0를 다음 작업으로 안내한다.
   - 현재 프로젝트 헌장인 `AGENTS.md`의 “M0 T1부터 시작”과 맞지 않는다.

6. `DECISIONS.md`에서 D-010은 `open` 상태지만 핵심 규약은 D-016에서 이미 승인됐다.
   - D-010의 미확인 범위와 D-016이 확정한 범위를 구분해 표시하는 편이 안전하다.

## Must Fix Before M0 T5/T11

### 1. D-016 interrupt controller 계약 반영

`bspw/core/hardware_model.py`의 `InterruptMapEntry`에는 `interrupt_parent_addr`가 없다.

필수 변경 계약:

- `interrupt_parent_addr`를 canonical 데이터에 추가
- M0 단일 GIC 값은 `0xf8f01000`
- diff 매칭은 `controller` 문자열이 아니라 parent 주소를 기준으로 수행
- `controller`는 사람용 라벨로 유지하되 SDT 정규명 `XSCUGIC_0` 사용
- classic 라벨 `ps7_scugic_0`은 M0 SDT diff 키로 사용하지 않음
- `expected/interrupt_map.csv`와 관련 테스트도 같은 계약으로 갱신

### 2. T5 범위와 현재 tracer의 차이 해소

현재 `trace_interrupts()`는 HWH module의 `SIGIS="INTERRUPT"`, `DIR="O"` 포트만 시작점으로 사용한다. 따라서 실제로 검증된 것은 PL interrupt 경로뿐이다.

M0 T5에는 다음이 별도로 필요하다.

- PL IP -> `IRQ_F2P` net 추적
- PS peripheral -> GIC interrupt metadata 추출
- 두 결과를 동일한 `InterruptMapEntry` canonical 형식으로 통합

현재 xlconcat 테스트는 output이 `IRQ_F2P[1:0]`의 bit 0부터 연결된 경우만 검증한다. concat output이 `IRQ_F2P[n:m]`에 연결되는 경우에는 concat input index와 PS7 sink의 `RIGHT` offset을 함께 계산해야 한다.

### 3. SDT identity를 표현할 데이터 부족

D-014는 인스턴스를 `COMPATIBLE` + `reg`로 식별한다. 그러나 현재 모델과 catalog에는 이를 end-to-end로 전달할 계약이 부족하다.

- `Peripheral`에는 SDT compatible과 직접적인 address identity가 없다.
- driver catalog에는 출력용 `compatible` 값이 없다.
- `DriverCandidate`만으로는 SDT config entry를 식별할 수 없다.
- validator가 이름 대신 `COMPATIBLE` + `reg`로 비교할 경로가 정의돼 있지 않다.

T6 전에 compatible과 reg를 어느 모델에서 소유할지 확정해야 한다.

### 4. Driver config generator 함수 계약 변경

현재 인터페이스:

```python
generate_driver_configs(candidates: list[DriverCandidate]) -> dict[str, str]
```

이 입력만으로는 golden의 다음 값을 생성할 수 없다.

- `compatible`
- `reg`
- `interrupts`
- `interrupt-parent`
- GPIO width, dual 여부, interrupt-present
- UART clock, modem, clocks
- GIC의 GICD/GICC 두 reg 주소

따라서 T10 전에 generator가 `HardwareModel` 또는 동등한 구조화 config 데이터를 받도록 계약을 바꿔야 한다.

### 5. Validator 결과 계약 보강

현재 `ValidationResult`에는 macro/address/interrupt 결과만 있고 driver config diff 결과가 없다.

T11 전에 다음을 정의해야 한다.

- SDT macro parsing: 문자열 `COMPATIBLE`, 숫자, suffix 처리
- interrupt semantic normalization:
  - canonical `gic_id`
  - `XPAR_FABRIC_*_INTR = gic_id - 32`
  - `interrupts = 0x4000 | (gic_id - 32)`
- parent controller 주소 비교
- driver config 구조 비교 결과
- `interrupt_diff.csv`, driver config diff, `validation.json`으로 이어질 구조화된 결과

## Can Defer

- 실제 XSA의 xlconcat 경로 확보와 end-to-end 검증
- `IRQ_F2P[1..15]`, 특히 `[8..15]` 매핑 실측
- edge trigger 인코딩 실측
- `axi_intc` cascade
- 복수 interrupt controller
- 다단 concat과 복잡한 hierarchy traversal
- 추가 보드/XSA corpus
- embeddedsw MDD/Tcl 기반 driver version 정밀 resolve
- README와 D-015의 오래된 파일 경로 등 비차단 문서 정리

현재 테스트는 golden fixture가 없으면 정상적으로 skip된다. 다만 18개 중 10개가 golden HWH에 의존하므로, M0의 각 T에서는 작은 synthetic archive/XML을 이용한 순수 단위 테스트와 실제 golden 통합 테스트를 분리하는 것이 좋다.

## M0 T1 Readiness

### xsa_reader.extract() 구현 전 확인할 점

M0 T1은 다른 파서와 독립적이므로 다음 구현 작업으로 적합하다. 다만 `ExtractedXsa`는 “내부 파일 인벤토리”라는 태스크 목표에 비해 정보가 부족하다.

현재 필드:

- root
- 단일 sysdef XML
- 단일 XSA XML
- 복수 HWH 후보
- 단일 ps7_init.c/h
- 단일 bitstream

검토 필요:

- archive의 전체 relative member 목록 보관 여부
- 주요 파일이 여러 개일 때 후보 목록 또는 ambiguity warning 제공
- unsupported 구조와 선택 모호성을 이후 `HardwareModel.warnings`로 전달하는 방법
- `xsa.xml`과 legacy `*.xsa.xml`을 모두 탐색하는 규칙
- archive 외부의 기존 파일을 inventory에 포함하지 않는 규칙

실제 fixture archive에는 14개 엔트리가 있으며 모두 root에 있다. 위험한 절대경로, `..`, 역슬래시 경로, 대소문자 중복은 발견되지 않았다.

### Zip 보안

Zip-slip/path traversal 방지는 필요하다. XSA가 일반 ZIP이며 사용자가 지정한 경로에 파일을 쓰기 때문이다.

최소 검증:

- 절대경로 거부
- drive 경로와 UNC 경로 거부
- `/` 또는 `\`로 시작하는 경로 거부
- 경로 component의 `..` 거부
- 역슬래시를 Windows separator로 고려
- resolve한 출력 경로가 반드시 destination 아래인지 확인
- Windows case-insensitive 이름 충돌 거부
- 파일/디렉터리 충돌 거부

destination 처리도 결정해야 한다.

- 비어 있지 않은 destination이면 실패
- 또는 이번 ZIP에서 추출한 엔트리만 inventory에 포함

기존 destination 전체를 `rglob()`해 inventory를 만들면 이전 실행의 stale 파일을 잘못 선택할 수 있다.

### Windows Path

- API와 반환값은 `pathlib.Path`를 유지한다.
- drive 문자, 공백, 긴 경로를 문자열 split 없이 처리한다.
- archive member 경로와 host filesystem 경로를 구분한다.
- 확장자 비교는 Windows 호환을 위해 case-insensitive하게 수행한다.
- 동일 basename의 중첩 파일이 있을 수 있으므로 basename만으로 후보를 덮어쓰지 않는다.

### Inventory Schema

T1 단계에서는 최소한 다음 구분이 필요하다.

- 전체 archive member relative paths
- `sysdef.xml` 후보
- `xsa.xml` / `*.xsa.xml` 후보
- `.hwh` 후보
- `ps7_init.c` 후보
- `ps7_init.h` 후보
- bitstream 후보
- warnings 또는 diagnostics

선택은 T1에서 하지 않고 T2/T3에 넘기는 것이 태스크 경계에 맞다.

## Recommended Next Task

다음 구현 작업은 **M0 T1: 안전한 XSA 해제와 결정적인 파일 inventory 생성** 하나로 제한한다.

권장 완료 조건:

1. 정상 PYNQ-Z2 XSA에서 14개 archive member를 안전하게 해제한다.
2. `sysdef.xml`, `xsa.xml`, HWH 2개, `ps7_init.c/h`, bitstream을 정확히 inventory한다.
3. 공백이 포함된 Windows destination에서 동작한다.
4. `../`, 절대/drive/UNC, 역슬래시 traversal, 대소문자 충돌 ZIP을 거부한다.
5. destination stale 파일이 inventory를 오염시키지 않는다.
6. fixture가 없을 때 golden 통합 테스트는 skip한다.
7. 보안·inventory 단위 테스트는 synthetic ZIP으로 항상 실행한다.
8. 각 Step 후 `python scripts/run_tests.py` 결과를 PASS count로 보고한다.

## Do Not Implement Yet

- M0 T2 이후 parser 작업
- M0 T5 interrupt 일반화
- header/config generator
- golden diff/validator
- profile 기능
- `lscript.ld`
- `libxil.a`
- FSBL
- BOOT.BIN
- SDTgen/Lopper adapter
- 외부 패키지 및 pytest
- 제품 네트워크, AI, API, 텔레메트리 기능
