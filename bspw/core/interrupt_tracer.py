"""Interrupt connectivity 추적 — S0의 핵심 (PRD §10.4, §13.1; Task S0).

source IP의 인터럽트 출력 핀을 net으로 따라가 processing_system7의 IRQ_F2P[n]
(또는 controller)까지 추적하고, IRQ_F2P 인덱스로 gic_id를 산출한다.

표준 라이브러리만 사용. 도달 실패/미연결은 fatal이 아니라 호출자에게 warning으로 알린다.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Optional

from bspw.core.hardware_model import InterruptMapEntry
from bspw.core.hwh_parser import (
    Module,
    Port,
    build_net_map,
    find_module,
    parse_modules,
)

# --- Zynq-7000 상수 (PRD §10.4, DECISIONS D-010) -----------------------------
PS7_MODTYPE = "processing_system7"
PS7_IRQ_PORT = "IRQ_F2P"
CONCAT_MODTYPE = "xlconcat"
# GIC는 PS7 하드블록 내부에 있고 .hwh에 별도 MODULE이 없다. IRQ_F2P에 도달하면
# 논리적 controller를 이 이름으로 매핑한다 (golden xscugic_g.c reg=0xf8f01000).
CONTROLLER_NAME = "ps7_scugic_0"

# IRQ_F2P[n] → GIC interrupt ID. 숫자는 이 한 곳에만 둔다 (D-010).
#   IRQ_F2P[7:0]  → 61..68
#   IRQ_F2P[15:8] → 84..91
_IRQ_F2P_LOW_BASE, _IRQ_F2P_LOW_MAX = 61, 7
_IRQ_F2P_HIGH_BASE = 84


def resolve_gic_id(f2p_index: int) -> int:
    """IRQ_F2P[n] 인덱스 → GIC interrupt(SPI) ID (Task S0; DECISIONS D-010).

    Zynq-7000 기준. 반환값은 **절대 GIC ID**다 (예: index 0 → 61).
    2025.2 SDT golden은 같은 값을 SPI 오프셋(`gic_id - 32`)으로 표기하므로
    diff 레이어에서 `gic_id == 32 + XPAR_FABRIC_*_INTR`로 변환 비교한다 (D-010/D-014).
    """
    if 0 <= f2p_index <= _IRQ_F2P_LOW_MAX:
        return _IRQ_F2P_LOW_BASE + f2p_index
    if 8 <= f2p_index <= 15:
        return _IRQ_F2P_HIGH_BASE + (f2p_index - 8)
    raise ValueError(f"IRQ_F2P 인덱스 범위를 벗어남(0..15): {f2p_index}")


def _is_ps7_irq_sink(port: Port, modules: list[Module]) -> bool:
    """이 포트가 PS7의 IRQ_F2P 입력인가."""
    m = find_module(modules, port.instance)
    return m is not None and m.modtype == PS7_MODTYPE and port.name == PS7_IRQ_PORT


def _concat_input_index(port_name: str) -> Optional[int]:
    """xlconcat 입력 포트 이름(`In0`,`In1`,...) → 비트 인덱스. 아니면 None."""
    if port_name.startswith("In"):
        try:
            return int(port_name[2:])
        except ValueError:
            return None
    return None


def _concat_output_port(concat: Module) -> Optional[Port]:
    """xlconcat의 출력 포트(`dout`)를 찾는다."""
    for p in concat.ports:
        if p.direction == "O":
            return p
    return None


def _make_entry(source: Port, sink: Port, f2p_index: int) -> InterruptMapEntry:
    """controller(IRQ_F2P) 도달 시 완성된 InterruptMapEntry를 만든다."""
    return InterruptMapEntry(
        source_instance=source.instance,
        source_pin=source.name,
        controller=CONTROLLER_NAME,
        controller_port=f"{PS7_IRQ_PORT}[{f2p_index}]",
        gic_id=resolve_gic_id(f2p_index),
        trigger=source.sensitivity or sink.sensitivity,
    )


def _sinks_on_net(source: Port, net_map: dict[str, list[Port]]) -> list[Port]:
    """source와 같은 net을 공유하는 다른 포트들."""
    if not source.signame:
        return []
    return [
        q
        for q in net_map.get(source.signame, [])
        if not (q.instance == source.instance and q.name == source.name)
    ]


def _trace_from_source(
    source: Port,
    modules: list[Module],
    net_map: dict[str, list[Port]],
) -> InterruptMapEntry:
    """인터럽트 출력 포트 하나에서 시작해 controller까지 추적한다.

    도달 실패 시 controller를 비운 entry를 반환한다(호출자가 warning 처리; Step 5).
    """
    base = InterruptMapEntry(
        source_instance=source.instance,
        source_pin=source.name,
        trigger=source.sensitivity,
    )

    for sink in _sinks_on_net(source, net_map):
        # --- 직결: source → PS7.IRQ_F2P (Step 3) ---
        if _is_ps7_irq_sink(sink, modules):
            bit = sink.right if sink.right is not None else 0
            return _make_entry(source, sink, bit)

        # --- xlconcat 경유: source → concat.In{k} → dout → IRQ_F2P[k] (Step 4) ---
        m_sink = find_module(modules, sink.instance)
        if m_sink is not None and m_sink.modtype == CONCAT_MODTYPE:
            bit = _concat_input_index(sink.name)
            dout = _concat_output_port(m_sink)
            if bit is None or dout is None or not dout.signame:
                continue
            for q in net_map.get(dout.signame, []):
                if _is_ps7_irq_sink(q, modules):
                    return _make_entry(source, sink, bit)

    return base


def trace_interrupts(
    modules: list[Module],
    net_map: dict[str, list[Port]],
) -> list[InterruptMapEntry]:
    """net_map을 따라 인터럽트 경로를 추적해 InterruptMapEntry 목록을 만든다 (Task S0).

    - 인터럽트 source = `SIGIS="INTERRUPT"`이고 출력(DIR=O)인 포트.
    - 단순 직결 경로부터 (Step 3), 이후 xlconcat 경유 (Step 4).
    - 도달 실패는 entry를 만들되 controller를 비워 호출자가 warning 처리하게 한다.
    """
    entries: list[InterruptMapEntry] = []
    for m in modules:
        for p in m.ports:
            if p.is_interrupt and p.direction == "O":
                entries.append(_trace_from_source(p, modules, net_map))
    return entries


def unreached_sources(entries: list[InterruptMapEntry]) -> list[InterruptMapEntry]:
    """controller까지 도달하지 못한(=controller 빈) 항목. fatal이 아니라 warning 대상 (CLAUDE.md §3)."""
    return [e for e in entries if not e.controller]


def run_spike(hwh: Path) -> str:
    """`python -m bspw spike-s0 <hwh>`의 진입점 (Task S0 §5).

    parse_modules → build_net_map → trace_interrupts를 엮어 사람이 읽을 결과 + JSON을 만든다.
    도달 실패는 fatal이 아니라 warning으로 표시한다.
    """
    modules = parse_modules(hwh)
    net_map = build_net_map(modules)
    entries = trace_interrupts(modules, net_map)

    reached = [e for e in entries if e.controller]
    unreached = unreached_sources(entries)
    warnings = [
        f"인터럽트 source {e.source_instance}.{e.source_pin} 가 controller까지 도달하지 못함"
        for e in unreached
    ]

    lines: list[str] = []
    lines.append(f"# S0 interrupt trace: {hwh}")
    lines.append(
        f"modules={len(modules)} interrupt_sources={len(entries)} "
        f"reached={len(reached)} unreached={len(unreached)}"
    )
    for e in reached:
        lines.append(
            f"  {e.source_instance}.{e.source_pin} -> {e.controller}.{e.controller_port} "
            f" gic_id={e.gic_id} trigger={e.trigger}"
        )
    for w in warnings:
        lines.append(f"  [warn] {w}")

    payload = {
        "interrupt_map": [asdict(e) for e in entries],
        "warnings": warnings,
    }
    lines.append(json.dumps(payload, indent=2, ensure_ascii=False))
    return "\n".join(lines)
