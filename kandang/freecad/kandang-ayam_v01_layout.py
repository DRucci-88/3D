# Shared layout data for the multi-tier chicken coop (kandang ayam bertingkat) v01.
# Used by kandang/freecad/kandang-ayam_v01.py (FreeCAD model) and kandang/freecad/kandang-ayam_v01_plans.py (2D drawings).
#
# Units: mm and degrees. Global frame: plot SW corner = origin, X along the 15 m plot length,
# Y across the 8 m plot width, Z up, natural ground at Z = 0.
#
# Building (local x from the west outer face):
#   wall | end aisle | LAYER cage rows | cross aisle | partition | SERVICE HUB | partition |
#   cross aisle | BROILER cage rows | end aisle | wall
# Across (local y from the south outer face):
#   wall | gap | row S (single) | aisle 1 | double row (D1 back-to-back D2) | aisle 2 | row N (single) | gap | wall
import math

PARAMS = [  # alias, value, unit, note (Bahasa Indonesia, shown in the Params sheet)
    ("plot_l", 15000, "mm", "Panjang lahan (sumbu X)"),
    ("plot_w", 8000, "mm", "Lebar lahan (sumbu Y)"),
    ("bld_x", 1000, "mm", "Jarak bangunan dari batas barat lahan"),
    ("floor_z", 300, "mm", "Peil lantai kandang di atas tanah"),
    ("wall_t", 100, "mm", "Tebal dinding bata ringan"),
    ("knee_h", 600, "mm", "Tinggi dinding rendah keliling (di atasnya kawat + tirai)"),
    ("eave_h", 2800, "mm", "Tinggi tepi atap dari lantai"),
    ("roof_pitch", 20, "deg", "Kemiringan atap"),
    ("roof_oh", 700, "mm", "Overstek atap samping"),
    ("gable_oh", 400, "mm", "Overstek atap di ujung"),
    ("mon_half", 800, "mm", "Setengah lebar atap monitor (ventilasi bubungan)"),
    ("mon_gap", 400, "mm", "Tinggi celah ventilasi atap monitor"),
    ("end_aisle", 700, "mm", "Lorong ujung (putar balik)"),
    ("cross_aisle", 900, "mm", "Lorong melintang dekat ruang servis"),
    ("hub_l", 2200, "mm", "Panjang ruang servis tengah"),
    ("mod_l", 1200, "mm", "Panjang satu modul sangkar"),
    ("n_mod", 3, "", "Jumlah modul per baris"),
    ("cell_l", 400, "mm", "Lebar satu petak sangkar petelur"),
    ("row_gap", 100, "mm", "Celah dinding ke punggung sangkar"),
    ("cage_d", 450, "mm", "Kedalaman sangkar"),
    ("trough_w", 200, "mm", "Zona depan sangkar: tempat pakan + talang telur"),
    ("aisle_w", 1300, "mm", "Lebar lorong kerja (troli, vaksinasi)"),
    ("tier_n", 3, "", "Jumlah tingkat sangkar"),
    ("tier_z0", 400, "mm", "Tinggi lantai sangkar tingkat 1 dari lantai"),
    ("tier_pitch", 560, "mm", "Jarak antar tingkat"),
    ("cage_h", 420, "mm", "Tinggi sangkar (depan)"),
    ("egg_slope", 8, "deg", "Kemiringan lantai sangkar petelur (telur menggelinding)"),
    ("door_w", 900, "mm", "Lebar pintu dalam"),
    ("door_h", 2000, "mm", "Tinggi pintu"),
    ("hub_door_w", 1000, "mm", "Lebar pintu masuk utama"),
    ("harvest_door_w", 1200, "mm", "Lebar pintu panen broiler / keluar kotoran"),
    ("tank_stand_h", 1900, "mm", "Tinggi dudukan toren"),
    ("tray_z", 2550, "mm", "Tinggi rak kabel (provisi IoT + lampu) dari lantai"),
    ("hens_per_cell", 4, "", "Ayam petelur per petak"),
    ("broilers_per_mod", 8, "", "Broiler per modul per tingkat (panen 2 kg, 30 kg/m2)"),
]

DERIVED = [  # alias, expression over other aliases, note
    ("bld_l", "4 * wall_t + 2 * end_aisle + 2 * n_mod * mod_l + 2 * cross_aisle + hub_l", "Panjang bangunan"),
    ("bld_w", "2 * wall_t + 2 * row_gap + 4 * (cage_d + trough_w) + 2 * aisle_w", "Lebar bangunan"),
    ("bld_y", "(plot_w - bld_w) / 2", "Jarak bangunan dari batas selatan lahan"),
]


def defaults():
    return {a: v for a, v, _, _ in PARAMS}


def layout(p=None):
    """Return every station of the coop in global coordinates (mm)."""
    p = dict(defaults() if p is None else p)
    for a, expr, _ in DERIVED:
        p[a] = eval(expr, {"__builtins__": {}}, p)
    g = dict(p)
    wt, ea, ca, hub = p["wall_t"], p["end_aisle"], p["cross_aisle"], p["hub_l"]
    rows = p["n_mod"] * p["mod_l"]
    X0, Y0, Z0 = p["bld_x"], p["bld_y"], p["floor_z"]
    L, W = p["bld_l"], p["bld_w"]
    g.update(X0=X0, Y0=Y0, Z0=Z0, X1=X0 + L, Y1=Y0 + W, L=L, W=W)

    # ---- stations along X (global)
    x = X0 + wt
    st = {}
    for key, ln in (("layer_end", ea), ("layer_rows", rows), ("layer_cross", ca), ("part_w", wt), ("hub", hub),
                    ("part_e", wt), ("broiler_cross", ca), ("broiler_rows", rows), ("broiler_end", ea)):
        st[key] = (x, x + ln)
        x += ln
    g["st"] = st

    # ---- faces across Y: (name, y_back, d) d = direction from cage back to its front (aisle side)
    cd, tw, aw = p["cage_d"], p["trough_w"], p["aisle_w"]
    y = Y0 + wt + p["row_gap"]
    faces = [("S", y, +1)]
    y += cd + tw
    aisle1 = (y, y + aw)
    y += aw
    yc = y + tw + cd                      # shared back of the double row
    faces += [("D1", yc, -1), ("D2", yc, +1)]
    y = yc + cd + tw
    aisle2 = (y, y + aw)
    y += aw
    faces.append(("N", y + tw + cd, -1))
    g["faces"] = faces
    g["aisles"] = [aisle1, aisle2]
    g["aisle_c"] = [(a + b) / 2 for a, b in g["aisles"]]
    g["y_center"] = yc

    # ---- zones: kind, x0, x1 of cage rows, hub-side x end, far-end x, sign toward far end
    lr, br = st["layer_rows"], st["broiler_rows"]
    g["zones"] = [
        dict(kind="layer", name="Petelur", x0=lr[0], x1=lr[1], hub_x=lr[1], far_x=lr[0], s=-1,
             cross=st["layer_cross"], end=st["layer_end"]),
        dict(kind="broiler", name="Broiler", x0=br[0], x1=br[1], hub_x=br[0], far_x=br[1], s=+1,
             cross=st["broiler_cross"], end=st["broiler_end"]),
    ]

    # ---- tiers (global Z of each cage floor at its front)
    g["tiers"] = [Z0 + p["tier_z0"] + i * p["tier_pitch"] for i in range(int(p["tier_n"]))]

    # ---- roof profile (relative to the south outer wall line, y measured from Y0)
    t = math.tan(math.radians(p["roof_pitch"]))
    E = Z0 + p["eave_h"]
    yu = W / 2 - p["mon_half"]            # outer edge of the monitor roof
    yl = yu + 300                         # lower roof runs 300 under the monitor
    zu = E + t * yu + p["mon_gap"]
    g["roof"] = dict(t=t, E=E, yu=yu, yl=yl, zu=zu, zr=zu + t * p["mon_half"], zl=E + t * yl)

    # ---- capacity
    cells = int(p["n_mod"] * p["mod_l"] // p["cell_l"])
    g["cap_layer"] = len(faces) * int(p["tier_n"]) * cells * int(p["hens_per_cell"])
    g["cap_broiler"] = len(faces) * int(p["tier_n"]) * int(p["n_mod"]) * int(p["broilers_per_mod"])
    g["cells_per_row"] = cells
    return g


if __name__ == "__main__":
    g = layout()
    print("bangunan", g["L"], "x", g["W"], "di", g["X0"], g["Y0"])
    print("faces", g["faces"], "aisles", g["aisles"])
    print("tiers", g["tiers"], "roof", g["roof"])
    print("kapasitas petelur", g["cap_layer"], "broiler", g["cap_broiler"])
