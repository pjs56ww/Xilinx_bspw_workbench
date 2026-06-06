"""Smoke 테스트: 스캐폴드가 깨지지 않고 import/구성되는지 (외부 의존 없음).

stdlib unittest 사용 (DECISIONS D-004). 실행: python scripts/run_tests.py
"""

import unittest

from bspw import __version__
from bspw.cli import build_parser, main
from bspw.catalog.driver_catalog import load_catalog, match_driver
from bspw.core.hardware_model import (
    AddressMapEntry,
    Classification,
    DriverCandidate,
    HardwareModel,
    InterruptMapEntry,
)


class TestSmoke(unittest.TestCase):
    def test_version(self):
        self.assertIsInstance(__version__, str)
        self.assertTrue(__version__)

    def test_cli_parser_builds(self):
        parser = build_parser()
        ns = parser.parse_args(["version"])
        self.assertEqual(ns.command, "version")

    def test_cli_version_runs(self):
        self.assertEqual(main(["version"]), 0)

    def test_hardware_model_instantiates(self):
        hw = HardwareModel()
        hw.address_map.append(AddressMapEntry(instance="axi_gpio_0", base_addr=0x41200000))
        hw.interrupt_map.append(InterruptMapEntry(source_instance="axi_gpio_0"))
        hw.driver_candidates.append(DriverCandidate(instance="ps7_uart_1"))
        hw.warn("example warning")
        d = hw.to_dict()
        self.assertEqual(d["architecture"], "zynq7000")
        self.assertEqual(len(d["address_map"]), 1)
        self.assertEqual(len(hw.warnings), 1)

    def test_catalog_loads_and_matches(self):
        cat = load_catalog()
        self.assertIn("drivers", cat)
        # 시드 카탈로그가 ps7_uart 인스턴스를 uartps 드라이버로 매핑하는지
        cand = match_driver(vlnv="xilinx.com:ip:processing_system7:5.5",
                            instance="ps7_uart_1", catalog=cat)
        self.assertEqual(cand.driver_name, "uartps")
        self.assertEqual(cand.classification, Classification.HAS_DRIVER)

    def test_catalog_fallback_on_unknown(self):
        cand = match_driver(vlnv="acme:ip:secret_block:1.0",
                            instance="secret_block_0")
        self.assertEqual(cand.classification, Classification.FALLBACK)
        self.assertTrue(cand.warnings)


if __name__ == "__main__":
    unittest.main()
