"""Driver catalog 로딩 + IP→driver 매핑 (PRD §11; Task M0 T6).

설정 포맷은 MVP에서 JSON (DECISIONS D-009). 표준 라이브러리 `json`만 사용.
로더와 단순 매처는 MVP 패턴을 보여주기 위해 최소 구현해 둔다 (Claude Code가 확장).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from bspw.core.hardware_model import Classification, DriverCandidate, SupportStatus

_DEFAULT_CATALOG = Path(__file__).with_name("zynq7000_drivers.json")


def load_catalog(path: Path | None = None) -> dict[str, Any]:
    """catalog JSON을 읽어 dict로 반환. 경로 미지정 시 동봉된 zynq7000 카탈로그."""
    p = path or _DEFAULT_CATALOG
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def _candidate_from_rule(rule: dict[str, Any], vlnv: str, instance: str) -> DriverCandidate:
    dn = rule.get("driver_name")
    return DriverCandidate(
        instance=instance,
        vlnv=vlnv,
        classification=Classification(rule.get("classification", "FALLBACK")),
        driver_name=dn,
        driver_version=(rule.get("driver_version") or None),
        config_struct=rule.get("config_struct"),
        config_file=rule.get("config_file"),
        support_status=SupportStatus.SUPPORTED if dn else SupportStatus.UNKNOWN,
    )


def match_driver(vlnv: str, instance: str, catalog: dict[str, Any] | None = None) -> DriverCandidate:
    """instance/vlnv를 catalog와 대조해 DriverCandidate를 만든다.

    매칭 우선순위 (특이성 순):
      1) instance_prefix 일치 (예: 'ps7_uart' → ps7_uart_1)
      2) vlnv_contains 일치 (예: 'axi_gpio')
    이유: PS 서브 peripheral의 vlnv가 'processing_system7'를 포함할 수 있어,
    넓은 vlnv 규칙이 구체적인 instance 규칙을 가로채면 안 된다.
    (MVP 최소 구현. T6에서 다중매치 충돌·custom 규칙 병합을 더 다듬는다.)

    매칭 실패 시 FALLBACK/UNKNOWN (분석은 멈추지 않는다).
    driver_version은 catalog에 있으면 채우고 없으면 None (D-009/§11.2).
    """
    cat = catalog if catalog is not None else load_catalog()
    drivers = cat.get("drivers", {})

    # pass 1: instance_prefix
    for rule in drivers.values():
        prefix = rule.get("match", {}).get("instance_prefix")
        if prefix and instance.startswith(prefix):
            return _candidate_from_rule(rule, vlnv, instance)

    # pass 2: vlnv_contains
    for rule in drivers.values():
        sub = rule.get("match", {}).get("vlnv_contains")
        if sub and sub in vlnv:
            return _candidate_from_rule(rule, vlnv, instance)

    return DriverCandidate(
        instance=instance,
        vlnv=vlnv,
        classification=Classification.FALLBACK,
        support_status=SupportStatus.UNKNOWN,
        warnings=[f"no catalog match for vlnv={vlnv!r} instance={instance!r}"],
    )
