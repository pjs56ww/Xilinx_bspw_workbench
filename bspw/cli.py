"""CLI 표면 (PRD §16).

MVP 동안 대부분의 서브커맨드는 해당 task 문서를 가리키는 안내만 출력한다.
`version`은 동작하며, `spike-s0`는 S0 구현이 들어가는 자리다.
표준 라이브러리(argparse)만 사용한다.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bspw import __version__


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="bspw", description="XSA-to-BSP Workbench (Vitis-free)")
    sub = p.add_subparsers(dest="command")

    sub.add_parser("version", help="버전 출력")

    sp_init = sub.add_parser("init", help="프로젝트 생성")
    sp_init.add_argument("name")
    sp_init.add_argument("--target", default="zynq7000")
    sp_init.add_argument("--board", default="")

    sp_imp = sub.add_parser("import-xsa", help="입력 XSA 등록")
    sp_imp.add_argument("xsa", type=Path)

    sub.add_parser("analyze", help="XSA 분석 → hardware model + csv/json")

    sp_gen = sub.add_parser("gen-headers", help="xparameters / driver config 생성")
    sp_gen.add_argument("--profile", default="full")

    sp_diff = sub.add_parser("diff", help="golden과 diff")
    sp_diff.add_argument("--against", type=Path, required=True)

    sub.add_parser("validate", help="검증 (Tier A/B/C, 주소/인터럽트)")

    sp_prof = sub.add_parser("profile", help="profile 생성/비교")
    sp_prof.add_argument("action", choices=["create", "diff"])
    sp_prof.add_argument("args", nargs="*")

    sub.add_parser("report", help="bsp_report.md 생성")

    sp_s0 = sub.add_parser("spike-s0", help="[S0] interrupt connectivity 추적 spike")
    sp_s0.add_argument("hwh", type=Path, help="대상 .hwh 경로")

    return p


def _todo(task: str) -> int:
    print(f"[TODO] 아직 미구현입니다. 작업 지시서를 확인하세요: {task}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command in (None, "version"):
        if args.command is None:
            build_parser().print_help()
            return 0
        print(f"bspw {__version__}")
        return 0

    if args.command == "spike-s0":
        # S0 구현이 들어오면 여기서 interrupt_tracer를 호출한다.
        from bspw.core import interrupt_tracer
        try:
            result = interrupt_tracer.run_spike(args.hwh)
            print(result)
            return 0
        except NotImplementedError:
            return _todo("tasks/S0_interrupt_connectivity_spike.md")

    if args.command in {"init", "import-xsa", "analyze", "gen-headers", "diff", "validate", "profile", "report"}:
        return _todo("tasks/M0_mvp_slice.md")

    return 0


if __name__ == "__main__":
    sys.exit(main())
