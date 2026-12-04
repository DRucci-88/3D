"""2D schematic drawings for the kost concept v01 (site plan, floor plans, cross section).
Run with normal Python:  python scripts/kost_konsep_v01_plans.py
Writes PNGs to images/kost/ as kost_konsep_v01_<view>_<date>.png
"""
import sys, os, datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Arc, FancyArrow, Polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kost_konsep_v01_layout as K

DATE = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
EXP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "images", "kost")
INK = "#222222"
WIN = "#2b8cc4"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})


def fig_ax(w=8.5, h=13):
    f, ax = plt.subplots(figsize=(w, h))
    ax.set_aspect("equal"); ax.axis("off")
    return f, ax


def rect(ax, x, y, w, d, **kw):
    kw.setdefault("fill", False); kw.setdefault("lw", 0.8); kw.setdefault("ec", INK)
    ax.add_patch(Rectangle((x, y), w, d, **kw))


def dim(ax, x0, y0, x1, y1, text, off=0.0, horiz=True):
    if horiz:
        y = y0 + off
        ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", lw=0.6, color="#555"))
        ax.text((x0 + x1) / 2, y + 0.15, text, ha="center", va="bottom", fontsize=7, color="#444")
    else:
        x = x0 + off
        ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<->", lw=0.6, color="#555"))
        ax.text(x - 0.15, (y0 + y1) / 2, text, ha="right", va="center", rotation=90, fontsize=7, color="#444")


def north(ax, x, y):
    ax.add_patch(FancyArrow(x, y, 0, -1.2, width=0.12, head_width=0.5, head_length=0.5, color=INK))
    ax.text(x, y + 0.3, "U (asumsi)", ha="center", fontsize=7)


def flip(ax):
    # road at the bottom of the sheet: y grows upwards = towards the back of the plot
    pass


def site_plan():
    f, ax = fig_ax(8.5, 14)
    # road
    rect(ax, -3, -K.ROAD_W, K.LAND_W + 6, K.ROAD_W, fill=True, fc="#d9d9d9", ec="none")
    ax.text(K.LAND_W / 2, -K.ROAD_W / 2, f"JALAN (asumsi lebar {K.ROAD_W:.0f} m)", ha="center", va="center", fontsize=9)
    # land
    rect(ax, 0, 0, K.LAND_W, K.LAND_D, lw=1.6, ls="-.", ec="#b03a2e")
    # GSB line
    ax.plot([0, K.LAND_W], [K.GSB, K.GSB], ls="--", lw=0.8, color="#b03a2e")
    ax.text(K.LAND_W + 0.2, K.GSB, f"GSB {K.GSB:.0f} m", va="center", fontsize=7, color="#b03a2e")
    # green / gravel
    rect(ax, 0, K.Y0 + K.L, K.LAND_W, K.BACK, fill=True, fc="#cfe8c4", ec="none")
    for x in (0, K.XB1):
        rect(ax, x, K.Y0, K.SIDE, K.L, fill=True, fc="#e8efd9", ec="none")
    # building
    rect(ax, K.XA0, K.Y0, K.XB1 - K.XA0, K.L, fill=True, fc="#f3ead8", lw=1.4)
    rect(ax, K.XC0, K.Y0, K.COR, K.L, fill=True, fc="#fbf7ee", lw=0.6, ls=":")
    ax.text((K.XA0 + K.XA1) / 2, K.Y0 + K.L / 2, "BLOK A\n7 kamar/lantai", ha="center", va="center", fontsize=9, rotation=90)
    ax.text((K.XB0 + K.XB1) / 2, K.Y0 + K.L / 2 + 3, "BLOK B\npengelola + tangga\n+ kamar", ha="center", va="center", fontsize=9, rotation=90)
    ax.text(K.XC0 + K.COR / 2, K.Y0 + K.L / 2, "koridor + skylight", ha="center", va="center", rotation=90, fontsize=7)
    # parking
    for (x, y, w, d) in K.CAR_BAYS:
        rect(ax, x, y, w, d, lw=0.8)
        ax.text(x + w / 2, y + d / 2, "MOBIL", ha="center", va="center", rotation=90, fontsize=7)
    for (x, y, w, d) in K.MOTOR_SLOTS:
        rect(ax, x, y, w, d, lw=0.5, ec="#555")
    ax.text(3.0, 3.0, f"PARKIR MOTOR  {len(K.MOTOR_SLOTS)} unit", ha="center", va="center", fontsize=7,
            bbox=dict(fc="white", ec="none", pad=1))
    x, y, w, d = K.ENTRY_PATH
    rect(ax, x, y, w, d, fill=True, fc="#efe3c8", ec="none")
    ax.annotate("MASUK", (x + w / 2, K.Y0 - 0.2), (x + w / 2, -0.8), ha="center",
                arrowprops=dict(arrowstyle="->", lw=1.2), fontsize=8, weight="bold")
    ax.add_patch(Rectangle((6.15, 4.6), 0.6, 0.6, fc="#9fc5e8", ec=INK, lw=0.5))
    ax.text(5.9, 4.9, "kolam/tanaman\n(penahan qi)", ha="right", va="center", fontsize=6)
    ax.text(K.LAND_W / 2, K.Y0 + K.L + K.BACK / 2,
            "TAMAN BELAKANG: resapan, septic/IPAL, toren, jemuran", ha="center", va="center", fontsize=7)
    ax.text(0.62, K.Y0 + 2, "celah cahaya\n& ventilasi", rotation=90, ha="center", va="bottom", fontsize=6)
    # dims
    dim(ax, 0, K.LAND_D, K.LAND_W, K.LAND_D, f"{K.LAND_W:.0f} m", off=0.6)
    dim(ax, 0, 0, 0, K.LAND_D, f"{K.LAND_D:.0f} m", off=-0.9, horiz=False)
    dim(ax, 0, 0, 0, K.Y0, f"{K.Y0:.0f} m", off=-0.3, horiz=False)
    dim(ax, 0, K.Y0, 0, K.Y0 + K.L, f"{K.L:.0f} m", off=-0.3, horiz=False)
    dim(ax, 0, K.Y0 + K.L, 0, K.LAND_D, f"{K.BACK:.0f}", off=-0.3, horiz=False)
    xs = [0, K.XA0, K.XA1, K.XB0, K.XB1, K.LAND_W]
    for a, b in zip(xs, xs[1:]):
        dim(ax, a, K.Y0 + K.L, b, K.Y0 + K.L, f"{b - a:.2f}".rstrip("0").rstrip("."), off=-1.0)
    north(ax, K.LAND_W + 1.5, K.LAND_D - 0.5)
    ax.text(0, -K.ROAD_W - 1.2,
            f"Luas tanah {K.LAND:.0f} m²  |  Tapak bangunan {K.FOOTPRINT:.1f} m² (KDB {K.KDB:.1%})  |  "
            f"Luas lantai 2 lt {K.GFA:.0f} m² (KLB {K.KLB:.2f})".replace(".", ","), fontsize=8)
    ax.set_title("SITE PLAN – Kost 14 × 30 m (skematik)", fontsize=12, weight="bold", loc="left")
    ax.set_xlim(-3.5, K.LAND_W + 3.5); ax.set_ylim(-K.ROAD_W - 1.8, K.LAND_D + 1.6)
    return save(f, "site-plan")


def door(ax, xw, y, band):
    """door leaf (0.8) in corridor wall at x=xw starting at y, opening into the room."""
    s = -1 if band == "A" else 1
    ax.plot([xw, xw - s * 0.8 * (-1)], [y, y], color=INK, lw=0.6) if False else None
    ax.plot([xw, xw + (-0.8 if band == "A" else 0.8)], [y, y], color=INK, lw=0.7)
    ax.add_patch(Arc((xw, y), 1.6, 1.6, theta1=(90 if band == "A" else 0), theta2=(180 if band == "A" else 90),
                     lw=0.5, color=INK))
    ax.plot([xw, xw], [y, y + 0.8], color="white", lw=2.6, solid_capstyle="butt", zorder=4)


def window(ax, x0, y0, x1, y1):
    ax.plot([x0, x1], [y0, y1], color="white", lw=2.6, solid_capstyle="butt", zorder=4)
    ax.plot([x0, x1], [y0, y1], color=WIN, lw=1.6, solid_capstyle="butt", zorder=5)


def floor_plan(lv):
    f, ax = fig_ax(8.5, 13.5)
    T = K.WALL_T * 18  # line weight for walls (pt) approx
    Yend = K.Y0 + K.L
    rect(ax, K.XC0, K.Y0, K.COR, K.L, fill=True, fc="#f7f3ea", ec="none")
    if lv > 1:
        ax.add_patch(Rectangle((K.XC0 + 0.4, K.Y0 + 1), K.COR - 0.8, K.L - 2, fill=False, ls=":", ec="#888", lw=0.6))
        ax.text(K.XC0 + K.COR / 2, K.Y0 + 10.5, "skylight di atas koridor", rotation=90, ha="center", va="center",
                fontsize=6, color="#777")
    walls = []
    for (x0, x1) in ((K.XA0, K.XA1), (K.XB0, K.XB1)):
        walls += [((x0, K.Y0), (x1, K.Y0)), ((x0, Yend), (x1, Yend))]
    for r in K.rooms(lv):
        A = r["band"] == "A"
        y0, y1 = r["y0"], r["y0"] + r["w"]
        xe, xc = (K.XA0, K.XA1) if A else (K.XB1, K.XB0)
        x0, x1 = (K.XA0, K.XA1) if A else (K.XB0, K.XB1)
        walls.append(((xe, y0), (xe, y1)))
        if y1 < Yend - 1e-6:
            walls.append(((x0, y1), (x1, y1)))
        cx = (x0 + x1) / 2
        if r["kind"] == "tangga":
            n = 17
            for i in range(n + 1):
                xx = K.XB0 + 0.15 + i * 0.25
                ax.plot([xx, xx], [y0 + 0.2, y0 + 1.3], color="#666", lw=0.4)
            ax.annotate("", (K.XB0 + 4.3, y0 + 0.75), (K.XB0 + 0.3, y0 + 0.75),
                        arrowprops=dict(arrowstyle="->", lw=0.7))
            ax.text(cx, y0 + 2.2, ("TANGGA\n(naik ke lantai 2)" if lv == 1 else "TANGGA\n(naik ke roof deck / lt 3 nanti)"), ha="center", va="center", fontsize=6.5)
            window(ax, xe, y0 + 0.9, xe, y0 + 2.1)
            continue
        walls.append(((xc, y0), (xc, y1)))
        xb = xc - K.BATH_D if A else xc + K.BATH_D
        walls.append(((xb, y0), (xb, y0 + K.BATH_W)))
        walls.append(((min(xb, xc), y0 + K.BATH_W), (max(xb, xc), y0 + K.BATH_W)))
        rect(ax, min(xb, xc), y0, K.BATH_D, K.BATH_W, fill=True, fc="#dcebf5", ec="none")
        ax.text((xb + xc) / 2, y0 + 0.75, "KM", ha="center", va="center", fontsize=6)
        door(ax, xc, y0 + K.BATH_W + 0.15, r["band"])
        window(ax, xc, y0 + 0.5, xc, y0 + 1.0)              # bath vent to corridor (front)
        if r["kind"] == "pengelola":
            window(ax, xe, y0 + 1.0, xe, y0 + 2.5); window(ax, xe, y0 + 3.5, xe, y0 + 5.0)
            ax.text(cx + (0.4 if not A else -0.4), y0 + 3.6, "KAMAR\nPENGELOLA\n6,0 × 4,75 m\n+ KM + pantry",
                    ha="center", va="center", fontsize=7, weight="bold")
        else:
            wy = y0 + (r["w"] - 1.5) / 2 + 0.3
            window(ax, xe, wy, xe, wy + 1.5)
            area = K.BAND * r["w"]
            ax.text(cx + (-0.35 if A else 0.35), y0 + 2.0, f"{r['id']}\n{area:.1f} m²".replace(".", ","), ha="center", va="center",
                    fontsize=7, weight="bold")
            # bed + desk hint
            bx = K.XA0 + 0.1 if A else K.XB1 - 2.1
            rect(ax, bx, y1 - 1.3, 2.0, 1.2, lw=0.4, ec="#999")
    # front/back end-wall windows
    for band in "AB":
        xs = K.XA0 + 1.2 if band == "A" else K.XB1 - 2.7
        window(ax, xs, K.Y0, xs + 1.5, K.Y0)
        xs = K.XA0 + 1.0 if band == "A" else K.XB1 - 2.2
        window(ax, xs, Yend, xs + 1.2, Yend)
    for (a, b) in walls:
        ax.plot([a[0], b[0]], [a[1], b[1]], color=INK, lw=T, solid_capstyle="projecting", zorder=3)
    for gx in K.GRID_X:
        for gy in K.GRID_Y:
            ax.add_patch(Rectangle((gx - K.COL / 2, gy - K.COL / 2), K.COL, K.COL, fc=INK, ec=INK, zorder=6))
    # grid bubbles
    for i, gx in enumerate(K.GRID_X):
        ax.plot([gx, gx], [Yend + 0.3, Yend + 1.0], color="#999", lw=0.4)
        ax.add_patch(plt.Circle((gx, Yend + 1.3), 0.3, fill=False, lw=0.6))
        ax.text(gx, Yend + 1.3, "ABCD"[i], ha="center", va="center", fontsize=6)
    for j, gy in enumerate(K.GRID_Y):
        ax.plot([K.XA0 - 1.0, K.XA0 - 0.3], [gy, gy], color="#999", lw=0.4)
        ax.add_patch(plt.Circle((K.XA0 - 1.3, gy), 0.3, fill=False, lw=0.6))
        ax.text(K.XA0 - 1.3, gy, str(j + 1), ha="center", va="center", fontsize=6)
    ax.text(K.XC0 + K.COR / 2, K.Y0 + 3, "KORIDOR 2,0 m", rotation=90, ha="center", va="center", fontsize=7)
    if lv == 1:
        ax.annotate("MASUK", (K.XC0 + 1, K.Y0 + 0.1), (K.XC0 + 1, K.Y0 - 1.3), ha="center",
                    arrowprops=dict(arrowstyle="->", lw=1.1), fontsize=8, weight="bold")
        ax.text(K.XC0 + 1, Yend + 0.5, "pintu belakang\n(jalur darurat)", ha="center", va="bottom", fontsize=6)
    else:
        ax.text(K.XC0 + 1, K.Y0 - 0.6, "balkon/ujung koridor", ha="center", fontsize=6)
    dim(ax, K.XA0, K.Y0, K.XA1, K.Y0, "4,75", off=-2.0)
    dim(ax, K.XA1, K.Y0, K.XB0, K.Y0, "2,0", off=-2.0)
    dim(ax, K.XB0, K.Y0, K.XB1, K.Y0, "4,75", off=-2.0)
    dim(ax, K.XB1, K.Y0, K.XB1, K.Y0 + K.MOD, "3,0", off=1.0, horiz=False)
    dim(ax, K.XB1, K.Y0, K.XB1, Yend, "21,0 m", off=1.8, horiz=False)
    n_rent = sum(1 for r in K.rooms(lv) if r["kind"] == "sewa")
    ax.set_title(f"DENAH LANTAI {lv} – {n_rent} kamar sewa" + (" + kamar pengelola" if lv == 1 else ""),
                 fontsize=12, weight="bold", loc="left")
    ax.text(K.XA0 - 1.6, K.Y0 - 3.0, "Garis biru = jendela.  Setiap kamar: KM dalam (1,5 × 1,5 m) di sisi koridor, "
            "jendela besar di belakang\n(ke celah samping), bovenlicht + jendela KM di depan (koridor) "
            "= ventilasi silang.", fontsize=7)
    ax.set_xlim(K.XA0 - 2.0, K.XB1 + 2.4); ax.set_ylim(K.Y0 - 3.4, Yend + 2.0)
    return save(f, f"denah-lantai{lv}")


def section():
    f, ax = fig_ax(10, 5.2)
    H = K.FLOOR_H
    ax.plot([-1, K.LAND_W + 1], [0, 0], color=INK, lw=1.2)
    for x in (0, K.LAND_W):
        ax.plot([x, x], [0, 2 * H + 1], color="#b03a2e", ls="-.", lw=0.8)
    ax.text(0, 2 * H + 1.2, "batas tanah", fontsize=6, color="#b03a2e")
    for lv in range(2):
        z = lv * H
        for (x0, x1) in ((K.XA0, K.XA1), (K.XB0, K.XB1)):
            rect(ax, x0, z, x1 - x0, H, fill=True, fc="#f3ead8", lw=1.0)
            ax.text((x0 + x1) / 2, z + H / 2, "kamar", ha="center", va="center", fontsize=7)
            bx = x1 - K.BATH_D if x0 == K.XA0 else x0
            rect(ax, bx, z, K.BATH_D, 2.6, fill=True, fc="#dcebf5", lw=0.4)
        rect(ax, K.XA0, z + H - K.SLAB_T, K.XB1 - K.XA0, K.SLAB_T, fill=True, fc="#999", ec="none")
    ax.add_patch(Polygon([[K.XA0 - 0.6, 2 * H], [K.XA1, 2 * H + 0.9], [K.XA1, 2 * H]], fc="#cccccc", ec=INK, lw=0.6))
    ax.add_patch(Polygon([[K.XB1 + 0.6, 2 * H], [K.XB0, 2 * H + 0.9], [K.XB0, 2 * H]], fc="#cccccc", ec=INK, lw=0.6))
    rect(ax, K.XC0, 2 * H + 0.6, K.COR, 0.08, fill=True, fc=WIN, ec="none")
    ax.text(K.XC0 + 1, 2 * H + 0.9, "skylight +\nventilasi atap\n(atap baja ringan\nsementara)", ha="center", fontsize=6)
    rect(ax, K.XA0, 2 * H, K.XB1 - K.XA0, H, ls="--", lw=0.8, ec="#2b6cb0")
    ax.text(K.LAND_W / 2, 2 * H + 1.9, "ekspansi lantai 3 (kolom & pondasi disiapkan)", ha="center", fontsize=7,
            color="#2b6cb0")
    # airflow arrows
    for z in (1.6, H + 1.6):
        ax.annotate("", (K.XA1 - 0.2, z), (0.1, z), arrowprops=dict(arrowstyle="->", color="#3a8d3a", lw=1.2))
        ax.annotate("", (K.LAND_W - 0.1, z), (K.XB0 + 0.2, z), arrowprops=dict(arrowstyle="->", color="#3a8d3a", lw=1.2))
        if z > H:  # stack effect only from the upper corridor (ground corridor is covered by the lt 2 slab)
            ax.annotate("", (K.XC0 + 1, 2 * H + 0.5), (K.XC0 + 1, z), arrowprops=dict(arrowstyle="->", color="#3a8d3a", lw=0.8, ls=":"))
    ax.text(0.1, 0.3, "celah\n1,25 m", fontsize=6)
    ax.text(K.LAND_W - 1.15, 0.3, "celah\n1,25 m", fontsize=6)
    ax.text(K.LAND_W + 1.2, H / 2, f"lt 1\n{H:.1f} m", fontsize=7, va="center")
    ax.text(K.LAND_W + 1.2, 1.5 * H, f"lt 2\n{H:.1f} m", fontsize=7, va="center")
    ax.set_title("POTONGAN MELINTANG A–A (skematik): cahaya & ventilasi silang", fontsize=11, weight="bold", loc="left")
    ax.set_xlim(-1.5, K.LAND_W + 3); ax.set_ylim(-0.5, 3 * H + 0.8)
    return save(f, "potongan")


def save(f, name):
    p = os.path.join(EXP, f"kost_konsep_v01_{name}_{DATE}.png")
    f.savefig(p, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(f)
    print(p)
    return p


if __name__ == "__main__":
    site_plan(); floor_plan(1); floor_plan(2); section()
