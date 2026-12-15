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

# ---------------------------------------------------------------------------
# Planetary Peristaltic Pump Constants (2x4 mm 60A Silicone + NEMA 8)
# Gear ratios: Ns=8 (sun), Np=10 (3x planets), Nr=28 (ring)
# Carrier reduction = 1 + Nr/Ns = 4.5:1 torque multiplication
# ---------------------------------------------------------------------------
_PLANET_MOD = 1.08
_PLANET_NS = 8
_PLANET_NP = 10
_PLANET_NR = 28
_PLANET_M = 3
_R_PITCH_SUN = 0.5 * _PLANET_MOD * _PLANET_NS       # 4.32 mm
_R_PITCH_PLANET = 0.5 * _PLANET_MOD * _PLANET_NP    # 5.40 mm
_R_PITCH_RING = 0.5 * _PLANET_MOD * _PLANET_NR      # 15.12 mm
_R_ORBIT = _R_PITCH_SUN + _R_PITCH_PLANET           # 9.72 mm
_R_ROLLER = 6.18                                    # Planet roller drum radius (mm)
_PINCH_GAP = 2.0 * 1.0 * (1.0 - 0.30)               # 1.40 mm (30% squish on 1.0 mm wall)
_R_TRACK = _R_ORBIT + _R_ROLLER + _PINCH_GAP        # 17.30 mm tubing track radius


def _make_gear_polygon(n_teeth, r_pitch, mod=_PLANET_MOD, pressure_deg=35.0,
                       backlash=0.15, internal=False, phase_deg=0.0):
    """Return 2D polygon vertices for an involute-profile spur gear (external or internal void)."""
    alpha = math.radians(pressure_deg)
    ha = 0.65 * mod
    hf = 0.85 * mod
    half_tooth_pitch = 0.5 * math.pi / n_teeth
    phase_rad = math.radians(phase_deg)
    pts = []

    if not internal:
        r_root = r_pitch - hf
        r_tip = r_pitch + ha
        half_p = half_tooth_pitch - backlash / (2.0 * r_pitch)
        half_root = half_p + (hf * math.tan(alpha)) / r_pitch
        half_tip = max(0.015, half_p - (ha * math.tan(alpha)) / r_pitch)
        for i in range(n_teeth):
            tc = 2.0 * math.pi * i / n_teeth + phase_rad
            for r, ang in [
                (r_root, tc - half_root),
                (r_tip, tc - half_tip),
                (r_tip, tc + half_tip),
                (r_root, tc + half_root),
            ]:
                pts.append((r * math.cos(ang), r * math.sin(ang)))
    else:
        r_tip_in = r_pitch - ha
        r_root_out = r_pitch + hf
        half_p = half_tooth_pitch + backlash / (2.0 * r_pitch)
        half_tip = half_p + (ha * math.tan(alpha)) / r_pitch
        half_root = max(0.015, half_p - (hf * math.tan(alpha)) / r_pitch)
        for i in range(n_teeth):
            tc = 2.0 * math.pi * i / n_teeth + phase_rad
            for r, ang in [
                (r_tip_in, tc - half_tip),
                (r_root_out, tc - half_root),
                (r_root_out, tc + half_root),
                (r_tip_in, tc + half_tip),
            ]:
                pts.append((r * math.cos(ang), r * math.sin(ang)))
    return pts


def Peristaltic_Pump_Head_Housing():
    """3D-printable planetary peristaltic stator housing for 2x4 mm 60A silicone tubing & NEMA 8:
    - Fixed internal ring gear (Nr=28, mod=1.08) split above & below the 6.5 mm tubing runway
      with a 45-deg overhang-free transition so it prints flat with zero supports.
    - Outer OD = 40.0 mm with 2x M3 mounting ears at dy = +/-19.0 mm (bolts straight to
      the 30 mm floor standoffs in Housing_Pump_Case).
    - NEMA 8 faceplate mount: D=11.0 mm pilot bore + 4x M2 holes (15.4 x 15.4 mm).
    - Tangential 4.2 mm entry/exit channels + 40-deg front sector for 2x4 mm silicone tubing.
    """
    outer_r = PUMP_HEAD_D / 2.0   # 20.0 mm
    base_h = 3.0
    gear_bot_h = 5.5
    track_h = 6.5                 # 2x4 mm squished width = 4*pi/2 = 6.28 mm + 0.22 mm clearance
    chamfer_h = 3.0               # 45-deg overhang-free transition (17.30 -> 14.42 mm)
    gear_top_h = 4.5
    total_h = PUMP_HEAD_H         # 22.5 mm
    tube_od = PUMP_TUBE_OD + 0.2  # 4.2 mm bore clearance
    opening_deg = 40.0

    ring_pts = _make_gear_polygon(
        _PLANET_NR, _R_PITCH_RING, internal=True, phase_deg=180.0 / _PLANET_NR
    )

    with BuildPart(mode=Mode.PRIVATE) as p:
        # 1. Main cylindrical outer body (Z = 0..22.5 mm)
        with Locations((0, 0, total_h / 2.0)):
            Cylinder(radius=outer_r, height=total_h, mode=Mode.ADD)

        # 2. 2x M3 mounting ears at dy = +/-19.0 mm (full height for through-bolting Cap + Housing)
        for dy in [-PUMP_MOUNT_HOLE_SPACING / 2.0, PUMP_MOUNT_HOLE_SPACING / 2.0]:
            with Locations((0, dy, total_h / 2.0)):
                Cylinder(radius=4.0, height=total_h, mode=Mode.ADD)
                Cylinder(radius=PUMP_MOUNT_HOLE_D / 2.0, height=total_h + 2.0, mode=Mode.SUBTRACT)

        # 3. Internal ring gear void (Z = base_h .. total_h)
        with Locations((0, 0, base_h)):
            with BuildSketch():
                Polygon(ring_pts)
            extrude(amount=total_h - base_h + 0.5, mode=Mode.SUBTRACT)

        # 4. Central tubing runway track (Z = 8.5 .. 15.0 mm) + 45-deg overhang-free cone
        z_track_bot = base_h + gear_bot_h
        z_track_top = z_track_bot + track_h
        with Locations((0, 0, z_track_bot + track_h / 2.0)):
            Cylinder(radius=_R_TRACK, height=track_h, mode=Mode.SUBTRACT)
        with Locations((0, 0, z_track_top + chamfer_h / 2.0)):
            Cone(
                bottom_radius=_R_TRACK,
                top_radius=_R_PITCH_RING - 0.65 * _PLANET_MOD,
                height=chamfer_h,
                mode=Mode.SUBTRACT,
            )

        # 5. 40-deg front tubing entry/exit sector (along +X) in the tubing band
        sector_r = outer_r + 2.0
        half_ang = math.radians(opening_deg / 2.0)
        with Locations((0, 0, z_track_bot)):
            with BuildSketch():
                Polygon([
                    (0.0, 0.0),
                    (sector_r * math.cos(-half_ang), sector_r * math.sin(-half_ang)),
                    (sector_r * 1.3, 0.0),
                    (sector_r * math.cos(half_ang), sector_r * math.sin(half_ang)),
                ])
            extrude(amount=track_h + chamfer_h, mode=Mode.SUBTRACT)

        # 6. Tangential +/-30-deg tubing entry/exit bores (4.2 mm OD)
        tube_z = z_track_bot + track_h / 2.0
        for sy in [-1, 1]:
            ex_ang = math.radians(sy * (opening_deg / 2.0 + 10.0))
            tx = (_R_TRACK - 1.0) * math.cos(ex_ang)
            ty = (_R_TRACK - 1.0) * math.sin(ex_ang)
            with Locations(Location((tx, ty, tube_z), (0, 90, sy * 30.0))):
                Cylinder(radius=tube_od / 2.0, height=18.0, mode=Mode.SUBTRACT)

        # 7. NEMA 8 pilot bore (11.0 mm) + 4x M2 (15.4 x 15.4 mm) faceplate holes through base
        with Locations((0, 0, base_h / 2.0)):
            Cylinder(radius=11.0 / 2.0, height=base_h + 2.0, mode=Mode.SUBTRACT)
            for sx in [-7.7, 7.7]:
                for sy in [-7.7, 7.7]:
                    with Locations((sx, sy, 0)):
                        Cylinder(radius=2.2 / 2.0, height=base_h + 2.0, mode=Mode.SUBTRACT)

    return p.part


def _sun_gear_solid(gear_h=19.2):
    """Sun gear (Ns=8) with central neck undercut for planet rollers and NEMA 8 4mm D-flat bore."""
    sun_pts = _make_gear_polygon(_PLANET_NS, _R_PITCH_SUN, phase_deg=0.0)
    bot_h = 5.4
    neck_h = 7.5
    chamfer_h = 1.9
    top_h = gear_h - bot_h - neck_h - chamfer_h  # 4.4 mm

    with BuildPart(mode=Mode.PRIVATE) as p:
        # Lower gear band
        with BuildSketch():
            Polygon(sun_pts)
        extrude(amount=bot_h, mode=Mode.ADD)
        # Central undercut neck (clears R_ROLLER=6.18 mm at R_ORBIT=9.72 mm)
        with Locations((0, 0, bot_h + neck_h / 2.0)):
            Cylinder(radius=3.2, height=neck_h, mode=Mode.ADD)
        # 45-deg overhang-free flare up to upper gear root circle (no lip into planet teeth)
        with Locations((0, 0, bot_h + neck_h + chamfer_h / 2.0)):
            Cone(
                bottom_radius=3.2,
                top_radius=_R_PITCH_SUN - 0.85 * _PLANET_MOD,
                height=chamfer_h,
                mode=Mode.ADD,
            )
        # Upper gear band
        with Locations((0, 0, bot_h + neck_h + chamfer_h)):
            with BuildSketch():
                Polygon(sun_pts)
            extrude(amount=top_h, mode=Mode.ADD)

        # NEMA 8 4mm D-shaft bore (D = 4.15 mm, flat = 3.65 mm)
        with Locations((0, 0, gear_h / 2.0)):
            # Clean D-flat via Circle & Rectangle intersection
            with BuildSketch():
                Circle(radius=4.15 / 2.0)
                with Locations((0, -(4.15 - 3.65) / 2.0)):
                    Rectangle(4.5, 3.65, mode=Mode.INTERSECT)
            extrude(amount=gear_h + 2.0, both=True, mode=Mode.SUBTRACT)

    return p.part


def _planet_roller_solid(gear_h=19.2):
    """Planet gear (Np=10) with central smooth roller drum (R=6.18 mm) for 2x4 mm tubing."""
    planet_pts = _make_gear_polygon(_PLANET_NP, _R_PITCH_PLANET, phase_deg=0.0)
    bot_h = 5.4
    roller_h = 6.7
    top_h = gear_h - bot_h - roller_h  # 7.1 mm

    with BuildPart(mode=Mode.PRIVATE) as p:
        # Lower gear band
        with BuildSketch():
            Polygon(planet_pts)
        extrude(amount=bot_h, mode=Mode.ADD)
        # Central smooth roller drum
        with Locations((0, 0, bot_h + roller_h / 2.0)):
            Cylinder(radius=_R_ROLLER, height=roller_h, mode=Mode.ADD)
        # Upper gear band
        with Locations((0, 0, bot_h + roller_h)):
            with BuildSketch():
                Polygon(planet_pts)
            extrude(amount=top_h, mode=Mode.ADD)
        # Central 3.2 mm bore (print relief / optional M3 alignment pin)
        with Locations((0, 0, gear_h / 2.0)):
            Cylinder(radius=3.2 / 2.0, height=gear_h + 2.0, mode=Mode.SUBTRACT)

    return p.part


def Peristaltic_Pump_Rotor():
    """3D-printable planetary gearset (1x Sun Ns=8 + 3x Planet Roller-Gears Np=10)
    in their exact meshing positions for 4.5:1 torque multiplication on a NEMA 8 4mm D-shaft.
    Prints flat on Z=0 with zero supports."""
    gear_h = 19.2
    sun = _sun_gear_solid(gear_h=gear_h)
    planet_base = _planet_roller_solid(gear_h=gear_h)

    shapes = [sun]
    for k in range(_PLANET_M):
        theta_k = k * (360.0 / _PLANET_M)
        px = _R_ORBIT * math.cos(math.radians(theta_k))
        py = _R_ORBIT * math.sin(math.radians(theta_k))
        rot_planet = theta_k * (1.0 + _PLANET_NS / _PLANET_NP) + 180.0 / _PLANET_NP
        shapes.append(planet_base.moved(Location((px, py, 0.0), (0, 0, rot_planet))))

    return Compound(children=shapes)


def Peristaltic_Pump_Cap():
    """3D-printable top retaining cap for the planetary peristaltic pump.
    Captures the sun & 3 planet roller-gears axially and bolts down through the
    dy = +/-19.0 mm M3 ears into the 30 mm Housing_Pump_Case floor standoffs."""
    outer_r = PUMP_HEAD_D / 2.0
    cap_h = 2.5
    with BuildPart(mode=Mode.PRIVATE) as p:
        with Locations((0, 0, cap_h / 2.0)):
            Cylinder(radius=outer_r, height=cap_h, mode=Mode.ADD)
            # Central inspection window
            Cylinder(radius=6.0, height=cap_h + 2.0, mode=Mode.SUBTRACT)
            for dy in [-PUMP_MOUNT_HOLE_SPACING / 2.0, PUMP_MOUNT_HOLE_SPACING / 2.0]:
                with Locations((0, dy, 0)):
                    Cylinder(radius=4.0, height=cap_h, mode=Mode.ADD)
                    Cylinder(radius=PUMP_MOUNT_HOLE_D / 2.0, height=cap_h + 2.0, mode=Mode.SUBTRACT)
    return p.part


def Peristaltic_Pump(pump_type=PUMP_TYPE):
    """Full assembled NEMA 8 (20x20x30 mm) stepper + 4.5:1 planetary peristaltic pump
    for 2x4 mm 60A silicone tubing (total stack height = 55.0 mm). Printable parts:
    Peristaltic_Pump_Head_Housing(), Peristaltic_Pump_Rotor(), Peristaltic_Pump_Cap().
    """
    with BuildPart(mode=Mode.PRIVATE) as p:
        # 1. NEMA 8 Stepper Motor Body (Z = 0..30 mm)
        with Locations((0, 0, PUMP_MOTOR_H / 2.0)):
            with BuildSketch():
                RectangleRounded(PUMP_MOTOR_D, PUMP_MOTOR_D, 1.5)
            extrude(amount=PUMP_MOTOR_H / 2.0, both=True)

        # 2. Planetary stator housing (Z = 30..52.5 mm)
        insert(Peristaltic_Pump_Head_Housing().moved(Location((0, 0, PUMP_MOTOR_H))), mode=Mode.ADD)

        # 3. Planetary sun + 3x planet roller-gears (Z = 33.1..52.3 mm)
        insert(Peristaltic_Pump_Rotor().moved(Location((0, 0, PUMP_MOTOR_H + 3.1))), mode=Mode.ADD)

        # 4. Top retaining cap (Z = 52.5..55.0 mm)
        insert(Peristaltic_Pump_Cap().moved(Location((0, 0, PUMP_MOTOR_H + PUMP_HEAD_H))), mode=Mode.ADD)

    return p.part

# Alias for backwards compatibility
Peristaltic_Pump_12V = Peristaltic_Pump
