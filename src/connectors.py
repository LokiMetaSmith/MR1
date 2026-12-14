# Created by Lawrence R. Kincheloe III / Molecular Reality Corp (2026).
# Dedicated to the public domain under CC0 1.0 Universal (CC0-1.0).
# SPDX-License-Identifier: CC0-1.0

from build123d import *
from src.constants import *

def JST_XH_2_Pin_Header():
    """Simplified 2-pin JST XH 2.54mm Pitch Downward-facing Header"""
    with BuildPart(mode=Mode.PRIVATE) as p:
        # Base housing
        Box(7.5, 5.7, 9.8)
        # Pins (visual only)
        with Locations((-1.27, 0, -4.9)):
            Cylinder(radius=0.3, height=3.0, mode=Mode.ADD)
        with Locations((1.27, 0, -4.9)):
            Cylinder(radius=0.3, height=3.0, mode=Mode.ADD)
    return p.part

def USB_C_Panel_Mount():
    """Simplified USB-C Panel Mount Connector Breakout with M2 mounting holes"""
    with BuildPart(mode=Mode.PRIVATE) as p:
        # Main PCB Breakout Board
        Box(14.0, 15.0, 1.6)
        # USB-C Receptacle
        with Locations((0, 7.5, 1.6)):
            Box(9.0, 7.0, 3.2, mode=Mode.ADD)
        # M2 mounting screw holes (2.2mm diameter, 10mm hole spacing)
        with Locations((-5.0, -4.0, 0), (5.0, -4.0, 0)):
            Cylinder(radius=2.2 / 2.0, height=5.0, mode=Mode.SUBTRACT)
    return p.part

def Luer_Bulkhead_Panel_Mount():
    """1/8" Hose Barb x Female Luer Panel Mount Bulkhead"""
    with BuildPart(mode=Mode.PRIVATE) as p:
        # Hex Nut / Panel Mount section
        with BuildSketch():
            RegularPolygon(radius=14.0/2.0, side_count=6)
        extrude(amount=4.0)

        # Threaded body for panel
        with Locations((0, 0, -5.0)):
            Cylinder(radius=6.35/2.0, height=5.0, mode=Mode.ADD) # 1/4-28 UNF

        # Luer Receptacle on top
        with Locations((0, 0, 4.0)):
            Cylinder(radius=10.0/2.0, height=8.0, mode=Mode.ADD)
            Cylinder(radius=4.2/2.0, height=8.0, mode=Mode.SUBTRACT) # Luer taper simplified

        # Barb extending downward
        with Locations((0, 0, -12.0)):
            Cylinder(radius=3.2/2.0, height=7.0, mode=Mode.ADD)

        # Through hole
        with Locations((0, 0, -12.0)):
            Cylinder(radius=1.5, height=30.0, mode=Mode.SUBTRACT)
    return p.part

def JST_XH_2_Pin_Plug():
    """Simplified 2-pin JST XH 2.54mm Pitch Mating Plug"""
    with BuildPart(mode=Mode.PRIVATE) as p:
        # Plug body
        Box(5.7, 5.7, 8.0)
        # Wires extending upwards
        with Locations((-1.27, 0, 4.0)):
            Cylinder(radius=WIRE_OD/2.0, height=5.0, mode=Mode.ADD)
        with Locations((1.27, 0, 4.0)):
            Cylinder(radius=WIRE_OD/2.0, height=5.0, mode=Mode.ADD)
    return p.part

def _gear_sketch(z_teeth: int, module_mm: float = 1.0, internal: bool = False, clearance: float = 0.2):
    """Build a 2D involute-style spur gear profile centered at the origin."""
    r_pitch = 0.5 * module_mm * z_teeth
    addendum = 0.85 * module_mm
    dedendum = 1.05 * module_mm
    if internal:
        # For internal ring gear, teeth point inward from r_root
        r_tip = r_pitch - addendum + clearance
        r_root = r_pitch + dedendum + clearance
    else:
        r_tip = r_pitch + addendum - clearance
        r_root = r_pitch - dedendum - clearance

    step = 2.0 * math.pi / z_teeth
    pts = []
    for i in range(z_teeth):
        a0 = i * step
        # 6 points per tooth for clean trapezoidal/involute profile
        pts.append((r_root * math.cos(a0 - 0.34 * step), r_root * math.sin(a0 - 0.34 * step)))
        pts.append((r_pitch * math.cos(a0 - 0.22 * step), r_pitch * math.sin(a0 - 0.22 * step)))
        pts.append((r_tip * math.cos(a0 - 0.12 * step), r_tip * math.sin(a0 - 0.12 * step)))
        pts.append((r_tip * math.cos(a0 + 0.12 * step), r_tip * math.sin(a0 + 0.12 * step)))
        pts.append((r_pitch * math.cos(a0 + 0.22 * step), r_pitch * math.sin(a0 + 0.22 * step)))
        pts.append((r_root * math.cos(a0 + 0.34 * step), r_root * math.sin(a0 + 0.34 * step)))

    with BuildSketch(mode=Mode.PRIVATE) as sk:
        Polygon(pts)
    return sk.sketch


def Peristaltic_Pump_Head_Housing():
    """3D-printable planetary peristaltic stator housing (adapted from Drmn4ea thing:454702
    for NEMA 8 + 2.11 mm OD PharMed BPT tubing). Prints flat on Z=0 with zero supports:
    - 36 x 46 x 3.0 mm base flange with 2x M3 floor mounting holes (+/-20 mm)
    - NEMA 8 pilot bore (D=11.0 mm) + 4x M2 motor mount holes (15.4 x 15.4 mm)
    - Lower internal planetary ring gear (Z=20, m=1.0, Z=3.0..8.5 mm)
    - Upper smooth peristaltic tubing track (R=14.0 mm, Z=8.5..15.0 mm) with tangential slots
    """
    with BuildPart(mode=Mode.PRIVATE) as p:
        # 1. Base flange (Z = 0..3.0 mm)
        with Locations((0, 0, 1.5)):
            with BuildSketch():
                RectangleRounded(PUMP_HEAD_D, 46.0, 2.0)
            extrude(amount=1.5, both=True)
            for dy in [-PUMP_MOUNT_HOLE_SPACING / 2.0, PUMP_MOUNT_HOLE_SPACING / 2.0]:
                with Locations((0, dy, 0)):
                    Cylinder(radius=PUMP_MOUNT_HOLE_D / 2.0, height=5.0, mode=Mode.SUBTRACT)

        # 2. Outer stator cylinder (Z = 3.0..15.0 mm, OD = 36.0 mm)
        with Locations((0, 0, 9.0)):
            Cylinder(radius=PUMP_HEAD_D / 2.0, height=12.0, mode=Mode.ADD)

        # 3. Cut lower internal ring gear cavity (Z_ring = 20, Z = 3.0..8.5 mm)
        with Locations((0, 0, 3.0)):
            insert(_gear_sketch(20, module_mm=1.0, internal=True, clearance=0.22))
            extrude(amount=5.5, mode=Mode.SUBTRACT)

        # 4. Cut upper smooth peristaltic tubing track (R = 14.0 mm, Z = 8.5..15.2 mm)
        with Locations((0, 0, 8.5 + 3.4)):
            Cylinder(radius=14.0, height=6.8, mode=Mode.SUBTRACT)

        # 5. NEMA 8 pilot bore + 4x M2 (15.4 x 15.4 mm) faceplate holes through baseplate
        with Locations((0, 0, 1.5)):
            Cylinder(radius=11.0 / 2.0, height=5.0, mode=Mode.SUBTRACT)
            for sx in [-7.7, 7.7]:
                for sy in [-7.7, 7.7]:
                    with Locations((sx, sy, 0)):
                        Cylinder(radius=2.2 / 2.0, height=5.0, mode=Mode.SUBTRACT)

        # 6. Tangential PharMed BPT (2.11 mm OD) entry/exit tubing slots on +X wall
        for dy in [-7.5, 7.5]:
            with Locations((PUMP_HEAD_D / 2.0 - 2.0, dy, 11.8)):
                Box(10.0, 2.6, 5.2, mode=Mode.SUBTRACT)

    return p.part


def Peristaltic_Pump_Rotor():
    """3D-printable planetary sun gear (Z_sun=8, m=1.0) with 4.15 mm NEMA 8 D-shaft bore.
    Drives the 3 planetary gear-rollers synchronously; prints flat on Z=0 with zero supports."""
    with BuildPart(mode=Mode.PRIVATE) as p:
        insert(_gear_sketch(8, module_mm=1.0, internal=False, clearance=0.18))
        extrude(amount=6.0)
        with Locations((0, 0, 3.0)):
            Cylinder(radius=4.15 / 2.0, height=8.0, mode=Mode.SUBTRACT)
    return p.part


def Peristaltic_Pump_Cap():
    """3D-printable planetary gear-roller (Z_planet=6, m=1.0 lower gear + Ø10.6 mm upper
    smooth peristaltic roller). Print 3x flat on Z=0 with zero supports."""
    with BuildPart(mode=Mode.PRIVATE) as p:
        # Lower gear band (Z = 0..5.5 mm)
        insert(_gear_sketch(6, module_mm=1.0, internal=False, clearance=0.18))
        extrude(amount=5.5)
        # Upper smooth peristaltic roller band (Z = 5.5..11.5 mm, R = 5.3 mm -> 1.7 mm pinch gap)
        with Locations((0, 0, 5.5 + 3.0)):
            Cylinder(radius=5.3, height=6.0, mode=Mode.ADD)
    return p.part


def Peristaltic_Pump(pump_type=PUMP_TYPE):
    """Full assembled NEMA 8 (20x20x30 mm) stepper + Drmn4ea-style planetary peristaltic pump
    (for assembly clearance checks and rendering). Printable parts:
    Peristaltic_Pump_Head_Housing(), Peristaltic_Pump_Rotor() (sun), Peristaltic_Pump_Cap() (3x planet rollers).
    """
    with BuildPart(mode=Mode.PRIVATE) as p:
        # 1. NEMA 8 Stepper Motor Body (Z = 0..30 mm)
        with Locations((0, 0, PUMP_MOTOR_H / 2.0)):
            with BuildSketch():
                RectangleRounded(PUMP_MOTOR_D, PUMP_MOTOR_D, 1.5)
            extrude(amount=PUMP_MOTOR_H / 2.0, both=True)

        # 2. Planetary stator housing (Z = 30..45 mm)
        insert(Peristaltic_Pump_Head_Housing().moved(Location((0, 0, PUMP_MOTOR_H))), mode=Mode.ADD)

        # 3. Sun gear (Z = 33..39 mm)
        insert(Peristaltic_Pump_Rotor().moved(Location((0, 0, PUMP_MOTOR_H + 3.0))), mode=Mode.ADD)

        # 4. 3x Planetary gear-rollers at R_orbit = 7.0 mm (Z = 33..44.5 mm)
        for k in range(3):
            ang = k * 120.0
            rx = 7.0 * math.cos(math.radians(ang))
            ry = 7.0 * math.sin(math.radians(ang))
            insert(Peristaltic_Pump_Cap().moved(Location((rx, ry, PUMP_MOTOR_H + 3.0))), mode=Mode.ADD)

    return p.part

# Alias for backwards compatibility
Peristaltic_Pump_12V = Peristaltic_Pump
