"""S0 성공 기준을 실행 가능한 형태로 박아둔 테스트 (Task S0).

- golden fixture(.hwh)가 없으면 skipTest로 건너뛴다 (정상).
- S0 구현이 아직 스텁(NotImplementedError)이면 skipTest로 건너뛴다 (미구현 = 정상 skip).
- S0 구현이 들어오면, 최소 1개 인터럽트 경로가 ps7_scugic까지 추적되고
  gic_id가 산출되는지 검증한다. (단, 이 검증은 **인터럽트가 배선된** fixture를 전제로 한다 — D-015)

fixture 포맷은 Vitis 2025.2 SDT (D-014).
stdlib unittest 사용. 실행: python scripts/run_tests.py
"""

import csv
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLDEN_DIR = REPO_ROOT / "golden" / "pynq_z2" / "vitis_2025_2"
HWH_FIXTURE = GOLDEN_DIR / "extracted" / "system.hwh"
GOLDEN_XPARAMS = GOLDEN_DIR / "vitis_output" / "xparameters.h"
EXPECTED_CSV = GOLDEN_DIR / "expected" / "interrupt_map.csv"


@unittest.skipUnless(HWH_FIXTURE.is_file(), f"golden .hwh 없음(정상 skip): {HWH_FIXTURE}")
class TestS0Step1ParseModules(unittest.TestCase):
    """Step 1: parse_modules() — 모듈/포트 수집."""

    def test_modules_parsed_and_ps7_present(self):
        from bspw.core import hwh_parser

        modules = hwh_parser.parse_modules(HWH_FIXTURE)
        self.assertGreater(len(modules), 0, "모듈이 1개 이상 파싱돼야 한다")

        # processing_system7 존재 확인 (PS7 하드블록이 IRQ_F2P/GIC를 품는다).
        # 주의: 이 .hwh에 ps7_scugic은 별도 MODULE이 아니다 — GIC는 PS7 내부(0xf8f01000).
        ps7 = [m for m in modules if m.modtype == "processing_system7"]
        self.assertEqual(len(ps7), 1, "processing_system7 모듈이 정확히 1개 있어야 한다")
        self.assertTrue(ps7[0].ports, "PS7 모듈에 포트가 수집돼야 한다")

    def test_ports_carry_signame_and_sigis(self):
        from bspw.core import hwh_parser

        modules = hwh_parser.parse_modules(HWH_FIXTURE)
        # 최소 1개 인터럽트 포트(SIGIS=INTERRUPT)가 수집돼야 한다 (배선된 fixture).
        intr_ports = [p for m in modules for p in m.ports if p.is_interrupt]
        self.assertTrue(intr_ports, "SIGIS=INTERRUPT 포트가 최소 1개 있어야 한다")


@unittest.skipUnless(HWH_FIXTURE.is_file(), f"golden .hwh 없음(정상 skip): {HWH_FIXTURE}")
class TestS0Step2NetMap(unittest.TestCase):
    """Step 2: build_net_map() — net(SIGNAME) → 포트 목록."""

    def test_interrupt_net_links_source_and_ps7(self):
        from bspw.core import hwh_parser

        modules = hwh_parser.parse_modules(HWH_FIXTURE)
        net_map = hwh_parser.build_net_map(modules)

        # 배선된 인터럽트 net: axi_gpio_1.ip2intc_irpt → ps7.IRQ_F2P
        net = "axi_gpio_1_ip2intc_irpt"
        self.assertIn(net, net_map, f"인터럽트 net '{net}'이 net_map에 있어야 한다")
        ports = net_map[net]
        self.assertGreaterEqual(len(ports), 2, "이 net에 2개 이상 포트가 연결돼야 한다")

        instances = {p.instance for p in ports}
        self.assertIn("axi_gpio_1", instances)
        self.assertIn("processing_system7_0", instances)

    def test_unconnected_ports_excluded(self):
        from bspw.core import hwh_parser

        modules = hwh_parser.parse_modules(HWH_FIXTURE)
        net_map = hwh_parser.build_net_map(modules)
        self.assertNotIn("", net_map, "SIGNAME이 빈 미연결 포트는 net_map 키가 되면 안 된다")


@unittest.skipUnless(HWH_FIXTURE.is_file(), f"golden .hwh 없음(정상 skip): {HWH_FIXTURE}")
class TestS0Step3DirectTrace(unittest.TestCase):
    """Step 3: 단순 직결(concat 없는) 경로 추적."""

    def _trace(self):
        from bspw.core import hwh_parser, interrupt_tracer

        modules = hwh_parser.parse_modules(HWH_FIXTURE)
        net_map = hwh_parser.build_net_map(modules)
        return interrupt_tracer.trace_interrupts(modules, net_map)

    def test_direct_path_axi_gpio_1_to_ps7(self):
        entries = self._trace()
        hit = [e for e in entries if e.source_instance == "axi_gpio_1"]
        self.assertEqual(len(hit), 1, "axi_gpio_1 인터럽트 경로가 정확히 1개 추적돼야 한다")
        e = hit[0]
        self.assertEqual(e.source_pin, "ip2intc_irpt")
        self.assertIn("scugic", e.controller)
        self.assertEqual(e.controller_port, "IRQ_F2P[0]")
        self.assertEqual(e.gic_id, 61)
        self.assertEqual(e.trigger, "LEVEL_HIGH")

    def test_resolve_gic_id_rule(self):
        from bspw.core.interrupt_tracer import resolve_gic_id

        self.assertEqual(resolve_gic_id(0), 61)   # IRQ_F2P[0] → 61 (golden 검증값)
        self.assertEqual(resolve_gic_id(7), 68)
        self.assertEqual(resolve_gic_id(8), 84)
        self.assertEqual(resolve_gic_id(15), 91)
        with self.assertRaises(ValueError):
            resolve_gic_id(16)


class TestS0Step4Concat(unittest.TestCase):
    """Step 4: xlconcat 통과 추적 (in-memory 단위테스트).

    이 fixture는 직결이라 xlconcat이 없다 → concat 통과 로직은 손으로 만든
    Module/Port로 검증한다. (golden 합성이 아니라 자체 함수의 순수 단위테스트)"""

    def test_concat_passthrough_bit_index(self):
        from bspw.core import hwh_parser, interrupt_tracer

        # 손으로 만든 디자인: src.intr_o → xlconcat.In1 → dout → IRQ_F2P → gic 62
        modules = [
            hwh_parser.Module("src", "some_ip", ports=[
                hwh_parser.Port("src", "intr_o", "O", "src_intr",
                                sigis="INTERRUPT", sensitivity="LEVEL_HIGH"),
            ]),
            hwh_parser.Module("concat0", "xlconcat", ports=[
                hwh_parser.Port("concat0", "In0", "I", "tie_lo"),
                hwh_parser.Port("concat0", "In1", "I", "src_intr"),
                hwh_parser.Port("concat0", "dout", "O", "concat0_dout", left=1, right=0),
            ]),
            hwh_parser.Module("processing_system7_0", "processing_system7", ports=[
                hwh_parser.Port("processing_system7_0", "IRQ_F2P", "I", "concat0_dout",
                                sigis="INTERRUPT", left=1, right=0),
            ]),
        ]
        net_map = hwh_parser.build_net_map(modules)
        entries = interrupt_tracer.trace_interrupts(modules, net_map)
        hit = [e for e in entries if e.source_instance == "src"]
        self.assertEqual(len(hit), 1)
        self.assertEqual(hit[0].controller_port, "IRQ_F2P[1]")  # In1 → bit 1
        self.assertEqual(hit[0].gic_id, 62)                      # 61 + 1
        self.assertIn("scugic", hit[0].controller)


@unittest.skipUnless(HWH_FIXTURE.is_file(), f"golden .hwh 없음(정상 skip): {HWH_FIXTURE}")
class TestS0InterruptTrace(unittest.TestCase):
    def test_at_least_one_path_to_scugic(self):
        from bspw.core import hwh_parser, interrupt_tracer

        try:
            modules = hwh_parser.parse_modules(HWH_FIXTURE)
            net_map = hwh_parser.build_net_map(modules)
            entries = interrupt_tracer.trace_interrupts(modules, net_map)
        except NotImplementedError as exc:
            self.skipTest(f"S0 미구현(정상 skip): {exc}")

        traced = [e for e in entries if "scugic" in (e.controller or "") and e.gic_id is not None]
        self.assertTrue(
            traced,
            "source → ps7_scugic 까지 추적되고 gic_id가 산출된 경로가 최소 1개 있어야 한다",
        )


def _trace_fixture():
    from bspw.core import hwh_parser, interrupt_tracer

    modules = hwh_parser.parse_modules(HWH_FIXTURE)
    net_map = hwh_parser.build_net_map(modules)
    return interrupt_tracer.trace_interrupts(modules, net_map)


@unittest.skipUnless(HWH_FIXTURE.is_file(), f"golden .hwh 없음(정상 skip): {HWH_FIXTURE}")
class TestS0Step5GoldenCrossCheck(unittest.TestCase):
    """Step 5: golden 대조 + warning 처리 (DoD; DECISIONS D-006/D-010)."""

    @unittest.skipUnless(GOLDEN_XPARAMS.is_file(), f"golden xparameters.h 없음: {GOLDEN_XPARAMS}")
    def test_gic_id_matches_golden_xparameters(self):
        text = GOLDEN_XPARAMS.read_text(encoding="utf-8", errors="replace")

        def macro(name: str) -> int:
            m = re.search(rf"#define\s+{name}\s+(0x[0-9a-fA-F]+|\d+)", text)
            self.assertIsNotNone(m, f"golden에 {name} 매크로가 있어야 한다")
            return int(m.group(1), 0)

        fabric_intr = macro("XPAR_FABRIC_AXI_GPIO_1_INTR")     # 29 (SPI 오프셋)
        interrupts = macro("XPAR_AXI_GPIO_1_INTERRUPTS")       # 0x401d

        # SDT 디코드 규칙 (D-010): gic_id = 32 + offset = 32 + (interrupts & 0xff)
        self.assertEqual(32 + fabric_intr, 32 + (interrupts & 0xFF))

        entry = next(e for e in _trace_fixture() if e.source_instance == "axi_gpio_1")
        self.assertEqual(entry.gic_id, 32 + fabric_intr, "추적 gic_id가 golden과 일치해야 한다")
        self.assertEqual(entry.gic_id, 61)

    @unittest.skipUnless(EXPECTED_CSV.is_file(), f"expected csv 없음: {EXPECTED_CSV}")
    def test_matches_expected_csv(self):
        with EXPECTED_CSV.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        by_src = {r["source_instance"]: r for r in rows}
        self.assertIn("axi_gpio_1", by_src)
        exp = by_src["axi_gpio_1"]

        entry = next(e for e in _trace_fixture() if e.source_instance == "axi_gpio_1")
        self.assertEqual(entry.source_pin, exp["source_pin"])
        self.assertEqual(entry.controller, exp["controller"])
        self.assertEqual(entry.controller_port, exp["controller_port"])
        self.assertEqual(entry.gic_id, int(exp["gic_id"]))
        self.assertEqual(entry.trigger, exp["trigger"])

    def test_run_spike_outputs_human_and_json(self):
        import json

        from bspw.core import interrupt_tracer

        out = interrupt_tracer.run_spike(HWH_FIXTURE)
        self.assertIn("axi_gpio_1.ip2intc_irpt -> ps7_scugic_0.IRQ_F2P[0]", out)
        self.assertIn("gic_id=61", out)
        # 끝부분 JSON 블록이 파싱되고 entry를 담아야 한다
        payload = json.loads(out[out.index("{"):])
        srcs = {e["source_instance"] for e in payload["interrupt_map"]}
        self.assertIn("axi_gpio_1", srcs)


class TestS0Step5Warnings(unittest.TestCase):
    """Step 5: 도달 실패는 fatal이 아니라 warning (in-memory)."""

    def test_unreached_source_is_warning_not_fatal(self):
        from bspw.core import hwh_parser, interrupt_tracer

        # 인터럽트 출력이 아무 데도 닿지 않는 net으로 연결됨(dangling).
        modules = [
            hwh_parser.Module("orphan", "some_ip", ports=[
                hwh_parser.Port("orphan", "intr_o", "O", "dangling_net",
                                sigis="INTERRUPT", sensitivity="LEVEL_HIGH"),
            ]),
            hwh_parser.Module("processing_system7_0", "processing_system7", ports=[
                hwh_parser.Port("processing_system7_0", "IRQ_F2P", "I", "",
                                sigis="INTERRUPT", left=0, right=0),
            ]),
        ]
        net_map = hwh_parser.build_net_map(modules)
        entries = interrupt_tracer.trace_interrupts(modules, net_map)   # fatal 아님
        unreached = interrupt_tracer.unreached_sources(entries)
        self.assertEqual(len(unreached), 1)
        self.assertEqual(unreached[0].source_instance, "orphan")
        self.assertEqual(unreached[0].controller, "")
        self.assertIsNone(unreached[0].gic_id)


if __name__ == "__main__":
    unittest.main()
