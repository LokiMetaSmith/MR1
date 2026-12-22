> **Navigation:** [MR1 Root](../README.md) / MR1_ECO

# MR1_ECO Main Controller Board (Balanced ECO Variant)

Cost- and availability-optimized Balanced ECO variant of the MR1 Main Controller PCB (`80 × 50 mm`, drop-in compatible with `Housing_Case_Reader`, `J3` USB-C, `J7` 14-pin FFC, and ESP32-S3 firmware). See [MR1_ECO_VARIANT_SPEC.md](../docs/MR1_ECO_VARIANT_SPEC.md) for target part substitutions.

## Subdirectories & Navigation

- **Parent Directory:** [.. (Root)](../README.md)
- **Child Subdirectories:**
  - [3dmodels/](3dmodels/README.md)
  - [footprints/](footprints/README.md)
  - [footprints.pretty/](footprints.pretty/README.md)

## Related Subsystems & Cross-References

- [MR1 Root](../README.md)
- [MR1 Performance Board](../MR1/README.md)
- [MR1 ECO Variant Spec](../docs/MR1_ECO_VARIANT_SPEC.md)

## Directory File Manifest

| File | Type | Description |
| :--- | :--- | :--- |
| [MR1_ECO.kicad_pro](MR1_ECO.kicad_pro) | KiCad Project | KiCad project file for `MR1_ECO`. |
| [MR1_ECO.kicad_pcb](MR1_ECO.kicad_pcb) | KiCad PCB | PCB layout for `MR1_ECO` (80 × 50 mm). |
| [MR1_ECO.kicad_sch](MR1_ECO.kicad_sch) | KiCad Schematic | Top-level schematic for `MR1_ECO`. |
| [Power.kicad_sch](Power.kicad_sch) | KiCad Schematic | Power regulation sub-sheet. |
| [Ignition.kicad_sch](Ignition.kicad_sch) | KiCad Schematic | Pore ignition sub-sheet. |
| [Insturmentation.kicad_sch](Insturmentation.kicad_sch) | KiCad Schematic | Instrumentation interface sub-sheet. |
| [Microcontroller.kicad_sch](Microcontroller.kicad_sch) | KiCad Schematic | ESP32-S3-MINI-1U sub-sheet. |
| [fp-lib-table](fp-lib-table) | KiCad Config | Footprint library table. |
| [sym-lib-table](sym-lib-table) | KiCad Config | Symbol library table. |

---
*Automated documentation check: This directory and its contents are verified by `tests/test_docs_and_references.py`.*
