"""sysdef.xml / *.xsa.xml 파싱 (PRD §10.1, §10.2, Task M0 T2/T3).

두 개의 과거 함정을 반드시 지킨다 (CLAUDE.md §3):
- `.hwh` 선택은 sysdef.xml의 `Type="HW_HANDOFF"` 엔트리 기준.
- architecture 판별은 *.xsa.xml의 `<SYSTEMINFO>` 최우선.
- ElementTree: 존재 검사는 반드시 `if elem is not None:` (자식 없는 Element는 falsy).
"""

from __future__ import annotations

from pathlib import Path


def select_hwh(sysdef_xml: Path, hwh_candidates: list[Path]) -> Path:
    """sysdef.xml의 `Type="HW_HANDOFF"` 엔트리를 기준으로 .hwh 하나를 고른다.

    여러 후보가 있을 수 있다. HW_HANDOFF로 지목된 파일명을 후보와 매칭한다.
    매칭 실패 시 명확한 예외 또는 (단일 후보뿐이면) 그것을 반환하되 warning을 남긴다.
    """
    raise NotImplementedError("Task M0 T2: tasks/M0_mvp_slice.md")


def detect_architecture(xsa_xml: Path) -> str:
    """*.xsa.xml의 <SYSTEMINFO>를 최우선으로 architecture를 판별 (예: 'zynq7000').

    `if node is not None:`로 존재를 검사할 것.
    """
    raise NotImplementedError("Task M0 T3: tasks/M0_mvp_slice.md")
