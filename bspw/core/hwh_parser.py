"""HWH 파싱: 모듈/포트, AXI 주소맵, net map (PRD §8.2, §10.4; Task S0/M0 T4).

`.hwh`는 XML이다. `xml.etree.ElementTree`만 사용한다.
ElementTree 존재 검사는 `if elem is not None:` (CLAUDE.md §3).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from bspw.core.hardware_model import AddressMapEntry


@dataclass
class Port:
    instance: str
    name: str
    direction: str = ""          # I / O / IO
    signame: str = ""            # 연결 net 이름 (SIGNAME). 빈 문자열이면 미연결.
    sigis: str = ""              # clk / rst / undef / INTERRUPT
    sensitivity: str = ""        # 예: LEVEL_HIGH / EDGE_RISING (인터럽트 trigger)
    left: Optional[int] = None   # 벡터 MSB index (스칼라면 None)
    right: Optional[int] = None  # 벡터 LSB index

    @property
    def is_interrupt(self) -> bool:
        return self.sigis == "INTERRUPT"


@dataclass
class Module:
    instance: str
    modtype: str = ""            # 또는 vlnv
    vlnv: str = ""
    ports: list[Port] = field(default_factory=list)


def _to_int(value: Optional[str]) -> Optional[int]:
    """LEFT/RIGHT 같은 정수 속성을 안전하게 int로. 없거나 비정수면 None."""
    if value is None:
        return None
    try:
        return int(value, 0)
    except (TypeError, ValueError):
        return None


def parse_modules(hwh: Path) -> list[Module]:
    """`MODULES/MODULE`을 순회해 instance/modtype/vlnv/ports를 수집 (Task S0 Step 1; PRD §8.2, §10.4).

    `.hwh`는 XML이며 `xml.etree.ElementTree`만 사용한다. 자식 없는 Element는 falsy일 수
    있으므로 존재 검사는 항상 `is not None`으로 한다 (CLAUDE.md §3).
    """
    root = ET.parse(hwh).getroot()
    modules: list[Module] = []

    modules_el = root.find("MODULES")
    if modules_el is None:
        return modules

    for m in modules_el.findall("MODULE"):
        inst = m.attrib.get("INSTANCE", "")
        mod = Module(
            instance=inst,
            modtype=m.attrib.get("MODTYPE", ""),
            vlnv=m.attrib.get("VLNV", ""),
        )
        ports_el = m.find("PORTS")
        if ports_el is not None:
            for p in ports_el.findall("PORT"):
                mod.ports.append(
                    Port(
                        instance=inst,
                        name=p.attrib.get("NAME", ""),
                        direction=p.attrib.get("DIR", ""),
                        signame=p.attrib.get("SIGNAME", "") or "",
                        sigis=p.attrib.get("SIGIS", ""),
                        sensitivity=p.attrib.get("SENSITIVITY", ""),
                        left=_to_int(p.attrib.get("LEFT")),
                        right=_to_int(p.attrib.get("RIGHT")),
                    )
                )
        modules.append(mod)

    return modules


def find_module(modules: list[Module], instance: str) -> Optional[Module]:
    """instance 이름으로 모듈을 찾는다. 없으면 None."""
    for m in modules:
        if m.instance == instance:
            return m
    return None


def build_net_map(modules: list[Module]) -> dict[str, list[Port]]:
    """net(SIGNAME) → 그 net에 연결된 Port 목록 (Task S0 Step 2; PRD §10.4).

    인터럽트 추적의 기반 자료구조. interrupt_tracer가 이 맵을 따라 이동한다.
    같은 `SIGNAME`을 가진 포트들은 같은 net에 연결돼 있다. SIGNAME이 빈
    포트(미연결)는 net에 넣지 않는다.
    """
    net_map: dict[str, list[Port]] = {}
    for m in modules:
        for p in m.ports:
            if not p.signame:
                continue
            net_map.setdefault(p.signame, []).append(p)
    return net_map


def build_address_map(modules: list[Module]) -> list[AddressMapEntry]:
    """AXI 주소맵 추출 (Task M0 T4). MEMORYMAP/RANGE 등에서 base/high/size를 읽는다."""
    raise NotImplementedError("Task M0 T4: tasks/M0_mvp_slice.md")
