"""Shared layout data for the kost concept v01 (units: metres).

Used by kost/freecad/kost_konsep_v01.py (FreeCAD BIM model),
kost/freecad/kost_konsep_v01_plans.py (2D plan images) and
kost/freecad/kost_konsep_v01_report.py (report numbers).
Origin = front-left corner of the land, x across the 14 m frontage,
y from the road (front) to the back.
"""

LAND_W = 14.0        # frontage (m)
LAND_D = 30.0        # depth (m)
ROAD_W = 6.0         # assumed road width in front (m)
GSB = 4.0            # assumed front building line (garis sempadan bangunan)
Y0 = 6.0             # building starts 6 m back (GSB 4 m + 2 m extra for car parking)
MOD = 3.0            # room module / column spacing along y
N_MOD = 7            # modules per band
L = MOD * N_MOD      # building length (21 m)
BACK = LAND_D - Y0 - L   # back yard depth (3 m)
SIDE = 1.25          # side light gap each side (back windows face it)
BAND = 4.75          # room depth incl. en-suite bathroom
COR = 2.0            # central corridor
BATH_W = 1.5         # bathroom width (along y)
BATH_D = 1.5         # bathroom depth (along x)
FLOOR_H = 3.2        # floor-to-floor
WALL_T = 0.15        # wall thickness (bata ringan 10 cm + plaster)
SLAB_T = 0.12
COL = 0.25           # column size (sized for a future 3rd floor: 0.30 at ground)
N_LEVELS = 2

XA0, XA1 = SIDE, SIDE + BAND                    # band A (left)
XC0, XC1 = XA1, XA1 + COR                       # corridor
XB0, XB1 = XC1, XC1 + BAND                      # band B (right)
assert abs(XB1 + SIDE - LAND_W) < 1e-9

GRID_X = [XA0, XA1, XB0, XB1]
GRID_Y = [Y0 + i * MOD for i in range(N_MOD + 1)]


def rooms(level):
    """Rooms on a level (1 = ground). Each: id, band, y0, width (along y), kind."""
    out = []
    for i in range(N_MOD):
        out.append(dict(id=f"{level}A{i+1}", band="A", y0=Y0 + i * MOD, w=MOD, kind="sewa"))
    if level == 1:
        out.append(dict(id="P", band="B", y0=Y0, w=2 * MOD, kind="pengelola"))
        out.append(dict(id="T", band="B", y0=Y0 + 2 * MOD, w=MOD, kind="tangga"))
        start, n = 3, 1
    else:
        out.append(dict(id=f"{level}B1", band="B", y0=Y0, w=MOD, kind="sewa"))
        out.append(dict(id=f"{level}B2", band="B", y0=Y0 + MOD, w=MOD, kind="sewa"))
        out.append(dict(id="T", band="B", y0=Y0 + 2 * MOD, w=MOD, kind="tangga"))
        start, n = 3, 3
    for k, i in enumerate(range(start, N_MOD)):
        out.append(dict(id=f"{level}B{n+k}", band="B", y0=Y0 + i * MOD, w=MOD, kind="sewa"))
    return out


def rental_rooms():
    return [r for lv in range(1, N_LEVELS + 1) for r in rooms(lv) if r["kind"] == "sewa"]


# Parking in the front yard (x0, y0, w, d)
CAR_BAYS = [(8.75, 0.5, 2.5, 5.0), (11.25, 0.5, 2.5, 5.0)]
ENTRY_PATH = (XC0, 0.0, COR, Y0)
MOTOR_W, MOTOR_D = 0.8, 2.0
MOTOR_SLOTS = ([(0.5 + i * MOTOR_W, 0.5, MOTOR_W, MOTOR_D) for i in range(6)] +
               [(0.5 + i * MOTOR_W, 3.5, MOTOR_W, MOTOR_D) for i in range(6)])

# Areas / ratios
FOOTPRINT = (XB1 - XA0) * L
GFA = FOOTPRINT * N_LEVELS
LAND = LAND_W * LAND_D
KDB = FOOTPRINT / LAND
KLB = GFA / LAND
ROOM_AREA = BAND * MOD
BATH_AREA = BATH_W * BATH_D

if __name__ == "__main__":
    print("rental rooms:", len(rental_rooms()))
    print(f"footprint {FOOTPRINT:.1f} m2  GFA {GFA:.1f} m2  KDB {KDB:.1%}  KLB {KLB:.2f}")
    print("motor slots:", len(MOTOR_SLOTS))
