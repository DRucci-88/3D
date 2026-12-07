# Shared layout data for the pig barn v01 (kandang babi) on a 30 x 30 m plot.
# Used by kandang-babi_v01.py (FreeCAD model) and kandang-babi_v01_plans.py (2D drawings).
# All values in METRES. Origin = south-west corner of the plot, x = east, y = north, z = up.
#
# Herd: farrow-to-finish unit for 12 sows + 2 boars (rule of thumb: 2.2 litters/sow/yr, 10 weaned/litter
# -> ~264 fatteners/yr). Pen areas follow common Indonesian / FAO guidance (see notes/kandang-babi-v01.md).

PLOT = 30.0
FENCE_H = 1.8

# ---------------------------------------------------------------- main barn
BX0, BX1 = 1.5, 23.5          # outer faces of the end walls
BY0, BY1 = 8.0, 20.0          # outer faces of the side walls
WT = 0.15                     # wall thickness
Z0 = 0.30                     # floor level (peil) above ground
KNEE = 1.0                    # knee wall height above floor
EAVE = 3.30                   # eave height above ground (top of side wall)
PITCH = 20.0                  # roof pitch, degrees
OVH_SIDE, OVH_END = 1.0, 0.6  # roof overhangs
MON_W, MON_GAP = 2.2, 0.40    # monitor (ridge vent) cap width and opening height
N_BAYS = 8                    # column bays along the barn

IX0, IX1 = BX0 + WT, BX1 - WT  # interior
IY0, IY1 = BY0 + WT, BY1 - WT

# rows across the barn (y): alley | pens | central feed aisle | pens | alley
ALLEY = 0.90                  # outer service / manure alley (with gutter)
PEN_D = 4.20                  # pen depth (front gate to rear wall)
AISLE = 1.50                  # central feeding aisle
S_REAR, S_FRONT = IY0 + ALLEY, IY0 + ALLEY + PEN_D           # south row 9.05 .. 13.25
N_FRONT, N_REAR = S_FRONT + AISLE, S_FRONT + AISLE + PEN_D   # north row 14.75 .. 18.95
AISLE_C = (S_FRONT + N_FRONT) / 2

PART_T = 0.10                 # pen partition (masonry) thickness
TROUGH_W = 0.40
GUTTER_W = 0.30

# ROWS: name -> (y_front, direction from front to rear)
ROWS = {"utara": (N_FRONT, +1), "selatan": (S_FRONT, -1)}


def _split(x0, x1, n):
    w = (x1 - x0) / n
    return [(x0 + i * w, x0 + (i + 1) * w) for i in range(n)]


# PENS: (code, row, kind, x0, x1, head, label)
PENS = []
_n = [("PJ", "boar", 2, IX0, IX0 + 5.0, 1, "Pejantan"),
      ("BT", "gest", 3, IX0 + 5.0, IX0 + 14.0, 4, "Induk kering/bunting"),
      ("BR", "farrow", 4, IX0 + 14.0, IX1, 1, "Beranak (farrowing)")]
_s = [("PG", "finish", 6, IX0, IX1 - 5.0, 12, "Pembesaran-penggemukan"),
      ("SP", "nursery", 2, IX1 - 5.0, IX1, 15, "Sapih (nursery)")]
for row, spec in (("utara", _n), ("selatan", _s)):
    for code, kind, n, xa, xb, head, label in spec:
        for i, (a, b) in enumerate(_split(xa, xb, n)):
            PENS.append(dict(code=f"{code}{i + 1}", row=row, kind=kind, x0=a, x1=b, head=head, label=label))

PART_H = {"boar": 1.20, "gest": 1.00, "farrow": 1.00, "finish": 1.00, "nursery": 0.90}
NIPPLE_Z = {"boar": 0.75, "gest": 0.75, "farrow": 0.70, "finish": 0.60, "nursery": 0.40}

# ---------------------------------------------------------------- site elements (x0, y0, x1, y1)
SITE = {
    "ramp": (1.2, 0.25, 3.4, 4.2),          # pig loading ramp at the fence (truck stays outside)
    "feed": (4.5, 1.0, 9.3, 5.6),           # feed store (gudang pakan)
    "gate": (10.0, 0.0, 14.0, 0.0),         # main gate
    "dip": (10.0, 0.6, 14.0, 4.6),          # vehicle wheel dip
    "office": (15.0, 1.0, 21.5, 5.6),       # office + changing / shower (dirty -> clean)
    "tower": (22.6, 2.0, 24.6, 4.0),        # water tower 2 x 1000 L
    "genset": (26.0, 1.8, 29.2, 4.8),       # genset (biogas) + panel
    "pit": (24.7, 12.4, 26.9, 15.6),        # manure collection pit (bak penampung)
    "digester": (27.75, 11.0, 1.75),        # fixed-dome biogas digester: cx, cy, r
    "outlet": (26.2, 6.6, 29.4, 8.6),       # digester outlet / expansion chamber
    "compost": (24.6, 16.6, 29.6, 21.6),    # roofed solid separator + compost house
    "pond": (24.6, 23.0, 29.6, 29.5),       # effluent stabilisation ponds (2 cells)
    "quar": (1.0, 22.5, 8.0, 28.5),         # quarantine / isolation shed (new stock, sick pigs)
    "mort": (10.0, 26.6, 12.0, 28.6),       # carcass disposal pit
    "apron": (0.6, 6.2, 24.4, 21.4),        # concrete apron + perimeter road
}

PARAMS = [
    ("lahan", PLOT, "m", "sisi lahan persegi"),
    ("kandang_p", BX1 - BX0, "m", "panjang kandang utama (timur-barat)"),
    ("kandang_l", BY1 - BY0, "m", "lebar kandang utama"),
    ("peil_lantai", Z0, "m", "tinggi lantai dari tanah"),
    ("dinding_rendah", KNEE, "m", "tinggi dinding bata di atas lantai"),
    ("tinggi_listplang", EAVE, "m", "tinggi tepi atap dari tanah"),
    ("kemiringan_atap", PITCH, "deg", "sudut atap"),
    ("kedalaman_pen", PEN_D, "m", "dari pintu depan ke dinding belakang"),
    ("lebar_lorong_pakan", AISLE, "m", "lorong tengah"),
    ("lebar_lorong_kotoran", ALLEY, "m", "lorong belakang + selokan"),
    ("induk", 12, "ekor", "kapasitas induk"),
    ("pejantan", 2, "ekor", ""),
]


def roof_z(y):
    """Underside of the main roof sheet at y (gable, ridge on the barn centreline)."""
    import math
    yc = (BY0 + BY1) / 2
    return EAVE + ((BY1 - BY0) / 2 - abs(y - yc)) * math.tan(math.radians(PITCH))


def capacity():
    out = {}
    for p in PENS:
        a = (p["x1"] - p["x0"] - PART_T) * (PEN_D - 0.1)
        out.setdefault(p["kind"], [0, 0, 0.0])
        out[p["kind"]][0] += 1
        out[p["kind"]][1] += p["head"]
        out[p["kind"]][2] = a / p["head"]
    return out
