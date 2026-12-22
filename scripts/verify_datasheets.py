#!/usr/bin/env python3
"""
Created by Lawrence R. Kincheloe III / Molecular Reality Corp (2026).
SPDX-License-Identifier: CC0-1.0

End-to-end PCB <-> BOM <-> LCSC <-> Datasheet verification for all MR1 boards.
Downloads manufacturer datasheets, extracts LCSC metadata and PDF summaries,
parses each board's .kicad_pcb footprints and pads, and flags any mismatch in:
  1. PCB footprint vs BOM footprint
  2. Package family / SMD size / dimensions / pitch
  3. Signal pin count (PCB pads vs LCSC package)
  4. Connector / specialized footprint MPN compatibility
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
BOM_GLOB = str(REPO_ROOT / "exports" / "bom" / "*_BOM.csv")
CATALOG_DIR = REPO_ROOT / "datasheets" / "catalog"
INDEX_PATH = CATALOG_DIR / "index.json"
REPORT_PATH = REPO_ROOT / "docs" / "DATASHEET_VERIFICATION_REPORT.md"

BOARD_PCBS: dict[str, Path] = {
    "MR1": REPO_ROOT / "MR1" / "MR1.kicad_pcb",
    "Amplifier": REPO_ROOT / "Amplifier" / "Amplifier.kicad_pcb",
    "Pump": REPO_ROOT / "Pump" / "Pump.kicad_pcb",
    "Interposer": REPO_ROOT / "Interposer" / "Interposer.kicad_pcb",
    "MR1_ECO": REPO_ROOT / "MR1_ECO" / "MR1_ECO.kicad_pcb",
    "Amplifier_ECO": REPO_ROOT / "Amplifier_ECO" / "Amplifier_ECO.kicad_pcb",
}

LCSC_DETAIL_URL = "https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={code}"

HONEYWELL_ABP_URL = (
    "https://prod-edam.honeywell.com/content/dam/honeywell-edam/sps/siot/en-us/"
    "products/sensors/pressure-sensors/board-mount-pressure-sensors/basic-abp-series/"
    "documents/sps-siot-basic-board-mount-pressure-abp-series-datasheet-32305128-ciid-155789.pdf?download=false"
)

FALLBACK_PDF_URLS: dict[str, str] = {
    "LMP7721": "https://www.ti.com/lit/ds/symlink/lmp7721.pdf",
    "OPA2192IDR": "https://www.ti.com/lit/ds/symlink/opa2192.pdf",
    "LP5907MFX-1.8/NOPB": "https://www.ti.com/lit/ds/symlink/lp5907.pdf",
    "NDS7002A": "https://www.onsemi.com/pdf/datasheet/nds7002a-d.pdf",
    "MMBT3906": "https://www.onsemi.com/pdf/datasheet/mmbt3906lt1-d.pdf",
    "MBR0540": "https://www.onsemi.com/pdf/datasheet/mbr0540t1-d.pdf",
    "ABPDANN015PG2A3": HONEYWELL_ABP_URL,
    "ABPDANN005PG3A3": HONEYWELL_ABP_URL,
}

NON_LCSC_META: dict[str, dict[str, str]] = {
    "ABPDANN015PG2A3": {
        "mpn": "ABPDANN015PG2A3",
        "package": "DIP-6(Honeywell_ABPDAN)",
        "pdf_file": "datasheets/catalog/NONLCSC_Honeywell_ABP_Series.pdf",
    },
    "ABPDANN005PG3A3": {
        "mpn": "ABPDANN005PG3A3",
        "package": "DIP-6(Honeywell_ABPDAN)",
        "pdf_file": "datasheets/catalog/NONLCSC_Honeywell_ABP_Series.pdf",
    },
    "C22550": {
        "mpn": "StepStick_Socket_1x16",
        "package": "Through Hole,1x16,P2.54mm",
        "pdf_file": "",
    },
    "C168740": {
        "mpn": "ISO7721DR",
        "package": "SOIC-8(3.9x4.9)",
        "pdf_file": "",
    },
    "HVC0805T1007JET": {
        "mpn": "HVC0805T1007JET",
        "package": "0805",
        "pdf_file": "",
    },
}

# Known compatible connector/footprint equivalents (pcb_fp_substring -> allowed_mpn_substrings)
COMPATIBLE_MPN_MAP: dict[str, tuple[str, ...]] = {
    "amphenol_f32r-1a7x1-11014": ("f32r-1a7", "f32r-1a7e1-11014", "f32r-1a7k1-11014"),
    "xunpu_fpc-05f-14ph15": ("fpc-05f-14ph15",),
    "type-c-31-m-12": ("type-c-31-m-12", "kh-type-c-16p", "usb-c"),
    "jst_ph_b4b-ph-k": ("b4b-ph-k", "ph-4a", "jst-ph"),
    "jst_xh_b4b-xh-a": ("b4b-xh-a", "xh-4a"),
    "pinheader_1x04_p2.54mm": ("2.54", "1x4", "4p", "pm254", "pz254"),
    "pinheader_1x05_p2.54mm": ("2.54", "1x5", "5p", "pm254", "pz254"),
    "pinheader_2x05_p1.27mm": ("1.27", "2x5", "10p"),
    "pinsocket_1x08_p2.54mm": ("2.54", "1x8", "8p", "fh254"),
    "sw_push_1p1t_xkb_ts-1187a": ("ts-1187a",),
    "usb_c_receptacle_gct_usb4085": ("usb4085",),
    "pogopin_millmax_smt_1pin": ("ytc1p-6030-01",),
    "pogopin_smt_circle_guard_notched": ("ytc1p-6030-01",),
    "esp32-s2-mini-1u": ("esp32-s3-mini-1u", "esp32-s2-mini-1u"),
    "pololu_breakout-16": ("1x16", "16p", "stepstick", "c22550"),
}

# Explicit expected pin pitch (mm) for fine-pitch MPNs where LCSC package string omits pitch
MPN_EXPECTED_PITCH: dict[str, float] = {
    "lt3045edd-1": 0.45,
    "lt3094edd": 0.45,
    "lt3045edd": 0.50,
    "lm27762": 0.50,
    "stusb4500qtr": 0.50,
}


def sanitize_filename(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")


def fetch_lcsc_detail(code: str) -> dict[str, Any]:
    url = LCSC_DETAIL_URL.format(code=code)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        res = data.get("result") or {}
        if not res:
            return {"lcsc": code, "status": "NOT_IN_LCSC"}
        params = {
            p.get("paramNameEn", ""): p.get("paramValueEn", "")
            for p in (res.get("paramVOList") or [])
            if p.get("paramNameEn")
        }
        return {
            "lcsc": code,
            "status": "OK",
            "mpn": res.get("productModel") or "",
            "brand": res.get("brandNameEn") or "",
            "package": res.get("encapStandard") or "",
            "stock": res.get("stockNumber"),
            "pdf_url": res.get("pdfUrl") or "",
            "params": params,
        }
    except Exception as exc:
        return {"lcsc": code, "status": f"ERROR: {exc}"}


def is_valid_pdf(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < 1024:
        return False
    with open(path, "rb") as f:
        return f.read(5) == b"%PDF-"


def download_pdf(url: str, dest: Path) -> tuple[bool, str]:
    if is_valid_pdf(dest):
        return True, "cached"
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(
        ["curl", "-sL", "--max-time", "25", "-A", "Mozilla/5.0", url, "-o", str(dest)],
        capture_output=True,
    )
    if r.returncode == 0 and is_valid_pdf(dest):
        return True, "downloaded"
    if dest.exists():
        dest.unlink()
    return False, f"download_failed(rc={r.returncode})"


def extract_pdf_summary(pdf_path: Path) -> dict[str, Any]:
    r = subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"], capture_output=True)
    if r.returncode != 0:
        return {"ok": False, "error": f"pdftotext rc={r.returncode}"}
    text = r.stdout.decode("utf-8", errors="ignore")
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    low = text.lower()
    bsc_pitches = sorted(
        {
            round(float(m), 3)
            for m in re.findall(r'\b(0\.[2-9]\d*|1\.[0-9]+)\s*(?:mm\s*)?bsc\b', low)
            if 0.25 <= float(m) <= 1.5
        }
    )
    return {"ok": True, "chars": len(text), "lines": len(lines), "text_lower": low, "bsc_pitches": bsc_pitches}


def load_boms(board_filter: str | None = None) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for path in sorted(glob.glob(BOM_GLOB)):
        board = Path(path).stem.replace("_BOM", "")
        if board_filter and board.lower() != board_filter.lower():
            continue
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                items.append(
                    {
                        "board": board,
                        "designator": row["Designator"].strip(),
                        "comment": row["Comment"].strip(),
                        "footprint": row["Footprint"].strip(),
                        "lcsc": row["LCSC Part #"].strip(),
                    }
                )
    return items


def parse_pcb_footprints(pcb_path: Path) -> dict[str, dict[str, Any]]:
    """Parse all footprints and their pads from a .kicad_pcb file without requiring pcbnew."""
    text = pcb_path.read_text(encoding="utf-8")
    out: dict[str, dict[str, Any]] = {}
    chunks = text.split("\n\t(footprint ")
    for chunk in chunks[1:]:
        m_fp = re.match(r'"([^"]+)"', chunk)
        if not m_fp:
            continue
        fp_full = m_fp.group(1)
        fp_short = fp_full.split(":", 1)[-1]
        m_ref = re.search(r'\(property "Reference" "([^"]+)"', chunk)
        if not m_ref:
            continue
        ref = m_ref.group(1)
        m_val = re.search(r'\(property "Value" "([^"]*)"', chunk)
        val = m_val.group(1) if m_val else ""

        pad_matches = re.findall(
            r'\(pad "([^"]*)" (\w+) (\w+)\s+\(at ([0-9.-]+) ([0-9.-]+)(?: [0-9.-]+)?\)[\s\S]*?\(size ([0-9.]+) ([0-9.]+)\)',
            chunk,
        )
        numbered_pads: set[str] = set()
        smd_numbered: set[str] = set()
        tht_numbered: set[str] = set()
        smd_coords: list[tuple[float, float]] = []
        mech_pads = 0
        for pnum, ptype, _shape, px_s, py_s, _sx, _sy in pad_matches:
            if not pnum:
                continue
            if pnum.upper() in ("MP", "MH", "SH", "SHIELD", "G1", "G2") or ptype == "np_thru_hole":
                mech_pads += 1
                continue
            numbered_pads.add(pnum)
            if ptype == "smd":
                smd_numbered.add(pnum)
                if pnum.isdigit():
                    smd_coords.append((float(px_s), float(py_s)))
            elif ptype == "thru_hole":
                tht_numbered.add(pnum)

        min_pitch_mm: float | None = None
        if len(smd_coords) >= 2:
            dists = [
                ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5
                for i, (x1, y1) in enumerate(smd_coords)
                for x2, y2 in smd_coords[i + 1 :]
            ]
            nonzero = [d for d in dists if d >= 0.2]
            if nonzero:
                min_pitch_mm = round(min(nonzero), 3)

        out[ref] = {
            "fp_full": fp_full,
            "fp_short": fp_short,
            "value": val,
            "numbered_pads": sorted(numbered_pads),
            "signal_pad_count": len(numbered_pads),
            "smd_pad_count": len(smd_numbered),
            "tht_pad_count": len(tht_numbered),
            "mech_pad_count": mech_pads,
            "min_pitch_mm": min_pitch_mm,
        }
    return out


def _extract_pkg_family_pins(s: str) -> tuple[str | None, int | None, bool]:
    """Extract normalized (package_family, pin_count, has_ep) from a footprint or LCSC package string."""
    low = s.lower()
    has_ep = bool(re.search(r'(?:1?ep|_ep|\bep\b)', low))

    # Normalize common aliases
    patterns: list[tuple[str, str]] = [
        (r'\b(?:u?fqfpn|qfn|wqfn|vqfn|lfcsp)[-_]?(\d+)', "QFN"),
        (r'\b(?:dfn|wson|tson|uson|udfn)[-_]?(\d+)', "DFN"),
        (r'\b(?:lqfp|tqfp|qfp)[-_]?(\d+)', "QFP"),
        (r'\b(?:soic|sop|so)[-_]?(\d+)', "SOIC"),
        (r'\btssop[-_]?(\d+)', "TSSOP"),
        (r'\b(?:msop|vssop)[-_]?(\d+)', "MSOP"),
        (r'\bsot[-_]?23[-_](\d+)', "SOT23N"),
        (r'\bsot[-_]?223(?:[-_](\d+))?', "SOT223"),
        (r'\bsot[-_]?23\b', "SOT23"),
        (r'\bsod[-_]?\d+', "SOD"),
        (r'\bsc[-_]?70[-_]?(\d+)?', "SC70"),
        (r'\bto[-_]?252\b|\bdpak\b', "TO252"),
        (r'\bto[-_]?263\b|\bd2pak\b', "TO263"),
        (r'\bdip[-_]?(\d+)', "DIP"),
    ]
    for pat, fam in patterns:
        m = re.search(pat, low)
        if m:
            pins = int(m.group(1)) if m.lastindex and m.group(1) else None
            if fam == "SOT23" and pins is None:
                pins = 3
            elif fam == "SOD":
                pins = 2
            return fam, pins, has_ep
    return None, None, has_ep


def verify_item(
    it: dict[str, str],
    pcb_info: dict[str, Any] | None,
    meta: dict[str, Any] | None,
) -> tuple[str, list[str]]:
    """
    Verify one BOM line against its PCB footprint and LCSC/datasheet metadata.
    Returns (status, [reasons]). status is 'OK', 'MISMATCH', or 'CHECK'.
    """
    reasons: list[str] = []
    bom_fp = it["footprint"].split(":", 1)[-1]
    designator = it["designator"]

    # 1. PCB existence and exact BOM <-> PCB footprint parity
    if pcb_info is None:
        reasons.append(f"MISSING_ON_PCB({it['board']}:{designator})")
        return "MISMATCH", reasons

    pcb_fp = pcb_info["fp_short"]
    if bom_fp != pcb_fp:
        reasons.append(f"PCB_BOM_FP_MISMATCH(PCB={pcb_fp} vs BOM={bom_fp})")

    # 2. LCSC / Non-LCSC metadata check
    if not meta:
        return ("MISMATCH" if reasons else "CHECK"), (reasons or ["NO_META"])

    pkg = (meta.get("package") or "").strip()
    mpn = (meta.get("mpn") or "").strip()
    pkg_l = pkg.lower()
    mpn_l = mpn.lower()
    pcb_l = pcb_fp.lower()

    if "honeywell_abpdan" in pkg_l:
        if "honeywell_abpdan" not in pcb_l:
            reasons.append(f"PKG_MISMATCH({pkg} vs PCB={pcb_fp})")
        return ("MISMATCH" if reasons else "OK"), (reasons or ["OK"])

    # 3. SMD chip passive size check (0201..2512), SOD variant check, crystal/inductor/elec-cap size check, and THT vs SMD check
    if "through hole" in pkg_l and pcb_info["smd_pad_count"] > 0 and pcb_info["tht_pad_count"] == 0:
        reasons.append(f"MOUNT_TYPE_MISMATCH(PCB=SMD vs LCSC={pkg})")
    smd_sizes = ("0201", "0402", "0603", "0805", "1206", "1210", "2010", "2512")
    pkg_sizes = [sz for sz in smd_sizes if re.search(rf'\b{sz}\b', pkg_l)]
    pcb_sizes = [sz for sz in smd_sizes if f"_{sz}_" in pcb_l or pcb_l.endswith(sz) or f"-{sz}" in pcb_l]
    if pkg_sizes and pcb_sizes and set(pkg_sizes) != set(pcb_sizes):
        reasons.append(f"SMD_SIZE_MISMATCH(PCB={pcb_sizes[0]} vs LCSC={pkg_sizes[0]})")

    sod_variants = ("123", "323", "523")
    pkg_sods = [s for s in sod_variants if re.search(rf'sod[-_]?{s}', pkg_l)]
    pcb_sods = [s for s in sod_variants if re.search(rf'sod[-_]?{s}', pcb_l)]
    if pkg_sods and pcb_sods and set(pkg_sods) != set(pcb_sods):
        reasons.append(f"SOD_SIZE_MISMATCH(PCB=SOD-{pcb_sods[0]} vs LCSC=SOD-{pkg_sods[0]})")

    xtal_sizes = ("3215", "3225", "2016", "2520", "5032")
    pkg_xtals = [s for s in xtal_sizes if s in pkg_l]
    pcb_xtals = [s for s in xtal_sizes if s in pcb_l]
    if pkg_xtals and pcb_xtals and set(pkg_xtals) != set(pcb_xtals):
        reasons.append(f"XTAL_SIZE_MISMATCH(PCB={pcb_xtals[0]} vs LCSC={pkg_xtals[0]})")

    # Discrete dimensional match for inductors/capacitors (e.g. 7.3x6.6mm, D6.3xL7.7mm)
    dim_matched = False
    m_elec_pcb = re.search(r'cp_elec_(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)', pcb_l)
    m_elec_pkg = re.search(r'd(\d+(?:\.\d+)?)xl(\d+(?:\.\d+)?)mm', pkg_l)
    if m_elec_pcb and m_elec_pkg:
        if abs(float(m_elec_pcb.group(1)) - float(m_elec_pkg.group(1))) > 0.3 or abs(float(m_elec_pcb.group(2)) - float(m_elec_pkg.group(2))) > 0.3:
            reasons.append(f"CAP_SIZE_MISMATCH(PCB={m_elec_pcb.group(1)}x{m_elec_pcb.group(2)} vs LCSC={m_elec_pkg.group(1)}x{m_elec_pkg.group(2)})")
        else:
            dim_matched = True
    m_ind_pcb = re.search(r'_(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)mm', pcb_l)
    m_ind_pkg = re.search(r'(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)mm', pkg_l)
    if m_ind_pcb and m_ind_pkg and pcb_l.startswith("l_"):
        if sorted((float(m_ind_pcb.group(1)), float(m_ind_pcb.group(2)))) != sorted((float(m_ind_pkg.group(1)), float(m_ind_pkg.group(2)))):
            reasons.append(f"IND_SIZE_MISMATCH(PCB={m_ind_pcb.group(1)}x{m_ind_pcb.group(2)} vs LCSC={m_ind_pkg.group(1)}x{m_ind_pkg.group(2)})")
        else:
            dim_matched = True

    # 4. Connector / specialized footprint MPN compatibility
    for fp_key, allowed_mpns in COMPATIBLE_MPN_MAP.items():
        if fp_key in pcb_l:
            if not any(tok in mpn_l or tok in pkg_l for tok in allowed_mpns):
                reasons.append(f"CONNECTOR_MPN_MISMATCH(PCB={pcb_fp} vs LCSC_MPN={mpn})")
            break

    # 5. IC / semiconductor package family & pin count check
    pcb_fam, pcb_pins, pcb_ep = _extract_pkg_family_pins(pcb_fp)
    pkg_fam, pkg_pins, pkg_ep = _extract_pkg_family_pins(pkg)

    if pcb_fam and pkg_fam and pcb_fam != pkg_fam:
        reasons.append(f"PKG_FAMILY_MISMATCH(PCB={pcb_fam} vs LCSC={pkg_fam}[{pkg}])")

    if pcb_pins is not None and pkg_pins is not None and pcb_pins != pkg_pins:
        reasons.append(f"PKG_PIN_COUNT_MISMATCH(PCB={pcb_pins}p vs LCSC={pkg_pins}p[{pkg}])")

    # Check actual PCB numbered pad count against LCSC package pin count
    if pkg_pins is not None and pcb_info["signal_pad_count"] > 0:
        allow_ep = pkg_ep or pcb_ep or pkg_fam in ("QFN", "DFN")
        expected_max = pkg_pins + (1 if allow_ep else 0)
        sig_cnt = pcb_info["signal_pad_count"]
        if sig_cnt not in (pkg_pins, expected_max):
            if not (pkg_fam == "SOT223" and sig_cnt in (3, 4)):
                reasons.append(f"PAD_COUNT_MISMATCH(PCB_pads={sig_cnt} vs LCSC={pkg}[{pkg_pins}p])")

    # 6. Connector pin count check (e.g. _1x14 -> 14 pads)
    m_conn = re.search(r'(?:^|_)1x(\d+)(?:[-_]|$)', pcb_l)
    if m_conn and pcb_info["signal_pad_count"] > 0:
        conn_pins = int(m_conn.group(1))
        if pcb_info["signal_pad_count"] != conn_pins:
            reasons.append(f"CONN_PAD_MISMATCH(PCB_pads={pcb_info['signal_pad_count']} vs FP={conn_pins})")

    # 7. IC body size & pin pitch checks (catches e.g. DFN-12 0.5mm vs 0.45mm pitch mismatches)
    m_fp_pitch = re.search(r'_p(\d+(?:\.\d+)?)mm', pcb_l)
    fp_pitch = float(m_fp_pitch.group(1)) if m_fp_pitch else None
    actual_pitch = pcb_info.get("min_pitch_mm")
    if fp_pitch is not None and actual_pitch is not None and abs(fp_pitch - actual_pitch) > 0.02:
        reasons.append(f"PCB_PAD_PITCH_MISMATCH(FP_name=P{fp_pitch}mm vs pads={actual_pitch}mm)")

    m_fp_body = re.search(r'_(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)mm', pcb_l)
    m_pkg_body = re.search(r'\((\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)\)', pkg_l)
    if m_fp_body and m_pkg_body and pcb_fam in ("DFN", "QFN", "QFP", "MSOP", "TSSOP", "SOIC"):
        fp_dims = sorted((float(m_fp_body.group(1)), float(m_fp_body.group(2))))
        pkg_dims = sorted((float(m_pkg_body.group(1)), float(m_pkg_body.group(2))))
        if any(abs(a - b) > 0.25 for a, b in zip(fp_dims, pkg_dims)):
            reasons.append(f"PKG_BODY_SIZE_MISMATCH(PCB={fp_dims[0]}x{fp_dims[1]}mm vs LCSC={pkg_dims[0]}x{pkg_dims[1]}mm)")

    if fp_pitch is not None:
        for mpn_key, exp_pitch in MPN_EXPECTED_PITCH.items():
            if mpn_key in mpn_l:
                if abs(fp_pitch - exp_pitch) > 0.02:
                    reasons.append(f"PKG_PITCH_MISMATCH(PCB=P{fp_pitch}mm vs expected={exp_pitch}mm for {mpn})")
                break
        else:
            bsc_pitches = meta.get("_bsc_pitches") or []
            if bsc_pitches and pcb_fam in ("DFN", "QFN", "MSOP", "TSSOP", "QFP"):
                if not any(abs(fp_pitch - p) <= 0.02 for p in bsc_pitches):
                    reasons.append(f"PKG_PITCH_MISMATCH(PCB=P{fp_pitch}mm vs PDF_BSC={bsc_pitches})")

    if reasons:
        return "MISMATCH", reasons
    if pcb_fam or pkg_sizes or pkg_sods or pkg_xtals or dim_matched or any(k in pcb_l for k in COMPATIBLE_MPN_MAP):
        return "OK", ["OK"]
    return "CHECK", [f"CHECK({pkg} vs PCB={pcb_fp})"]


def extract_amplifier_pcb_pins() -> dict[str, list[tuple[str, str]]]:
    pcb_path = BOARD_PCBS["Amplifier"]
    text = pcb_path.read_text(encoding="utf-8")
    out: dict[str, list[tuple[str, str]]] = {}
    for fp in text.split("\n\t(footprint ")[1:]:
        m_ref = re.search(r'"Reference" "([^"]+)"', fp)
        if not m_ref:
            continue
        ref = m_ref.group(1)
        if ref[0] not in ("U", "Q", "D", "J"):
            continue
        pads = re.findall(r'\(pad "([^"]+)" smd[\s\S]*?\(net "([^"]+)"\)', fp)
        if pads:
            out[ref] = sorted(set(pads), key=lambda x: (int(x[0]) if x[0].isdigit() else 999, x[0]))
    return out


def run_verification(board_filter: str | None = None, skip_download: bool = False) -> tuple[int, list[dict[str, Any]]]:
    CATALOG_DIR.mkdir(parents=True, exist_ok=True)
    bom_items = load_boms(board_filter)
    unique_lcsc = sorted({it["lcsc"] for it in bom_items if re.fullmatch(r"C\d+", it["lcsc"])})

    index: dict[str, Any] = {}
    if INDEX_PATH.exists():
        index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))

    if not skip_download:
        to_fetch = [c for c in unique_lcsc if c not in index or index[c].get("status") != "OK"]
        if to_fetch:
            print(f"[LCSC] Fetching metadata for {len(to_fetch)} parts...")
            with ThreadPoolExecutor(max_workers=8) as ex:
                futs = {ex.submit(fetch_lcsc_detail, c): c for c in to_fetch}
                for fut in as_completed(futs):
                    meta = fut.result()
                    index[meta["lcsc"]] = meta

        dl_jobs: list[tuple[str, str, Path]] = []
        for code in unique_lcsc:
            meta = index.get(code, {})
            pdf_url = meta.get("pdf_url")
            if pdf_url:
                mpn = sanitize_filename(meta.get("mpn") or code)
                dest = CATALOG_DIR / f"{code}_{mpn}.pdf"
                meta["pdf_file"] = str(dest.relative_to(REPO_ROOT))
                if not is_valid_pdf(dest):
                    dl_jobs.append((code, pdf_url, dest))

        if dl_jobs:
            print(f"[PDF] Downloading {len(dl_jobs)} datasheets...")
            with ThreadPoolExecutor(max_workers=8) as ex:
                futs = {ex.submit(download_pdf, url, dest): (code, dest) for code, url, dest in dl_jobs}
                for fut in as_completed(futs):
                    code, dest = futs[fut]
                    ok, msg = fut.result()
                    index[code]["pdf_status"] = msg
                    if not ok:
                        print(f"  [WARN] {code}: {msg}")

        for code in unique_lcsc:
            meta = index.get(code, {})
            pf = meta.get("pdf_file")
            if pf and is_valid_pdf(REPO_ROOT / pf):
                meta["pdf_status"] = "OK"

        INDEX_PATH.write_text(json.dumps(index, indent=2, sort_keys=True), encoding="utf-8")

    fallback_keys = {
        key
        for it in bom_items
        for key in (it["lcsc"], it["comment"])
        if key in NON_LCSC_META and key in FALLBACK_PDF_URLS
    }
    if not skip_download and fallback_keys:
        seen_dests: set[Path] = set()
        for key in sorted(fallback_keys):
            dest = REPO_ROOT / NON_LCSC_META[key]["pdf_file"]
            if dest in seen_dests:
                continue
            seen_dests.add(dest)
            if not is_valid_pdf(dest):
                ok, msg = download_pdf(FALLBACK_PDF_URLS[key], dest)
                if not ok:
                    print(f"  [WARN] {key}: {msg}")

    pcb_map: dict[str, dict[str, dict[str, Any]]] = {
        board: parse_pcb_footprints(path)
        for board, path in BOARD_PCBS.items()
        if path.exists() and (not board_filter or board.lower() == board_filter.lower())
    }

    findings: list[dict[str, Any]] = []
    lines: list[str] = [
        "# MR1 Datasheet & End-to-End Footprint Verification Report",
        "",
        f"Generated by `scripts/verify_datasheets.py` from `{len(bom_items)}` BOM lines across `{len(unique_lcsc)}` unique LCSC parts.",
        "",
        "## 1. PCB ↔ BOM ↔ LCSC/Datasheet Verification",
        "",
        "| Board | Ref | BOM Comment | PCB Footprint | BOM Footprint | LCSC | MPN (LCSC) | Status | Details | Datasheet PDF |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]

    mismatches = 0
    missing_pdfs = 0
    pdf_cache: dict[str, dict[str, Any]] = {}
    for it in bom_items:
        board = it["board"]
        ref = it["designator"]
        code = it["lcsc"]
        pcb_info = pcb_map.get(board, {}).get(ref)
        pcb_fp = pcb_info["fp_short"] if pcb_info else "MISSING"

        is_lcsc = bool(re.fullmatch(r"C\d+", code))
        if is_lcsc:
            meta = index.get(code, {})
            if meta.get("status") != "OK" and code in NON_LCSC_META:
                meta = NON_LCSC_META[code]
        else:
            meta = NON_LCSC_META.get(code) or (NON_LCSC_META.get(it["comment"]) if not code else None) or {}

        mpn = meta.get("mpn", "—")
        pf = meta.get("pdf_file", "")
        meta_for_check = dict(meta) if meta else None
        if meta_for_check is not None and pf and is_valid_pdf(REPO_ROOT / pf):
            if pf not in pdf_cache:
                pdf_cache[pf] = extract_pdf_summary(REPO_ROOT / pf)
            meta_for_check["_bsc_pitches"] = pdf_cache[pf].get("bsc_pitches", [])
        status, reasons = verify_item(it, pcb_info, meta_for_check)
        if status == "MISMATCH":
            mismatches += 1
            findings.append({"board": board, "ref": ref, "lcsc": code, "mpn": mpn, "reasons": reasons})

        if pf and is_valid_pdf(REPO_ROOT / pf):
            ds_cell = f"`{Path(pf).name}`"
        else:
            ds_cell = "MISSING"
            if ref[0] in ("U", "Q", "D", "J", "P") or ref == "R1":
                missing_pdfs += 1

        lines.append(
            f"| {board} | {ref} | {it['comment']} | `{pcb_fp}` | `{it['footprint']}` | `{code}` | `{mpn}` | {status} | {'; '.join(reasons)} | {ds_cell} |"
        )

    amp_pcb_pins = extract_amplifier_pcb_pins()
    lines.extend([
        "",
        "## 2. Amplifier Active / Connector Pin Nets (From `Amplifier.kicad_pcb`)",
        "",
        "Verify every row below directly against the downloaded PDF pin table:",
        "",
    ])
    for ref in sorted(amp_pcb_pins):
        pin_str = ", ".join(f"**{p}**=`{n}`" for p, n in amp_pcb_pins[ref])
        lines.append(f"- **`{ref}`**: {pin_str}")

    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[OK] Wrote {REPORT_PATH.relative_to(REPO_ROOT)} | mismatches={mismatches} | missing_active_pdfs={missing_pdfs}")
    for f in findings:
        print(f"  [MISMATCH] {f['board']} {f['ref']} ({f['lcsc']} / {f['mpn']}): {'; '.join(f['reasons'])}")
    return (1 if mismatches > 0 else 0), findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify PCB <-> BOM <-> LCSC <-> Datasheet parity for MR1 boards.")
    parser.add_argument("--board", help="Filter to a single board (e.g. Amplifier, MR1, Pump, Interposer)")
    parser.add_argument("--skip-download", action="store_true", help="Use cached LCSC index/PDFs only")
    args = parser.parse_args()
    rc, _ = run_verification(board_filter=args.board, skip_download=args.skip_download)
    return rc


if __name__ == "__main__":
    sys.exit(main())
