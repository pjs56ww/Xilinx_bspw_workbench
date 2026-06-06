"""Diff & Validation (PRD §8.5, §13.7; Task M0 T11/T12).

golden(동결된 Vitis 산출물)과 자체 생성 결과를 비교한다.
macro diff는 결과를 Tier A/B/C로 분류한다 (DECISIONS D-005):
  - Tier A: 컴파일 필수. 불일치 시 실패.
  - Tier B: 기능 설정. 95% 목표, 차이는 리포트에 설명.
  - Tier C: timestamp/주석 등. 성공 기준 제외(참고).
표준 라이브러리만 사용.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class Tier(str, Enum):
    A = "A"
    B = "B"
    C = "C"


@dataclass
class MacroDiff:
    name: str
    ours: str | None
    golden: str | None
    tier: Tier
    equal: bool


@dataclass
class ValidationResult:
    macro_diffs: list[MacroDiff] = field(default_factory=list)
    address_issues: list[str] = field(default_factory=list)
    interrupt_issues: list[str] = field(default_factory=list)
    tier_a_pass_rate: float = 0.0
    tier_b_pass_rate: float = 0.0
    passed: bool = False


def classify_macro(name: str) -> Tier:
    """매크로 이름으로 Tier를 분류 (규칙 테이블로 관리)."""
    raise NotImplementedError("Task M0 T11: tasks/M0_mvp_slice.md")


def diff_macros(ours_text: str, golden_text: str) -> list[MacroDiff]:
    """두 xparameters.h를 매크로 단위로 비교하고 Tier를 붙인다 (Task M0 T11)."""
    raise NotImplementedError("Task M0 T11: tasks/M0_mvp_slice.md")


def validate(generated_dir: Path, golden_dir: Path) -> ValidationResult:
    """생성 산출물 폴더와 golden 폴더를 비교해 ValidationResult를 만든다 (Task M0 T11)."""
    raise NotImplementedError("Task M0 T11: tasks/M0_mvp_slice.md")
