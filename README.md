# bspw — XSA-to-BSP Workbench

XSA를 직접 파싱해 Zynq-7000 standalone BSP의 `xparameters` 계열 헤더와 driver config를
**Vitis 런타임 의존 없이** 생성하고, 동결된 Vitis 산출물(golden)과 diff로 검증하는 폐쇄망용 CLI 도구.

전체 요구사항: [`docs/PRD_v4_2.md`](docs/PRD_v4_2.md)

## 빠른 시작

설치 없이 리포 루트에서 바로 실행한다 (Python 3.12, Windows/리눅스 공통).

```bash
python -m bspw version
python -m bspw --help
python scripts/run_tests.py
```

## 구조

```
bspw/            # 패키지 (core 파싱 / catalog / generators / diff)
  core/          # xsa_reader, sysdef_parser, hwh_parser, interrupt_tracer, hardware_model
  catalog/       # driver catalog (JSON) + 로더
  generators/    # xparameters / driver config / report 생성
  diff/          # golden 대비 validator (Tier A/B/C)
profiles/        # BSP profile (full / lightweight / bootloader_only) — JSON
golden/          # Vitis golden fixture (사용자가 Vitis PC에서 채움)
tasks/           # 작업 지시서 (S0, M0...)
docs/            # PRD
scripts/         # run_tests.py
tests/           # unittest
```

## 협업 / 규칙

- 작업 규칙: [`CLAUDE.md`](CLAUDE.md)
- 역할 분담: [`ROLES.md`](ROLES.md)
- 의사결정: [`DECISIONS.md`](DECISIONS.md)

## 현재 상태

**S0 완료 ✅** (interrupt connectivity spike, 18/18 PASS). 현재 마일스톤 **M0** —
다음 작업은 [`tasks/M0_mvp_slice.md`](tasks/M0_mvp_slice.md)의 **T1**(XSA 해제/인벤토리).
나머지 M0 모듈은 의도된 스텁(`NotImplementedError`)이며, 지시서 순서대로 채워나간다.
golden은 Vitis 2025.2 SDT 포맷이다 (DECISIONS D-014/D-016).

## 폐쇄망 주의

- 제품은 외부 네트워크를 쓰지 않는다.
- `golden/`의 실제 Vitis 산출물·사내 XSA는 합성하지 않으며, 외부 AI로 전송하지 않는다. (ROLES.md §2)
