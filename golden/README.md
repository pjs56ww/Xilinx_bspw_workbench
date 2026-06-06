# golden/ — Vitis Golden Fixture

여기에는 **Vitis가 생성한 기준 산출물**을 동결해 둔다. 제품은 이 기준과 자체 생성 결과를 diff로 비교한다 (PRD §12).

> ⚠️ 이 폴더의 데이터는 **사용자가 Vitis PC에서 직접 생성**한다. 코드로 합성/위조하지 않는다.
> fixture가 없으면 관련 테스트는 자동 `skipTest`로 건너뛴다 (정상).

## 폴더 구조 (보드/버전별)

```
golden/<board>/<vitis_version>/
├─ metadata.json        # 보드/버전/생성 정보 (템플릿 제공)
├─ notes.md             # 생성 절차 메모
├─ input/
│  └─ design.xsa        # 이 fixture의 입력 XSA
├─ extracted/
│  └─ system.hwh        # XSA에서 푼 .hwh (S0 입력)
├─ vitis_output/        # Vitis가 만든 산출물 (정답지)
│  ├─ xparameters.h
│  ├─ xparameters_ps.h
│  └─ *_g.c
└─ expected/            # (선택) 사람이 정리한 기대 표
   ├─ address_map.csv
   ├─ interrupt_map.csv
   └─ driver_plan.json
```

## 채우는 절차 (Vitis PC에서 1회)

1. 대표 XSA(우선 PYNQ-Z2)를 `input/design.xsa`에 둔다.
2. XSA를 풀어 `.hwh`를 `extracted/system.hwh`로 복사한다.
3. Vitis/XSCT로 standalone BSP를 한 번 생성하고, 산출된 `xparameters.h` / `xparameters_ps.h` / `*_g.c`를 `vitis_output/`에 복사한다.
4. `metadata.json`을 실제 버전 정보로 채운다.
5. (선택) interrupt ID·주소 등을 `expected/`에 정리해 두면 S0/M0 검증이 쉬워진다.

## 폐쇄망 주의

- **PYNQ-Z2 등 공개 보드**의 XSA/산출물은 외부 AI 의뢰용 샘플로 써도 된다.
- **사내 설계 기반 fixture**는 외부 AI로 반출하지 않는다 (ROLES.md §2). 그런 fixture로 하는 작업은 로컬에서 처리한다.
