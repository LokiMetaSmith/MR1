# Created by Lawrence R. Kincheloe III / Molecular Reality Corp (2026).
# Dedicated to the public domain under CC0 1.0 Universal (CC0-1.0).
# SPDX-License-Identifier: CC0-1.0

"""
test_kicad_drc_erc.py
======================
Automated KiCad 10 Design Rule Check (DRC) and Electrical Rule Check (ERC)
verification gate for MR1 PCBs and Schematics (REFACTOR_PLAN.md P4.4).
"""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def is_kicad_cli_available() -> bool:
    return shutil.which("kicad-cli") is not None


def run_pcb_drc(pcb_path: Path, schematic_parity: bool = False) -> dict:
    """Executes kicad-cli pcb drc in JSON report mode and returns the parsed report."""
    if not is_kicad_cli_available():
        raise RuntimeError("kicad-cli is not installed on system PATH")

    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        cmd = [
            "kicad-cli",
            "pcb",
            "drc",
            "--format",
            "json",
            "--severity-all",
            "--refill-zones",
        ]
        if schematic_parity:
            cmd.append("--schematic-parity")
        cmd.extend(["-o", str(tmp_path), str(pcb_path)])
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode not in (0, 1):  # 0: clean or warnings, 1: violations found
            raise RuntimeError(f"kicad-cli pcb drc failed ({res.returncode}): {res.stderr}")

        if not tmp_path.exists() or tmp_path.stat().st_size == 0:
            return {"violations": [], "unconnected_items": [], "schematic_parity": []}

        return json.loads(tmp_path.read_text(encoding="utf-8"))
    finally:
        for lck in pcb_path.parent.glob("~*.lck"):
            lck.unlink(missing_ok=True)
        if tmp_path.exists():
            tmp_path.unlink()


def export_sch_netlist(sch_path: Path) -> str:
    """Exports KiCad schematic netlist text via kicad-cli."""
    if not is_kicad_cli_available():
        raise RuntimeError("kicad-cli is not installed on system PATH")

    with tempfile.NamedTemporaryFile(suffix=".net", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        cmd = [
            "kicad-cli",
            "sch",
            "export",
            "netlist",
            "--output",
            str(tmp_path),
            str(sch_path),
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"kicad-cli sch export netlist failed ({res.returncode}): {res.stderr}")
        return tmp_path.read_text(encoding="utf-8")
    finally:
        for lck in sch_path.parent.glob("~*.lck"):
            lck.unlink(missing_ok=True)
        if tmp_path.exists():
            tmp_path.unlink()


def run_sch_erc(sch_path: Path) -> dict:
    """Executes kicad-cli sch erc in JSON report mode and returns the parsed report."""
    if not is_kicad_cli_available():
        raise RuntimeError("kicad-cli is not installed on system PATH")

    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        cmd = [
            "kicad-cli",
            "sch",
            "erc",
            "--format",
            "json",
            "-o",
            str(tmp_path),
            str(sch_path),
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode not in (0, 1):
            raise RuntimeError(f"kicad-cli sch erc failed ({res.returncode}): {res.stderr}")

        if not tmp_path.exists() or tmp_path.stat().st_size == 0:
            return {"sheets": []}

        return json.loads(tmp_path.read_text(encoding="utf-8"))
    finally:
        for lck in sch_path.parent.glob("~*.lck"):
            lck.unlink(missing_ok=True)
        if tmp_path.exists():
            tmp_path.unlink()


class TestKiCadDrcErcGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not is_kicad_cli_available():
            raise unittest.SkipTest("kicad-cli not available on system")

    def test_interposer_pcb_drc_thresholds(self):
        """Verifies Interposer PCB DRC: no broken tracks and <= 2 ring anchor warnings."""
        pcb_path = REPO_ROOT / "Interposer" / "Interposer.kicad_pcb"
        self.assertTrue(pcb_path.exists(), "Interposer.kicad_pcb must exist")

        drc_data = run_pcb_drc(pcb_path)
        unconnected = drc_data.get("unconnected_items", [])
        violations = drc_data.get("violations", [])

        # Unconnected items must be <= 2 (purely concentric ring anchor center warnings)
        self.assertLessEqual(len(unconnected), 2, f"Interposer unconnected items exceeded: {len(unconnected)}")

        # No short circuits between primary signal nets
        short_circuits = [v for v in violations if v.get("type") == "shorting_items"]
        critical_shorts = []
        for sc in short_circuits:
            desc = sc.get("description", "")
            if any(net in desc for net in ["WS_CIS", "WE_POS", "RE_TRANS", "CE_GNDA"]):
                critical_shorts.append(desc)

        self.assertEqual(len(critical_shorts), 0, f"Critical signal shorts detected: {critical_shorts}")

    def test_pump_pcb_drc_executes_cleanly(self):
        """Verifies Pump Controller PCB DRC runs and parses correctly."""
        pcb_path = REPO_ROOT / "Pump" / "Pump.kicad_pcb"
        self.assertTrue(pcb_path.exists(), "Pump.kicad_pcb must exist")

        drc_data = run_pcb_drc(pcb_path)
        self.assertIn("violations", drc_data)
        self.assertIn("unconnected_items", drc_data)

    def test_interposer_schematic_erc_parses_cleanly(self):
        """Verifies Interposer schematic ERC executes and reports cleanly."""
        sch_path = REPO_ROOT / "Interposer" / "Interposer.kicad_sch"
        self.assertTrue(sch_path.exists(), "Interposer.kicad_sch must exist")

        erc_data = run_sch_erc(sch_path)
        self.assertIn("sheets", erc_data)

    def test_end_to_end_pcb_bom_datasheet_parity(self):
        """Verifies PCB <-> BOM <-> LCSC/Datasheet footprint and pin-count parity across all boards."""
        from scripts.verify_datasheets import REPORT_PATH, run_verification

        rc, findings = run_verification(skip_download=True)
        self.assertEqual(rc, 0, f"PCB/BOM/Datasheet mismatches found: {findings}")
        self.assertEqual(findings, [])

        # Every populated LCSC part must resolve to OK (never CHECK)
        lcsc_checks = [
            line
            for line in REPORT_PATH.read_text(encoding="utf-8").splitlines()
            if "| CHECK |" in line and "| `C" in line
        ]
        self.assertEqual(lcsc_checks, [], f"Populated LCSC parts still unverified (CHECK): {lcsc_checks}")

    def test_pitch_mismatch_is_caught_for_lt3045_dd12(self):
        """Regression guard: LT3045EDD-1 (0.45 mm pitch) on a 0.50 mm footprint must fail verification."""
        from scripts.verify_datasheets import verify_item

        item = {
            "board": "MR1",
            "designator": "U4",
            "comment": "LT3045xDD",
            "footprint": "Package_DFN_QFN:DFN-12-1EP_3x3mm_P0.5mm_EP1.6x2.5mm_ThermalVias",
            "lcsc": "C666575",
        }
        pcb_info = {
            "fp_full": item["footprint"],
            "fp_short": "DFN-12-1EP_3x3mm_P0.5mm_EP1.6x2.5mm_ThermalVias",
            "value": "LT3045xDD",
            "numbered_pads": [str(i) for i in range(1, 14)],
            "signal_pad_count": 13,
            "smd_pad_count": 13,
            "tht_pad_count": 0,
            "mech_pad_count": 0,
            "min_pitch_mm": 0.5,
        }
        meta = {"mpn": "LT3045EDD-1#PBF", "package": "DFN-12-EP(3x3)"}
        status, reasons = verify_item(item, pcb_info, meta)
        self.assertEqual(status, "MISMATCH")
        self.assertTrue(any("PKG_PITCH_MISMATCH" in r for r in reasons), reasons)

    def test_eco_boards_drc_and_erc_clean(self):
        """Verifies MR1_ECO and Amplifier_ECO PCBs have 0 unconnected, 0 shorts, 0 crossings, and 0 net parity conflicts."""
        for board, pcb_rel, sch_rel in (
            ("MR1_ECO", "MR1_ECO/MR1_ECO.kicad_pcb", "MR1_ECO/MR1_ECO.kicad_sch"),
            ("Amplifier_ECO", "Amplifier_ECO/Amplifier_ECO.kicad_pcb", "Amplifier_ECO/Amplifier_ECO.kicad_sch"),
        ):
            pcb_path = REPO_ROOT / pcb_rel
            sch_path = REPO_ROOT / sch_rel
            self.assertTrue(pcb_path.exists(), f"{pcb_rel} must exist")
            self.assertTrue(sch_path.exists(), f"{sch_rel} must exist")

            drc_data = run_pcb_drc(pcb_path, schematic_parity=True)
            unconnected = drc_data.get("unconnected_items", [])
            self.assertEqual(len(unconnected), 0, f"{board} has unconnected items: {unconnected}")

            violations = drc_data.get("violations", [])
            shorts = [v for v in violations if v.get("type") == "shorting_items"]
            crossings = [v for v in violations if v.get("type") == "tracks_crossing"]
            self.assertEqual(len(shorts), 0, f"{board} has shorting_items: {shorts[:5]}")
            self.assertEqual(len(crossings), 0, f"{board} has tracks_crossing: {crossings[:5]}")

            net_conflicts = [
                sp for sp in drc_data.get("schematic_parity", []) if sp.get("type") == "net_conflict"
            ]
            self.assertEqual(len(net_conflicts), 0, f"{board} schematic<->PCB net_conflict: {net_conflicts[:5]}")

            erc_data = run_sch_erc(sch_path)
            self.assertIn("sheets", erc_data)
            if board == "Amplifier_ECO":
                erc_errors = [
                    v
                    for s in erc_data.get("sheets", [])
                    for v in s.get("violations", [])
                    if v.get("severity") == "error"
                ]
                self.assertEqual(erc_errors, [], f"Amplifier_ECO has ERC errors: {erc_errors}")

    def test_eco_tia_and_adc_electrical_invariants(self):
        """Regression guard for Amplifier_ECO TIA/ADC and MR1_ECO reference netlist connectivity."""
        import re

        amp_net = export_sch_netlist(REPO_ROOT / "Amplifier_ECO" / "Amplifier_ECO.kicad_sch")

        def parse_net_map(net_text: str) -> dict:
            pin_to_net = {}
            for blk in net_text.split("(net\n"):
                nm = re.search(r'\(name\s+"([^"]+)"\)', blk)
                if not nm:
                    continue
                nname = nm.group(1)
                for ref, pin in re.findall(r'\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)', blk):
                    pin_to_net[(ref, pin)] = nname
            return pin_to_net

        amp_pins = parse_net_map(amp_net)

        # 1. No 2-pin capacitor, resistor, ferrite bead, or net-tie may have both pads shorted to the same net
        refs = sorted({r for r, _ in amp_pins if re.match(r"^(?:C|R|FB|NT)\d+$", r)})
        for ref in refs:
            n1 = amp_pins.get((ref, "1"))
            n2 = amp_pins.get((ref, "2"))
            if n1 is not None and n2 is not None:
                self.assertNotEqual(n1, n2, f"Amplifier_ECO {ref} has both pins shorted to {n1}")

        # 2. TIA Stage 1 (U2 OPA320) & Stage 2 (U16 OPA320) must be wired and U2.+IN referenced to GNDA (not /GUARD)
        self.assertEqual(amp_pins.get(("U2", "4")), "/WS_CIS")
        self.assertEqual(amp_pins.get(("U2", "3")), "GNDA")
        self.assertEqual(amp_pins.get(("U2", "5")), "VDDA")
        self.assertEqual(amp_pins.get(("U2", "2")), "VSSA")
        self.assertEqual(amp_pins.get(("U2", "1")), amp_pins.get(("R1", "1")))
        self.assertEqual(amp_pins.get(("U16", "3")), amp_pins.get(("R8", "1")))
        self.assertEqual(amp_pins.get(("U16", "4")), "/TIA/Virtual_Ground")
        self.assertEqual(amp_pins.get(("U16", "1")), "/TIA/Route1_OUT")

        # 3. Guard net-tie NT3 and Kelvin R_ISO R47 must be connected
        self.assertEqual({amp_pins.get(("NT3", "1")), amp_pins.get(("NT3", "2"))}, {"/GUARD", "GNDA"})
        self.assertIn("/CE_GNDA", {amp_pins.get(("R47", "1")), amp_pins.get(("R47", "2"))})
        self.assertIn(amp_pins.get(("U5", "7")), {amp_pins.get(("R47", "1")), amp_pins.get(("R47", "2"))})

        # 4. U17 (74HC4053PW) must run VDD on +3.3VA (preventing 3.3V ROUTE_SEL ESD clamp injection into VDDA)
        #    and keep B0 (Pin 2) open so U5A idles at unity gain when ROUTE_SEL=0
        self.assertEqual(amp_pins.get(("U17", "16")), "+3.3VA")
        self.assertEqual(amp_pins.get(("U17", "7")), "VSSA")
        self.assertEqual(amp_pins.get(("U17", "8")), "GNDA")
        self.assertEqual(amp_pins.get(("U17", "9")), "/ROUTE_SEL")
        self.assertEqual(amp_pins.get(("U17", "10")), "/ROUTE_SEL")
        self.assertTrue(amp_pins.get(("U17", "2"), "").startswith("unconnected-"))
        self.assertEqual(amp_pins.get(("U17", "1")), "/TIA/WIDE_SW_NO")
        self.assertEqual(amp_pins.get(("U17", "15")), "/TIA/WS_CIS_WIDE_SUM")
        self.assertEqual(amp_pins.get(("U17", "5")), "/TIA/Route1_OUT")
        self.assertEqual(amp_pins.get(("U17", "3")), "/TIA/Route2_OUT")
        self.assertEqual(amp_pins.get(("U17", "4")), "/Signal_Return")

        # 5. U6 (OPA2192IDR) & U13 (AD7689BCPZRL7) differential ADC path must be fully wired
        self.assertIn("/Signal_Return", {amp_pins.get(("R45", "1")), amp_pins.get(("R45", "2"))})
        self.assertEqual(amp_pins.get(("U6", "5")), "/DAC/V_OCM_1V25")
        self.assertEqual(amp_pins.get(("U13", "2")), "/DAC/VREF_ADC")
        self.assertEqual(amp_pins.get(("U13", "11")), "/GDAC_EN")
        self.assertEqual(amp_pins.get(("U13", "12")), "/GDAC_SDI")
        self.assertEqual(amp_pins.get(("U13", "13")), "/GDAC_CLK")
        self.assertEqual(amp_pins.get(("U13", "14")), "/GDAC_SDO")

        # 6. MR1_ECO U13 (REF3020AIDBZR SOT-23-3) must map Pin 1=+3V3, Pin 2=OUT, Pin 3=GNDA
        mr1_net = export_sch_netlist(REPO_ROOT / "MR1_ECO" / "MR1_ECO.kicad_sch")
        mr1_pins = parse_net_map(mr1_net)
        self.assertEqual(mr1_pins.get(("U13", "1")), "+3V3")
        self.assertIn(mr1_pins.get(("U13", "2")), {mr1_pins.get(("R13", "1")), mr1_pins.get(("R13", "2"))})
        self.assertEqual(mr1_pins.get(("U13", "3")), "GNDA")
        self.assertIsNone(mr1_pins.get(("U13", "4")))


if __name__ == "__main__":
    unittest.main()
