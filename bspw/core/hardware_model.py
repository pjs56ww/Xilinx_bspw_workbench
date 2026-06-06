"""Hardware model data contracts (PRD §9).

이 모듈은 파서 ↔ 생성기 ↔ diff 사이의 **단일 진실원본(single source of truth)**이다.
새 필드가 필요하면 반드시 여기 먼저 추가하고 DECISIONS.md에 기록한다.

표준 라이브러리만 사용한다 (DECISIONS D-003).
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Optional


class Classification(str, Enum):
    """드라이버 후보 분류 (PRD §3.1)."""
    SKIP = "SKIP"
    META_ONLY = "META_ONLY"
    HAS_DRIVER = "HAS_DRIVER"
    EMBEDDEDSW = "EMBEDDEDSW"
    FALLBACK = "FALLBACK"
    UNSUPPORTED = "UNSUPPORTED"


class MemType(str, Enum):
    REGISTER = "REGISTER"
    MEMORY = "MEMORY"


class Access(str, Enum):
    RW = "RW"
    RO = "RO"


class SupportStatus(str, Enum):
    SUPPORTED = "supported"
    PARTIAL = "partial"
    UNKNOWN = "unknown"


@dataclass
class AddressMapEntry:
    """PRD §9.1."""
    instance: str
    vlnv: str = ""
    interface: str = ""
    base_addr: int = 0          # 정수로 보관, 출력 시 0x.. 포맷
    high_addr: int = 0
    size: int = 0
    mem_type: MemType = MemType.REGISTER
    access: Access = Access.RW
    master: str = ""


@dataclass
class InterruptMapEntry:
    """PRD §9.2. gic_id는 규칙으로 산출하며 golden과 교차검증한다 (D-010)."""
    source_instance: str
    source_pin: str = ""
    controller: str = ""
    controller_port: str = ""    # 예: "IRQ_F2P[0]"
    gic_id: Optional[int] = None
    trigger: str = ""            # 예: "RISING_EDGE" / "HIGH_LEVEL"
    priority: Optional[int] = None


@dataclass
class DriverCandidate:
    """PRD §9.3. driver_version은 MVP에서 best-effort (D-009/§11.2)."""
    instance: str
    vlnv: str = ""
    classification: Classification = Classification.FALLBACK
    driver_name: Optional[str] = None
    driver_version: Optional[str] = None   # 없으면 None (unknown)
    config_struct: Optional[str] = None
    config_file: Optional[str] = None
    support_status: SupportStatus = SupportStatus.UNKNOWN
    warnings: list[str] = field(default_factory=list)


@dataclass
class Processor:
    instance: str
    cpu_type: str = ""           # 예: ps7_cortexa9


@dataclass
class Memory:
    instance: str
    base_addr: int = 0
    size: int = 0
    mem_type: str = ""           # 예: DDR / OCM


@dataclass
class Peripheral:
    instance: str
    vlnv: str = ""
    is_pl: bool = False          # PL AXI IP 여부 (False면 PS peripheral)


@dataclass
class HardwareModel:
    """전체 하드웨어 모델 (PRD §9.5). 분석 결과의 컨테이너.

    unsupported/의심 항목은 fatal로 던지지 말고 `warnings`에 누적한다 (CLAUDE.md §3).
    """
    architecture: str = "zynq7000"
    processors: list[Processor] = field(default_factory=list)
    memories: list[Memory] = field(default_factory=list)
    peripherals: list[Peripheral] = field(default_factory=list)
    address_map: list[AddressMapEntry] = field(default_factory=list)
    interrupt_map: list[InterruptMapEntry] = field(default_factory=list)
    driver_candidates: list[DriverCandidate] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    def to_dict(self) -> dict[str, Any]:
        """JSON 직렬화용 dict. Enum은 값으로, hex 주소는 그대로 정수로 둔다."""
        return asdict(self)
