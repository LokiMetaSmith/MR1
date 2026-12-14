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

def Peristaltic_Pump_Head_Housing():
    """3D-printable stationary stator housing & NEMA 8 adapter for the 3-roller micro-peristaltic pump.
    Prints flat on Z=0 with zero supports:
    - 36 x 46 x 3.0 mm base flange with 2x M3 floor mounting holes (+/-20 mm)
    - NEMA 8 pilot bore (D=11.0 mm) + 4x M2 motor mount holes (15.4 x 15.4 mm)
    - Stator ring (OD=36.0 mm, ID=29.0 mm, H=11.0 mm) with tangential PharMed BPT tubing slots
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

        # 2. Stator wall (Z = 3.0..14.0 mm, ID = 29.0 mm -> R_inner = 14.5 mm)
        with Locations((0, 0, 3.0 + (PUMP_HEAD_H - 3.0) / 2.0)):
            Cylinder(radius=PUMP_HEAD_D / 2.0, height=PUMP_HEAD_H - 3.0, mode=Mode.ADD)
            Cylinder(radius=14.5, height=PUMP_HEAD_H, mode=Mode.SUBTRACT)

        # 3. NEMA 8 pilot bore + 4x M2 (15.4 x 15.4 mm) faceplate holes through baseplate
        with Locations((0, 0, 1.5)):
            Cylinder(radius=11.0 / 2.0, height=5.0, mode=Mode.SUBTRACT)
            for sx in [-7.7, 7.7]:
                for sy in [-7.7, 7.7]:
                    with Locations((sx, sy, 0)):
                        Cylinder(radius=2.2 / 2.0, height=5.0, mode=Mode.SUBTRACT)

        # 4. Tangential PharMed BPT (2.11 mm OD) entry/exit tubing slots on +X wall
        for dy in [-7.0, 7.0]:
            with Locations((PUMP_HEAD_D / 2.0 - 2.0, dy, 8.5)):
                Box(10.0, 2.6, 5.0, mode=Mode.SUBTRACT)

    return p.part


def Peristaltic_Pump_Rotor():
    """3D-printable 3-arm rotor carrier for MR63ZZ (3x6x2.5 mm) roller bearings.
    Prints flat on Z=0 with zero supports:
    - Central hub with 4.15 mm D-shaft bore for NEMA 8 motor
    - 3x radial arms at R=9.5 mm with integral 2.95 mm bearing pins
    """
    with BuildPart(mode=Mode.PRIVATE) as p:
        # Lower carrier plate (Z = 0..2.5 mm)
        with Locations((0, 0, 1.25)):
            Cylinder(radius=12.5, height=2.5, mode=Mode.ADD)
            # Lightening cutouts between the 3 arms
            for k in range(3):
                ang = k * 120.0 + 60.0
                with Locations(Rotation(0, 0, ang) * Location((8.2, 0, 0))):
                    Cylinder(radius=3.2, height=4.0, mode=Mode.SUBTRACT)

        # Central shaft hub (Z = 0..8.0 mm)
        with Locations((0, 0, 4.0)):
            Cylinder(radius=5.5, height=8.0, mode=Mode.ADD)

        # 3x bearing mounting pins at R=9.5 mm (Z = 2.5..8.0 mm) for MR63ZZ (3 mm ID)
        for k in range(3):
            ang = k * 120.0
            rx = 9.5 * math.cos(math.radians(ang))
            ry = 9.5 * math.sin(math.radians(ang))
            with Locations((rx, ry, 2.5 + 2.75)):
                Cylinder(radius=2.95 / 2.0, height=5.5, mode=Mode.ADD)

        # 4.15 mm NEMA 8 shaft bore through hub
        with Locations((0, 0, 4.0)):
            Cylinder(radius=4.15 / 2.0, height=10.0, mode=Mode.SUBTRACT)

    return p.part


def Peristaltic_Pump_Cap():
    """3D-printable top retaining cap for the NEMA 8 micro-peristaltic pump head (prints flat on Z=0)."""
    with BuildPart(mode=Mode.PRIVATE) as p:
        with Locations((0, 0, 1.25)):
            Cylinder(radius=PUMP_HEAD_D / 2.0, height=2.5, mode=Mode.ADD)
            Cylinder(radius=3.2, height=4.0, mode=Mode.SUBTRACT)
            for k in range(3):
                ang = k * 120.0 + 60.0
                with Locations(Rotation(0, 0, ang) * Location((16.0, 0, 0))):
                    Cylinder(radius=1.2, height=4.0, mode=Mode.SUBTRACT)
    return p.part


def Peristaltic_Pump(pump_type=PUMP_TYPE):
    """Full assembled NEMA 8 (20x20x30 mm) stepper + 3-roller micro-peristaltic pump
    (for assembly clearance checks and rendering). For 3D printing, use
    Peristaltic_Pump_Head_Housing(), Peristaltic_Pump_Rotor(), and Peristaltic_Pump_Cap().
    """
    with BuildPart(mode=Mode.PRIVATE) as p:
        # 1. NEMA 8 Stepper Motor Body (Z = 0..30 mm)
        with Locations((0, 0, PUMP_MOTOR_H / 2.0)):
            with BuildSketch():
                RectangleRounded(PUMP_MOTOR_D, PUMP_MOTOR_D, 1.5)
            extrude(amount=PUMP_MOTOR_H / 2.0, both=True)

        # 2. 3D-printed stator housing (Z = 30..44 mm)
        with Locations((0, 0, PUMP_MOTOR_H)):
            insert(Peristaltic_Pump_Head_Housing(), mode=Mode.ADD)

        # 3. 3D-printed rotor + 3x MR63ZZ bearings (Z = 32..40 mm)
        with Locations((0, 0, PUMP_MOTOR_H + 2.0)):
            insert(Peristaltic_Pump_Rotor(), mode=Mode.ADD)
        for k in range(3):
            ang = k * 120.0
            rx = 9.5 * math.cos(math.radians(ang))
            ry = 9.5 * math.sin(math.radians(ang))
            with Locations((rx, ry, PUMP_MOTOR_H + 6.0)):
                Cylinder(radius=3.0, height=5.0, mode=Mode.ADD)

        # 4. Top retaining cap (Z = 44..46.5 mm)
        with Locations((0, 0, PUMP_MOTOR_H + PUMP_HEAD_H)):
            insert(Peristaltic_Pump_Cap(), mode=Mode.ADD)

    return p.part

# Alias for backwards compatibility
Peristaltic_Pump_12V = Peristaltic_Pump
