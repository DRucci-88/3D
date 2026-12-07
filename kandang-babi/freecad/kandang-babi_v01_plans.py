# 2D drawings for the pig barn v01: dimensioned site plan (denah tapak), barn plan (denah kandang)
# and cross section (potongan). Run with the user's Python (matplotlib):
#   python C:\le\3d\kandang-babi\freecad\kandang-babi_v01_plans.py
import math
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
L = {}
exec(open(os.path.join(HERE, "kandang-babi_v01_layout.py"), encoding="utf-8-sig").read(), L)
globals().update({k: v for k, v in L.items() if k.isupper() or k in ("roof_z", "capacity")})
OUT = os.path.join(HERE, "..", "images")
DATE = "2026-12-07"
os.makedirs(OUT, exist_ok=True)

KIND_COL = {"boar": "#d9b8a0", "gest": "#f3d3cf", "farrow": "#f8e6a6", "nursery": "#cfe8d4", "finish": "#f6dcc8"}


def rect(ax, x0, y0, x1, y1, fc, ec="#333", lw=0.6, z=1, **kw):
    ax.add_patch(Rectangle((min(x0, x1), min(y0, y1)), abs(x1 - x0), abs(y1 - y0), fc=fc, ec=ec, lw=lw, zorder=z, **kw))


def dim(ax, a, b, off, vertical=False, txt=None, fs=7):
    t = txt or f"{abs(b - a):.2f}".replace(".", ",")
    if not vertical:
        ax.annotate("", (a, off), (b, off), arrowprops=dict(arrowstyle="<->", lw=0.6, color="#222"), zorder=9)
        ax.text((a + b) / 2, off + 0.12, t, ha="center", va="bottom", fontsize=fs, zorder=9)
    else:
        ax.annotate("", (off, a), (off, b), arrowprops=dict(arrowstyle="<->", lw=0.6, color="#222"), zorder=9)
        ax.text(off - 0.12, (a + b) / 2, t, ha="right", va="center", fontsize=fs, rotation=90, zorder=9)


def label(ax, x, y, t, fs=7, **kw):
    ax.text(x, y, t, ha="center", va="center", fontsize=fs, zorder=10, **kw)


def site_plan():
    fig, ax = plt.subplots(figsize=(13, 13))
    rect(ax, 0, 0, PLOT, PLOT, "#e3efd5", ec="#3d6b35", lw=2.0, z=0)
    a = SITE["apron"]
    rect(ax, a[0], a[1], a[2], a[3], "#dcdad4", ec="#aaa", z=0.5)
    rect(ax, 10.0, 0, 14.0, a[1], "#dcdad4", ec="#aaa", z=0.5)
    rect(ax, a[2], 9.0, 29.7, 21.8, "#dcdad4", ec="#aaa", z=0.5)
    # barn
    rect(ax, BX0, BY0, BX1, BY1, "#ffffff", ec="#222", lw=1.6, z=2)
    rect(ax, IX0, S_FRONT, IX1, N_FRONT, "#eeeae2", ec="none", z=2.1)
    for p in PENS:
        yf, s = ROWS[p["row"]]
        rect(ax, p["x0"], yf, p["x1"], yf + s * PEN_D, KIND_COL[p["kind"]], ec="#555", lw=0.6, z=3)
        label(ax, (p["x0"] + p["x1"]) / 2, yf + s * PEN_D / 2, p["code"], fs=7, weight="bold")
    for row, (yf, s) in ROWS.items():
        y = yf + s * (PEN_D + 0.25)
        rect(ax, IX0, y - 0.15, IX1, y + 0.15, "#7a6a55", ec="none", z=3)
    label(ax, 12.5, AISLE_C, "LORONG PAKAN 1,50", fs=7)
    label(ax, 12.5, BY1 + 0.6, "KANDANG UTAMA 22 × 12 m  (peil +0,30)", fs=8, weight="bold")
    names = {"ramp": "Ramp muat\n(truk di luar)", "feed": "Gudang pakan", "dip": "Celup roda", "office": "Kantor + ganti/\nmandi (kotor→bersih)",
             "tower": "Menara air\n2×1000 L", "genset": "Genset biogas\n+ panel", "pit": "Bak\npenampung",
             "outlet": "Bak outlet", "compost": "Separator +\nrumah kompos", "pond": "Kolam stabilisasi\n(anaerob | aerob)",
             "quar": "Karantina / isolasi", "mort": "Lubang\nbangkai"}
    cols = {"ramp": "#c9c6bf", "feed": "#f0e6cc", "dip": "#9fd0ea", "office": "#f0e6cc", "tower": "#9db7e0", "genset": "#f0e6cc",
            "pit": "#8c7a62", "outlet": "#8c7a62", "compost": "#cbb79a", "pond": "#a9c7c9", "quar": "#e8e2d8", "mort": "#bbb"}
    for k, t in names.items():
        x0, y0, x1, y1 = SITE[k]
        rect(ax, x0, y0, x1, y1, cols[k], ec="#333", lw=0.9, z=2)
        label(ax, (x0 + x1) / 2, (y0 + y1) / 2, t, fs=7)
    cx, cy, r = SITE["digester"]
    ax.add_patch(Circle((cx, cy), r, fc="#c8c6c0", ec="#333", lw=0.9, zorder=2))
    label(ax, cx, cy, "Digester\nbiogas\nØ3,5", fs=7)
    # gate, fence label, flows
    ax.plot([10, 14], [0, 0], color="#c00", lw=3, zorder=4)
    label(ax, 12, -0.6, "GERBANG", fs=8, color="#c00", weight="bold")
    ax.annotate("", (BX0 - 0.2, AISLE_C), (12, 4.8), arrowprops=dict(arrowstyle="->", color="#1565c0", lw=1.2, ls="--",
                connectionstyle="arc3,rad=-0.3"), zorder=8)
    label(ax, 6.5, 6.5, "alur orang: kantor → mandi → bak celup → pintu barat", fs=6.5, color="#1565c0")
    ax.annotate("", (SITE["pit"][0], 14.0), (BX1 + 0.1, 14.0), arrowprops=dict(arrowstyle="->", color="#6d4c41", lw=1.5), zorder=8)
    label(ax, 26.6, 22.3, "alur limbah: selokan → bak → digester → kolam", fs=6.5, color="#6d4c41")
    # dimensions
    dim(ax, 0, PLOT, -1.6, txt="30,00")
    dim(ax, 0, PLOT, -1.6, vertical=True, txt="30,00")
    dim(ax, BX0, BX1, BY0 - 0.9, txt="22,00")
    dim(ax, BY0, BY1, BX0 - 0.6, vertical=True, txt="12,00")
    dim(ax, 0, BY0, 30.9, vertical=True, txt="8,00")
    dim(ax, BY1, PLOT, 30.9, vertical=True, txt="10,00")
    # legend
    leg = [("PJ", "Pejantan 2 × (2,5×4,2)"), ("BT", "Induk kering/bunting 3 pen × 4 ekor"), ("BR", "Beranak 4 pen + crate + kotak hangat"),
           ("SP", "Sapih 2 pen, lantai slat"), ("PG", "Pembesaran-penggemukan 6 pen × 12 ekor")]
    for i, (c, t) in enumerate(leg):
        ax.text(31.2, 26 - i * 0.8, f"{c}  {t}", fontsize=7.5, va="center")
    ax.text(31.2, 27.2, "KODE PEN", fontsize=8, weight="bold")
    ax.text(31.2, 21.0, "U ↑", fontsize=14, weight="bold")
    ax.set_xlim(-2.5, 40); ax.set_ylim(-2.5, 31.5); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Kandang Babi v01 — Denah Tapak 30 × 30 m (satuan m)", fontsize=12, weight="bold")
    p = os.path.join(OUT, f"kandang-babi_v01_denah-tapak_{DATE}.png")
    fig.savefig(p, dpi=150, bbox_inches="tight"); plt.close(fig)
    return p


def barn_plan():
    fig, ax = plt.subplots(figsize=(16, 9.5))
    rect(ax, BX0, BY0, BX1, BY1, "#bdbdbd", ec="#222", lw=1.2, z=1)
    rect(ax, IX0, IY0, IX1, IY1, "#ffffff", ec="none", z=1.1)
    rect(ax, IX0, S_FRONT, IX1, N_FRONT, "#eeeae2", ec="none", z=1.2)
    for row, (yf, s) in ROWS.items():
        # alley + gutter
        y = yf + s * (PEN_D + 0.10)
        rect(ax, IX0, y, IX1 + WT, y + s * GUTTER_W, "#7a6a55", ec="none", z=2)
        label(ax, 12.5, yf + s * (PEN_D + 0.65), "lorong kotoran 0,90 — selokan 0,30 tertutup kisi, miring 1 % ke timur →", fs=7)
    for p in PENS:
        yf, s = ROWS[p["row"]]
        x0, x1 = p["x0"], p["x1"]
        rect(ax, x0, yf, x1, yf + s * PEN_D, KIND_COL[p["kind"]], ec="#444", lw=0.8, z=3)
        rect(ax, x0 + 0.05, yf + s * 0.05, x1 - 0.05, yf + s * 0.45, "#d9a441", ec="#7a5a1a", lw=0.4, z=4)  # trough/feeder strip
        xm = (x0 + x1) / 2
        ax.plot([xm - 0.3, xm + 0.3], [yf + s * PEN_D] * 2, color="white", lw=2.5, zorder=4)  # manure door
        if p["kind"] == "gest":
            for i in range(5):
                xx = xm - 1.2 + i * 0.6
                ax.plot([xx, xx], [yf + s * 0.45, yf + s * 2.15], color="#666", lw=0.8, zorder=4)
        if p["kind"] == "farrow":
            rect(ax, xm - 0.31, yf + s * 0.45, xm + 0.31, yf + s * 2.75, "none", ec="#555", lw=0.9, z=4)
            rect(ax, x0 + 0.1, yf + s * 0.5, xm - 0.39, yf + s * 1.5, "#ffd54f", ec="#b8860b", lw=0.6, z=4)
        if p["kind"] == "nursery":
            for k in range(8):
                ax.plot([x0 + 0.1, x1 - 0.1], [yf + s * (0.6 + k * 0.45)] * 2, color="#5c9b6e", lw=0.4, zorder=4)
        area = (x1 - x0 - PART_T) * (PEN_D - 0.1)
        dl = 3.5 if p["kind"] == "farrow" else 2.9
        label(ax, xm, yf + s * dl, f"{p['code']}\n{p['label'].split(' (')[0]}\n{area:.1f} m²\n{p['head']} ekor\n{area / p['head']:.2f} m²/ekor".replace(".", ","),
              fs=6.3 if p["kind"] != "farrow" else 5.6, bbox=dict(fc="white", ec="none", alpha=0.7, pad=0.5))
    # end doors + footbaths
    for x in (BX0, BX1):
        ax.plot([x, x], [AISLE_C - 0.75, AISLE_C + 0.75], color="white", lw=4, zorder=5)
    rect(ax, BX0 - 1.0, AISLE_C - 0.65, BX0 - 0.2, AISLE_C + 0.65, "#9fd0ea", z=5)
    rect(ax, BX1 + 0.2, AISLE_C - 0.65, BX1 + 1.0, AISLE_C + 0.65, "#9fd0ea", z=5)
    label(ax, BX0 - 0.6, AISLE_C + 1.1, "bak celup\nkaki", fs=6)
    label(ax, 12.5, AISLE_C, "LORONG PAKAN 1,50 (gerobak pakan, pengkabutan di atas pen, kipas sirkulasi 6 unit)", fs=7.5)
    # dims
    dim(ax, BX0, BX1, BY0 - 0.9, txt="22,00")
    xs = sorted({round(p["x0"], 3) for p in PENS if p["row"] == "utara"} | {IX1})
    for a, b in zip(xs, xs[1:]):
        dim(ax, a, b, BY1 + 0.45, fs=6)
    xs = sorted({round(p["x0"], 3) for p in PENS if p["row"] == "selatan"} | {IX1})
    for a, b in zip(xs, xs[1:]):
        dim(ax, a, b, BY0 - 0.45, fs=6)
    ys = [BY0, IY0, S_REAR, S_FRONT, N_FRONT, N_REAR, IY1, BY1]
    for a, b in zip(ys, ys[1:]):
        dim(ax, a, b, BX0 - 1.4, vertical=True, fs=6)
    dim(ax, BY0, BY1, BX0 - 2.1, vertical=True, txt="12,00")
    label(ax, 12.5, BY1 + 1.1, "BARIS UTARA (bersih / pembibitan)", fs=8, weight="bold")
    label(ax, 12.5, BY0 - 1.3, "BARIS SELATAN (pembesaran / penggemukan)", fs=8, weight="bold")
    ax.text(BX1 + 1.4, AISLE_C, "→ bak penampung\n→ biogas", fontsize=7, va="center", color="#6d4c41")
    ax.text(BX0 - 2.6, BY1 + 1.0, "U ↑", fontsize=13, weight="bold")
    ax.set_xlim(BX0 - 2.8, BX1 + 3.2); ax.set_ylim(BY0 - 1.8, BY1 + 1.5); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Kandang Babi v01 — Denah Kandang Utama (satuan m)", fontsize=12, weight="bold")
    p = os.path.join(OUT, f"kandang-babi_v01_denah-kandang_{DATE}.png")
    fig.savefig(p, dpi=150, bbox_inches="tight"); plt.close(fig)
    return p


def section():
    """Cross section at x ≈ 20 m (farrowing north / nursery south), looking west."""
    fig, ax = plt.subplots(figsize=(15, 7.5))
    t = math.tan(math.radians(PITCH))
    yc = (BY0 + BY1) / 2
    ax.fill_between([BY0 - 3, BY1 + 3], -0.4, 0, color="#c9b99a", zorder=0)
    rect(ax, BY0, 0, BY1, Z0, "#9e9e9e", ec="#333", z=2)
    for y in (BY0, BY1 - WT):
        rect(ax, y, 0, y + WT, Z0 + KNEE, "#e0ddd5", ec="#333", z=3)
        rect(ax, y + WT / 2 - 0.075, Z0 + KNEE, y + WT / 2 + 0.075, EAVE, "#455a64", ec="#222", z=3)
        ax.plot([y + WT / 2] * 2, [Z0 + KNEE, EAVE - 0.15], color="#78909c", lw=1, ls=(0, (2, 2)), zorder=3)
    # roof + monitor
    ym = MON_W / 2 - 0.4
    zr = roof_z(yc - ym)
    for s in (-1, 1):
        ye = yc + s * (yc - BY0 + OVH_SIDE)
        ax.plot([ye, yc + s * ym], [EAVE - OVH_SIDE * t, zr], color="#1f3b4d", lw=3, zorder=5)
        ax.plot([yc + s * MON_W / 2, yc], [zr + MON_GAP, zr + MON_GAP + MON_W / 2 * t], color="#1f3b4d", lw=3, zorder=5)
        ax.plot([yc + s * (yc - BY0), yc + s * ym], [EAVE, zr], color="#90a4ae", lw=1.2, zorder=4)
    ax.plot([BY0, BY1], [EAVE, EAVE], color="#90a4ae", lw=1.2, zorder=4)
    ax.annotate("udara panas keluar\nlewat ventilasi bubungan", (yc + 0.8, zr + MON_GAP / 2), (yc + 3.2, zr + 1.3),
                arrowprops=dict(arrowstyle="->", color="#c62828"), fontsize=7, color="#c62828", zorder=9)
    ax.annotate("", (BY0 + 0.6, Z0 + 1.8), (BY0 - 1.6, Z0 + 1.8), arrowprops=dict(arrowstyle="->", color="#1565c0", lw=1.4), zorder=9)
    ax.annotate("", (BY1 + 1.2, Z0 + 1.8), (BY1 - 0.6, Z0 + 1.8), arrowprops=dict(arrowstyle="->", color="#1565c0", lw=1.4), zorder=9)
    ax.text(BY0 - 2.6, Z0 + 2.05, "angin silang\n(tirai gulung)", fontsize=7, color="#1565c0")
    # pens: north = farrowing, south = nursery
    for row, (yf, s) in ROWS.items():
        yr = yf + s * PEN_D
        h = PART_H["farrow" if row == "utara" else "nursery"]
        rect(ax, min(yr, yr + s * 0.1), Z0, max(yr, yr + s * 0.1), Z0 + h, "#e0ddd5", ec="#333", z=4)
        ax.plot([yf, yf], [Z0, Z0 + h], color="#607d8b", lw=2, zorder=4)
        rect(ax, min(yf + s * 0.05, yf + s * 0.45), Z0, max(yf + s * 0.05, yf + s * 0.45), Z0 + 0.28, "#bdbdbd", ec="#333", z=4)
        g0 = yr + s * 0.10
        rect(ax, min(g0, g0 + s * GUTTER_W), Z0 - 0.25, max(g0, g0 + s * GUTTER_W), Z0, "#6d4c41", ec="#333", z=4)
        ax.plot([yf + s * 0.45, yr], [Z0 + 0.03, Z0 - 0.02], color="#333", lw=0.8, zorder=5)
        ax.text((yf + yr) / 2, Z0 + 0.08, "lantai miring 2 % →" if s > 0 else "← lantai miring 2 %", fontsize=6, ha="center", zorder=6)
        yn = yr - s * 0.06
        ax.plot([yn], [Z0 + NIPPLE_Z["farrow" if s > 0 else "nursery"]], marker="v", color="#c62828", ms=6, zorder=6)
        ax.plot([yf + s * 2.2], [EAVE - 0.45], marker="o", color="#90caf9", ms=5, zorder=6)
    # farrowing crate + sow, nursery slats
    yf, s = ROWS["utara"]
    rect(ax, yf + 0.45, Z0, yf + 2.75, Z0 + 0.95, "none", ec="#607d8b", lw=1.2, z=5)
    ax.add_patch(matplotlib.patches.Ellipse((yf + 1.6, Z0 + 0.55), 1.2, 0.45, fc="#f4b8b0", ec="#b56b63", zorder=6))
    yf2, s2 = ROWS["selatan"]
    rect(ax, yf2 - PEN_D + 0.05, Z0 + 0.33, yf2 - 0.47, Z0 + 0.36, "#2e7d32", ec="none", z=5)
    ax.add_patch(matplotlib.patches.Ellipse((yf2 - 2.2, Z0 + 0.62), 0.5, 0.22, fc="#f4b8b0", ec="#b56b63", zorder=6))
    label(ax, yf + 2.2, Z0 + 1.35, "PEN BERANAK\ncrate 0,62 × 2,30", fs=7)
    label(ax, yf2 - 2.2, Z0 + 1.35, "PEN SAPIH\nlantai slat +0,35", fs=7)
    label(ax, AISLE_C, Z0 + 0.6, "lorong\npakan", fs=7)
    # dims
    dim(ax, BY0, BY1, -0.9, txt="12,00")
    ys = [BY0, IY0, S_REAR, S_FRONT, N_FRONT, N_REAR, IY1, BY1]
    for a, b in zip(ys, ys[1:]):
        dim(ax, a, b, -0.55, fs=6)
    for z, txt in ((Z0, "±0,00 lantai (+0,30 tanah)"), (Z0 + KNEE, "+1,00 dinding bata"), (EAVE, f"+{EAVE - Z0:.2f} balok ring".replace(".", ",")),
                   (zr + MON_GAP + MON_W / 2 * t, f"+{zr + MON_GAP + MON_W / 2 * t - Z0:.2f} puncak".replace(".", ","))):
        ax.plot([BY1 + 1.3, BY1 + 1.6], [z, z], color="#222", lw=0.8)
        ax.text(BY1 + 1.7, z, txt, fontsize=7, va="center")
    ax.text(BY0 - 0.3, -0.3, "S", fontsize=10, weight="bold", ha="right")
    ax.text(BY1 + 0.3, -0.3, "U", fontsize=10, weight="bold")
    ax.set_xlim(BY0 - 3, BY1 + 4.6); ax.set_ylim(-1.2, 7.0); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Kandang Babi v01 — Potongan A-A (x = 20 m, melihat ke barat; satuan m)", fontsize=12, weight="bold")
    p = os.path.join(OUT, f"kandang-babi_v01_potongan_{DATE}.png")
    fig.savefig(p, dpi=150, bbox_inches="tight"); plt.close(fig)
    return p


if __name__ == "__main__":
    for f in (site_plan, barn_plan, section):
        print(f())
    for k, v in capacity().items():
        print(k, v)
