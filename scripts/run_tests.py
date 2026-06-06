#!/usr/bin/env python3
"""테스트 러너 — stdlib unittest discover (DECISIONS D-004).

사용법:
    python scripts/run_tests.py

PASS/FAIL/SKIP 요약을 출력하고, 실패가 있으면 종료코드 1.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = REPO_ROOT / "tests"


def main() -> int:
    sys.path.insert(0, str(REPO_ROOT))
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(TESTS_DIR), top_level_dir=str(REPO_ROOT))
    result = unittest.TextTestRunner(verbosity=2).run(suite)

    total = result.testsRun
    failed = len(result.failures) + len(result.errors)
    skipped = len(result.skipped)
    passed = total - failed - skipped
    print(f"\nSUMMARY: {passed}/{total} PASS"
          f"  (skipped {skipped}, failed {failed})")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
