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
    """3D-printable peristaltic stator housing ported from bgamari/peristaltic-pump (pump.scad),
    scaled for NEMA 8 (20x20 mm) and 2.11 mm OD PharMed BPT tubing:
    - Base flange: 38 x 46 x 3.5 mm with 2x M3 floor mounting holes (+/-20 mm)
    - NEMA 8 mount: D=11.0 mm pilot bore + 4x M2 holes (15.4 x 15.4 mm)
    - Concave revolved tubing runway groove (revolved cross-section) with 36-deg sector opening
      and tangential +/-30-deg tubing entry/exit bores so 2.11 mm OD tubing cannot walk or kink.
    """
    pump_r = 14.5       # Inner stator runway radius (mm)
    wall_t = 4.5        # Outer stator wall thickness (OD = 38.0 mm)
    base_h = 3.5        # Base flange thickness
    stator_h = 10.5     # Runway wall height above base (total height = 14.0 mm)
    tube_od = 2.2       # PharMed BPT 2.11 mm OD + 0.09 mm clearance
    opening_deg = 36.0

    with BuildPart(mode=Mode.PRIVATE) as p:
        # 1. Base flange (Z = 0..3.5 mm)
        with Locations((0, 0, base_h / 2.0)):
            with BuildSketch():
                RectangleRounded(PUMP_HEAD_D, 46.0, 2.5)
            extrude(amount=base_h / 2.0, both=True)
            for dy in [-PUMP_MOUNT_HOLE_SPACING / 2.0, PUMP_MOUNT_HOLE_SPACING / 2.0]:
                with Locations((0, dy, 0)):
                    Cylinder(radius=PUMP_MOUNT_HOLE_D / 2.0, height=base_h + 2.0, mode=Mode.SUBTRACT)

        # 2. Revolved stator wall with concave tubing runway groove (bgamari wall_cross_section)
        with BuildPart(mode=Mode.PRIVATE) as wall_ring:
            with BuildSketch(Plane.XZ):
                with Locations((pump_r + wall_t / 2.0, base_h + stator_h / 2.0)):
                    Rectangle(wall_t, stator_h)
                # Concave elliptical tubing groove on inner wall at mid-height
                with Locations((pump_r, base_h + stator_h * 0.52)):
                    Ellipse(x_radius=tube_od * 0.45, y_radius=tube_od * 0.60, mode=Mode.SUBTRACT)
            revolve(axis=Axis.Z)
        insert(wall_ring.part, mode=Mode.ADD)

        # 3. Cut 36-deg front/side tubing entry sector (along +X)
        sector_r = pump_r + wall_t + 2.0
        half_ang = math.radians(opening_deg / 2.0)
        with Locations((0, 0, base_h)):
            with BuildSketch():
                Polygon([
                    (0.0, 0.0),
                    (sector_r * math.cos(-half_ang), sector_r * math.sin(-half_ang)),
                    (sector_r * 1.3, 0.0),
                    (sector_r * math.cos(half_ang), sector_r * math.sin(half_ang)),
                ])
            extrude(amount=stator_h + 1.0, mode=Mode.SUBTRACT)

        # 4. Tangential +/-30-deg tubing entry/exit bores
        tube_z = base_h + stator_h * 0.52
        for sy, ang in [(-1, -30.0), (1, 30.0)]:
            ex_ang = math.radians(sy * (opening_deg / 2.0 + 12.0))
            tx = (pump_r + 0.5) * math.cos(ex_ang)
            ty = (pump_r + 0.5) * math.sin(ex_ang)
            with Locations(Location((tx, ty, tube_z), (0, 90, sy * 30.0))):
                Cylinder(radius=tube_od * 0.55, height=16.0, mode=Mode.SUBTRACT)

        # 5. NEMA 8 pilot bore + 4x M2 (15.4 x 15.4 mm) faceplate holes through baseplate
        with Locations((0, 0, base_h / 2.0)):
            Cylinder(radius=11.0 / 2.0, height=base_h + 2.0, mode=Mode.SUBTRACT)
            for sx in [-7.7, 7.7]:
                for sy in [-7.7, 7.7]:
                    with Locations((sx, sy, 0)):
                        Cylinder(radius=2.2 / 2.0, height=base_h + 2.0, mode=Mode.SUBTRACT)

    return p.part


def Peristaltic_Pump_Rotor():
    """3D-printable 3-roller rotor carrier ported from bgamari/peristaltic-pump (pump.scad),
    sized for 3x MR63ZZ (6x3x2.5 mm) bearings at R_orbit=10.0 mm (1.5 mm tube pinch gap).
    Prints flat on Z=0 with zero supports."""
    rotor_r = 12.6
    plate_h = 3.0
    hub_h = 8.0
    r_orbit = 10.0  # MR63ZZ OD=6mm -> outer roller radius = 13.0 mm vs 14.5 mm stator = 1.5 mm pinch

    with BuildPart(mode=Mode.PRIVATE) as p:
        # 1. Rotor carrier plate (Z = 0..3.0 mm)
        with Locations((0, 0, plate_h / 2.0)):
            Cylinder(radius=rotor_r, height=plate_h, mode=Mode.ADD)
            for k in range(3):
                ang = k * 120.0 + 60.0
                with Locations(Rotation(0, 0, ang) * Location((7.2, 0, 0))):
                    Cylinder(radius=2.6, height=plate_h + 2.0, mode=Mode.SUBTRACT)

        # 2. Central shaft hub (Z = 0..8.0 mm)
        with Locations((0, 0, hub_h / 2.0)):
            Cylinder(radius=5.2, height=hub_h, mode=Mode.ADD)

        # 3. 3x M3 bearing mounting holes at R_orbit = 10.0 mm
        for k in range(3):
            ang = k * 120.0
            rx = r_orbit * math.cos(math.radians(ang))
            ry = r_orbit * math.sin(math.radians(ang))
            with Locations((rx, ry, plate_h / 2.0)):
                Cylinder(radius=2.8 / 2.0, height=plate_h + 2.0, mode=Mode.SUBTRACT)

        # 4. 4.15 mm NEMA 8 shaft bore through hub
        with Locations((0, 0, hub_h / 2.0)):
            Cylinder(radius=4.15 / 2.0, height=hub_h + 2.0, mode=Mode.SUBTRACT)

    return p.part


def Peristaltic_Pump_Cap():
    """3D-printable top bearing retaining spider plate (captures the 3x MR63ZZ bearings
    on both ends so bearing pins cannot shear). Prints flat on Z=0 with zero supports."""
    with BuildPart(mode=Mode.PRIVATE) as p:
        with Locations((0, 0, 1.25)):
            Cylinder(radius=12.6, height=2.5, mode=Mode.ADD)
            Cylinder(radius=3.2, height=4.0, mode=Mode.SUBTRACT)
            for k in range(3):
                ang = k * 120.0 + 60.0
                with Locations(Rotation(0, 0, ang) * Location((7.2, 0, 0))):
                    Cylinder(radius=2.6, height=4.0, mode=Mode.SUBTRACT)
            for k in range(3):
                ang = k * 120.0
                rx = 10.0 * math.cos(math.radians(ang))
                ry = 10.0 * math.sin(math.radians(ang))
                with Locations((rx, ry, 0)):
                    Cylinder(radius=3.1 / 2.0, height=4.0, mode=Mode.SUBTRACT)
    return p.part


def Peristaltic_Pump(pump_type=PUMP_TYPE):
    """Full assembled NEMA 8 (20x20x30 mm) stepper + bgamari-style 3-roller peristaltic pump
    (for assembly clearance checks and rendering). Printable parts:
    Peristaltic_Pump_Head_Housing(), Peristaltic_Pump_Rotor(), Peristaltic_Pump_Cap().
    """
    with BuildPart(mode=Mode.PRIVATE) as p:
        # 1. NEMA 8 Stepper Motor Body (Z = 0..30 mm)
        with Locations((0, 0, PUMP_MOTOR_H / 2.0)):
            with BuildSketch():
                RectangleRounded(PUMP_MOTOR_D, PUMP_MOTOR_D, 1.5)
            extrude(amount=PUMP_MOTOR_H / 2.0, both=True)

        # 2. Stator housing (Z = 30..44 mm)
        insert(Peristaltic_Pump_Head_Housing().moved(Location((0, 0, PUMP_MOTOR_H))), mode=Mode.ADD)

        # 3. Rotor carrier (Z = 34..42 mm)
        insert(Peristaltic_Pump_Rotor().moved(Location((0, 0, PUMP_MOTOR_H + 4.0))), mode=Mode.ADD)

        # 4. 3x MR63ZZ bearings (Z = 37..42 mm) + Top retaining spider (Z = 42..44.5 mm)
        for k in range(3):
            ang = k * 120.0
            rx = 10.0 * math.cos(math.radians(ang))
            ry = 10.0 * math.sin(math.radians(ang))
            insert(
                Solid.make_cylinder(3.0, 5.0).move(Location((rx, ry, PUMP_MOTOR_H + 7.0))),
                mode=Mode.ADD,
            )
        insert(Peristaltic_Pump_Cap().moved(Location((0, 0, PUMP_MOTOR_H + 12.0))), mode=Mode.ADD)

    return p.part

# Alias for backwards compatibility
Peristaltic_Pump_12V = Peristaltic_Pump
