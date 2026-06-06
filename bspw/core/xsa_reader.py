"""XSA(zip) 해제 및 내부 파일 인벤토리 (PRD §8.2, Task M0 T1).

표준 라이브러리 `zipfile`, `pathlib`만 사용한다.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ExtractedXsa:
    """XSA를 푼 결과의 인벤토리."""
    root: Path
    sysdef_xml: Path | None = None
    xsa_xml: Path | None = None          # *.xsa.xml (SYSTEMINFO 포함)
    hwh_candidates: list[Path] = field(default_factory=list)
    ps7_init_c: Path | None = None
    ps7_init_h: Path | None = None
    bitstream: Path | None = None


def extract(xsa_path: Path, dest: Path) -> ExtractedXsa:
    """XSA를 `dest`에 풀고 주요 파일 위치를 찾아 ExtractedXsa로 반환.

    구현 지침:
    - `zipfile.ZipFile`로 해제 (Windows 경로/공백 주의).
    - sysdef.xml, *.xsa.xml, *.hwh, ps7_init.c/h, *.bit 위치를 수집.
    - .hwh가 여러 개면 후보로 모아두고, 선택은 sysdef_parser.select_hwh()가 한다.
    """
    raise NotImplementedError("Task M0 T1: tasks/M0_mvp_slice.md")
