"""구조화 산출물 출력: hardware.json, *.csv, bsp_report.md (PRD §8.2; Task M0 T7/T12).

표준 라이브러리 `json`, `csv`만 사용. 주소는 출력 시 0x.. 형식으로 포맷.
"""

from __future__ import annotations

from pathlib import Path

from bspw.core.hardware_model import HardwareModel


def write_hardware_json(model: HardwareModel, out: Path) -> None:
    """hardware.json 출력 (Task M0 T7)."""
    raise NotImplementedError("Task M0 T7: tasks/M0_mvp_slice.md")


def write_address_map_csv(model: HardwareModel, out: Path) -> None:
    """address_map.csv 출력 (Task M0 T7)."""
    raise NotImplementedError("Task M0 T7: tasks/M0_mvp_slice.md")


def write_interrupt_map_csv(model: HardwareModel, out: Path) -> None:
    """interrupt_map.csv 출력 (Task M0 T7)."""
    raise NotImplementedError("Task M0 T7: tasks/M0_mvp_slice.md")


def write_report(model: HardwareModel, out: Path) -> None:
    """bsp_report.md 생성 (Task M0 T12)."""
    raise NotImplementedError("Task M0 T12: tasks/M0_mvp_slice.md")
