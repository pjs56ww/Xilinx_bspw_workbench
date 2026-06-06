"""헤더/driver config 생성 (PRD §8.4; Task M0 T8/T9/T10).

목표는 Vitis 산출물을 문자 단위로 복제하는 게 아니라, 컴파일·driver config에 필요한
핵심 macro/config(Tier A/B)를 재현하는 것이다 (DECISIONS D-005).
표준 라이브러리만 사용. 출력은 항상 UTF-8.
"""

from __future__ import annotations

from bspw.core.hardware_model import DriverCandidate, HardwareModel


def generate_xparameters(model: HardwareModel) -> str:
    """xparameters.h 텍스트 생성 (Tier A 우선: DEVICE_ID/BASEADDR/HIGHADDR/interrupt ID 등)."""
    raise NotImplementedError("Task M0 T8: tasks/M0_mvp_slice.md")


def generate_xparameters_ps(model: HardwareModel) -> str:
    """xparameters_ps.h 텍스트 생성 (Task M0 T9)."""
    raise NotImplementedError("Task M0 T9: tasks/M0_mvp_slice.md")


def generate_driver_configs(candidates: list[DriverCandidate]) -> dict[str, str]:
    """driver `_g.c` 파일들 생성. 반환: {파일명: 내용} (Task M0 T10).

    MVP 대상: xgpio_g.c / xuartps_g.c / xgpiops_g.c / xscugic_g.c.
    """
    raise NotImplementedError("Task M0 T10: tasks/M0_mvp_slice.md")
