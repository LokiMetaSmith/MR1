# MR1 Balanced ECO Variant Specification

> **Status:** Draft / Architecture Locked (2026-12-16)  
> **Scope:** Cost- and availability-optimized **Balanced ECO** variants (`MR1_ECO` + `Amplifier_ECO`) that preserve 100% mechanical, interposer, housing, and ESP32-S3 firmware compatibility with the flagship **MR1** / **Amplifier** build.

---

## 1. Design Invariants (Shared Across Performance & ECO)

1. **Mechanical Envelope & Mounting:**
   * `MR1_ECO`: `80 × 50 mm` Edge.Cuts, `H6`–`H9` mounting holes, `J3` USB-C (`X = +22.624` KiCad), and `J7` 14-pin FFC (`0.5 mm` pitch) remain at identical coordinates so the `95 × 75 mm` `Housing_Case_Reader` and `Housing_Lid_Reader` require **zero** CAD changes.
   * `Amplifier_ECO`: `55 × 52 mm` hexagonal envelope, 12 discrete Mill-Max SMT pogo pins (`P1`–`P12`, `C5221285`), and `J7` 14-pin FFC remain at identical coordinates so `Interposer`, `Rigid_Backing_Anvil`, and `Torque_Cap` require **zero** CAD changes.
2. **Firmware & Protocol:**
   * Identical ESP32-S3-MINI-1U (`U8`) pinout (`GPIO6` `ROUTE_SEL`, `GPIO7` `ADC_SDO`, SPI bus, DAC `MCP4822`) and USB CDC streaming protocol (`StreamFrame`).
   * Only ADC sample scaling (`16-bit` vs `18-bit`) differs if a 16-bit SPI ADC is selected (`#ifdef MR1_AMP_ECO`).

---

## 2. Verified Cost & Availability Substitutions (Live LCSC Audit, 2026-12-16)

### A. `MR1_ECO` (Main Controller Board)

| Ref | Performance Part (Cost / Stock) | Balanced ECO Target | Unit Price | LCSC Stock | Notes |
|---|---|---|---:|---:|---|
| `U4`, `U2` | `LT3045EDD-1` ($6.64, **st=0**) + `LT3094EDD` ($8.47, st=3,119) | Use `U1` (`LM27762DSSR`, `C473398`) internal ±low-noise LDOs + `LP5907` (`C92498`) | **$0.96** (shared) | **39,486** | Eliminates ~$15.11/board + `stock=0` `LT3045-1` |
| `U13` | `ADR4520ARZ-R7` ($11.72, **st=20**) | High-stock 2.048 V / 2.500 V SOT-23 reference (e.g., `MAX6070` / `REF3020` / `LM4132`) | ~$1.00–$4.87 | 641+ | Eliminates `stock=20` $11.72 SOIC-8 ref |
| `U3` | `OPA2197IDGKR` ($3.49, st=829) | `OPA2192IDR` (`C110074`, dual 36V low-noise) or `VSSOP-8` pin-compatible alt | **$1.10** | **34,718** | 3× cheaper, 40× higher stock |
| `J36` | `HX JN1.27-2x5` shrouded header | Unshrouded `2×5` `1.27 mm` pads / `TC2050-IDC-NL` Tag-Connect footprint | $0.00 | N/A | Fixes header shroud mechanical clash + saves BOM line |
| `C21`, `C22` | `CL05A226MQ6ZUN8` (`C2762589`, **st=5**, Extended) | High-stock `22 µF` `0402`/`0603` JLCPCB Basic MLCC | ~$0.03 | >10,000 | Removes `stock=5` bottleneck + $3 feeder fee |
| Passives | 10 Extended `0402` `R`/`C` lines (~$30 feeder fees) | Consolidate standard `10k`, `5.1k`, `27R`, `24k`, `12pF` to JLCPCB **Basic** | ~$0.002 | >100,000 | Saves ~$15–$21/batch in feeder fees |

### B. `Amplifier_ECO` (Cartridge Amplifier Headstage)

| Subsystem / Ref | Performance Part (Cost / Stock) | Balanced ECO Target | Unit Price | LCSC Stock | Notes |
|---|---|---|---:|---:|---|
| **PCB Substrate** | 1.5 mm Rogers PTFE (`RO3003` / `ZYF255DA`) | **4-layer FR4 (ENIG)** with identical guard rings & air-gap slots | ~5–10× cheaper fab | Standard | ~pA noise floor; preserves all CAD/pogo geometry |
| `U2` (Route 1 TIA) | `LMP7721MA` ($6.24, **st=0**) | `OPA320AIDBVR` (`C92494`, `0.9 pA` Ib, 20 MHz, `SOT-23-5`) | **$1.39** | **4,678** | Removes `stock=0` part; ~pA nanopore floor |
| `U16` (Stage 2 11× Amp) | `LTC6268IS8` ($11.45, **st=0**) | `OPA320AIDBVR` (`C92494`, `20 MHz` GBW → `~1.8 MHz` BW at `11×`) | **$1.39** | **4,678** | Removes `stock=0` $11.45 part; lower wideband noise |
| `U6` (ADC Driver) | `ADA4940-1ACPZ` ($7.14, **st=0**) | `OPA2192IDR` (`C110074`, unity-gain diff level-shifter around `1.25V` `VOCM`) | **$1.10** | **34,718** | Removes `stock=0` $7.14 part |
| `U13` (ADC) | `AD4007BRMZ` ($22.62, **st=12**) | `AD7689BCPZRL7` (`C706705`, 16-bit 250 kSPS SPI, `LFCSP-20`) | **$9.82** | **5,996** | Saves $12.80 + removes `stock=12` bottleneck |
| `U17`, `U19` (Switch) | `MAX4564EUA+T` ($5.52 ×2, **st=14**) | Single `74HC4053PW,118` (`C5648`, `TSSOP-16`, `+3.3VA` `VDD` / `-2.5V` `VEE`, `B0` open) | **$0.20** | **14,765** | One chip replaces both U17 & U19; saves **$10.84** |
| `C29`, `C30` | `C32949` (`10 pF 0402`, **st=0**) | `0402CG100J500NT` (`C1545`, `10 pF C0G 0402`) | **$0.002** | **436,500** | Applied in `Amplifier_ECO`; removes `stock=0` cap |

---

## 3. Expected Impact

* **Performance Build (`MR1` + `Amplifier`):** Unchanged — keeps sub-pA/fA `LMP7721` + `RO3003` PTFE + 18-bit `AD4007` + `LT3045-1`/`LT3094` rails.
* **Balanced ECO Build (`MR1_ECO` + `Amplifier_ECO`):** Targets **~$25–$35** combined 1× component cost (down from **$110.59**) with **>1,000+ LCSC stock** on active ICs and standard 4-layer FR4 PCB fabrication.
