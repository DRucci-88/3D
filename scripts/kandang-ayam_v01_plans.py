# 2D drawings for the chicken coop v01: annotated floor plan (denah) and cross section (potongan).
# Run with the user's Python (matplotlib):  python scripts/kandang-ayam_v01_plans.py
import math
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Arc, FancyArrowPatch

HERE = os.path.dirname(os.path.abspath(__file__))
LAY = {}
exec(open(os.path.join(HERE, "kandang-ayam_v01_layout.py"), encoding="utf-8-sig").read(), LAY)
G = LAY["layout"]()
P = G
OUT = os.path.join(HERE, "..", "images", "kandang")
DATE = "2026-12-04"

C_WALL, C_CAGE_L, C_CAGE_B, C_TROUGH = "#4a4a4a", "#e9c9a8", "#cfe8d4", "#d9a441"
C_AISLE, C_HUB, C_IOT, C_WATER = "#f4f1ea", "#e4ecf5", "#ff7a00", "#2f6fd6"


def rect(ax, x0, y0, x1, y1, fc, ec="#333", lw=0.6, z=1, **kw):
    ax.add_patch(Rectangle((min(x0, x1), min(y0, y1)), abs(x1 - x0), abs(y1 - y0), fc=fc, ec=ec, lw=lw, zorder=z, **kw))


def dim(ax, a, b, off, txt=None, vertical=False, fs=7):
    """Dimension line between a and b (mm) at offset off."""
    if not vertical:
        ax.annotate("", (a, off), (b, off), arrowprops=dict(arrowstyle="<->", lw=0.6, color="#222"), zorder=9)
        ax.text((a + b) / 2, off + 60, txt or f"{b - a:,.0f}".replace(",", "."), ha="center", va="bottom", fontsize=fs, zorder=9)
    else:
        ax.annotate("", (off, a), (off, b), arrowprops=dict(arrowstyle="<->", lw=0.6, color="#222"), zorder=9)
        ax.text(off - 60, (a + b) / 2, txt or f"{b - a:,.0f}".replace(",", "."), ha="right", va="center", fontsize=fs,
                rotation=90, zorder=9)


def door(ax, x, y, w, orient):
    """Door leaf + swing. orient: 'N','S' (in an x-wall), 'E','W' (in a y-wall)."""
    if orient in ("N", "S"):
        s = 1 if orient == "N" else -1
        ax.plot([x, x], [y, y + s * w], color="#333", lw=0.8, zorder=6)
        ax.add_patch(Arc((x, y), 2 * w, 2 * w, theta1=0 if s > 0 else 270, theta2=90 if s > 0 else 360, lw=0.5, ls="--", zorder=6))
        rect(ax, x, y - 50, x + w, y + 50, "white", ec="none", z=5)
    else:
        s = 1 if orient == "E" else -1
        ax.plot([x, x + s * w], [y, y], color="#333", lw=0.8, zorder=6)
        ax.add_patch(Arc((x, y), 2 * w, 2 * w, theta1=0 if s > 0 else 90, theta2=90 if s > 0 else 180, lw=0.5, ls="--", zorder=6))
        rect(ax, x - 50, y, x + 50, y + w, "white", ec="none", z=5)


def plan():
    fig, ax = plt.subplots(figsize=(16.5, 10.5))
    X0, X1, Y0, Y1, wt = G["X0"], G["X1"], G["Y0"], G["Y1"], P["wall_t"]
    st = G["st"]
    # plot + fence + apron
    rect(ax, 0, 0, P["plot_l"], P["plot_w"], "#dfeccf", ec="#3d6b35", lw=1.5, z=0)
    rect(ax, X0 - 500, Y0 - 500, X1 + 500, Y1 + 500, "#d8d6d0", ec="#999", z=0.5)
    hub = st["hub"]
    hc = (hub[0] + hub[1]) / 2
    rect(ax, hc - 600, 50, hc + 600, Y0 - 500, "#cfc8bb", ec="#999", z=0.6)
    rect(ax, hc - 500, 300, hc + 500, 900, "#9cc9ef", ec="#2f6fd6", z=0.7)
    ax.text(hc, 600, "bak celup\nroda/kaki", ha="center", va="center", fontsize=6.5)
    ax.text(hc, 120, "GERBANG 1,5 m", ha="center", va="bottom", fontsize=7, weight="bold")
    # floor
    rect(ax, X0, Y0, X1, Y1, C_AISLE, ec="none", z=1)
    rect(ax, hub[0], Y0, hub[1], Y1, C_HUB, ec="none", z=1.1)
    # walls (knee walls hatched light, hub walls solid)
    for x0, x1, full in ((X0, st["part_w"][0], False), (st["part_w"][0], st["part_e"][1], True), (st["part_e"][1], X1, False)):
        for y0 in (Y0, Y1 - wt):
            rect(ax, x0, y0, x1, y0 + wt, C_WALL if full else "#9a9a9a", ec="#222", z=4)
    for x0 in (X0, X1 - wt):
        rect(ax, x0, Y0, x0 + wt, Y1, "#9a9a9a", ec="#222", z=4)
    for k in ("part_w", "part_e"):
        rect(ax, st[k][0], Y0 + wt, st[k][1], Y1 - wt, C_WALL, ec="#222", z=4)
    # columns
    cols = [X0 + 50, (X0 + 50 + st["part_w"][0]) / 2 + 25, sum(st["part_w"]) / 2, sum(st["part_e"]) / 2,
            (st["part_e"][1] + X1 - 50) / 2 - 25, X1 - 50]
    for x in cols:
        for y in (Y0 + 50, Y1 - 50):
            rect(ax, x - 60, y - 60, x + 60, y + 60, "#2b3a48", ec="none", z=5)
    # cage faces
    cd, tw = P["cage_d"], P["trough_w"]
    for z in G["zones"]:
        cc = C_CAGE_L if z["kind"] == "layer" else C_CAGE_B
        for name, yb, d in G["faces"]:
            yf, yt = yb + d * cd, yb + d * (cd + tw)
            rect(ax, z["x0"], yb, z["x1"], yf, cc, ec="#555", z=2)
            rect(ax, z["x0"], yf, z["x1"], yt, C_TROUGH, ec="#8a6a20", lw=0.4, z=2)
            step = P["cell_l"] if z["kind"] == "layer" else P["mod_l"]
            n = int(round((z["x1"] - z["x0"]) / step))
            for k in range(1, n):
                xx = z["x0"] + k * step
                ax.plot([xx, xx], [yb, yf], color="#888", lw=0.3 if z["kind"] == "layer" else 0.7, zorder=2.5)
            ax.text((z["x0"] + z["x1"]) / 2, (yb + yf) / 2, f"{name} · 3 tingkat", ha="center", va="center", fontsize=6.5, zorder=3)
        # labels of zone and aisles
        ax.text((z["x0"] + z["x1"]) / 2, Y1 + 750, f"ZONA {z['name'].upper()}", ha="center", fontsize=11, weight="bold")
        cap = G["cap_layer"] if z["kind"] == "layer" else G["cap_broiler"]
        ax.text((z["x0"] + z["x1"]) / 2, Y1 + 520, f"kapasitas ± {cap} ekor", ha="center", fontsize=8)
        for a0, a1 in G["aisles"]:
            ax.text((z["x0"] + z["x1"]) / 2, (a0 + a1) / 2 + 170, "lorong kerja 1,3 m (troli, telur, vaksinasi)",
                    ha="center", va="center", fontsize=6.5, color="#555", zorder=3)
        ax.text(sum(z["cross"]) / 2 + (-150 if z["kind"] == "layer" else 150), (Y0 + Y1) / 2, "lorong melintang", rotation=90, ha="center", va="center", fontsize=6.5,
                color="#555", zorder=3)
        ax.text(sum(z["end"]) / 2, (Y0 + Y1) / 2, "lorong ujung", rotation=90, ha="center", va="center", fontsize=6.5,
                color="#555", zorder=3)
        # IoT cable tray route (provision) over the aisles
        xc, xf = sum(z["cross"]) / 2, sum(z["end"]) / 2
        a1c, a2c = G["aisle_c"]
        for ay in (a1c, a2c):
            ax.plot([xc, xf], [ay, ay], color=C_IOT, lw=2.2, alpha=0.8, zorder=3.5)
            for k in range(int(P["n_mod"])):
                xx = z["x0"] + P["mod_l"] * (k + 0.5)
                ax.plot(xx, ay, "o", ms=5, mfc="#fff3c4", mec="#a07a00", zorder=3.6)
        ax.plot([xc, xc], [a1c, a2c], color=C_IOT, lw=2.2, alpha=0.8, zorder=3.5)
        # water header + drops
        xe = z["hub_x"] + (60 if z["kind"] == "layer" else -60)
        ys = [yb + d * cd * 0.45 for _, yb, d in G["faces"]]
        ax.plot([xe, xe], [min(ys), G["aisles"][1][0] - 250], color=C_WATER, lw=1.4, zorder=3.7)
        for y in ys:
            ax.plot([z["x0"], z["x1"]], [y, y], color=C_WATER, lw=0.6, ls=":", zorder=3.7)
            ax.plot(xe, y, "s", ms=4, color="#f2c200", mec="#555", zorder=3.8)
    a1c, a2c = G["aisle_c"]
    ax.plot([sum(G["zones"][0]["cross"]) / 2, sum(G["zones"][1]["cross"]) / 2], [a1c, a1c], color=C_IOT, lw=2.2, alpha=0.8, zorder=3.5)
    yh = G["aisles"][1][0] - 250
    ax.plot([G["zones"][0]["hub_x"] + 60, G["zones"][1]["hub_x"] - 60], [yh, yh], color=C_WATER, lw=1.4, zorder=3.7)
    # hub fittings
    h0, h1 = hub
    yi0, yi1 = Y0 + wt, Y1 - wt
    rect(ax, hc - 450, yi0 + 80, hc + 450, yi0 + 680, "#9cc9ef", ec="#2f6fd6", z=3)
    ax.text(hc, yi0 + 380, "bak celup kaki", ha="center", va="center", fontsize=6)
    rect(ax, h0 + 40, yi0 + 40, h0 + 440, yi0 + 900, "#c9a27a", z=3); ax.text(h0 + 240, yi0 + 470, "rak\nsepatu", ha="center", va="center", fontsize=5.5)
    rect(ax, h1 - 520, yi0 + 40, h1 - 40, yi0 + 460, "#eef3f8", z=3); ax.text(h1 - 280, yi0 + 250, "wastafel", ha="center", va="center", fontsize=5.5)
    rect(ax, h1 - 900, yi0, h1 - 290, yi0 + 140, C_IOT, z=3)
    ax.annotate("panel listrik + kotak IoT", (h1 - 600, yi0 + 140), (h1 - 400, yi0 + 1250), fontsize=6, ha="center",
                arrowprops=dict(arrowstyle="-", lw=0.5), zorder=8)
    ey0 = a1c + P["door_w"] / 2 + 250
    rect(ax, h0 + 40, ey0, h0 + 540, ey0 + 1500, "#d8d8d8", z=3); ax.text(h0 + 290, ey0 + 750, "rak\ntelur", ha="center", va="center", fontsize=6)
    rect(ax, h0 + 600, ey0 + 200, h0 + 1200, ey0 + 1300, "#ececec", z=3); ax.text(h0 + 900, ey0 + 750, "meja\nsortir\ntelur", ha="center", va="center", fontsize=6)
    rect(ax, h1 - 640, ey0, h1 - 40, ey0 + 1300, "#ececec", z=3); ax.text(h1 - 340, ey0 + 650, "meja\nvaksin", ha="center", va="center", fontsize=6)
    rect(ax, h1 - 640, ey0 + 1400, h1 - 40, ey0 + 2000, "white", z=3); ax.text(h1 - 340, ey0 + 1700, "kulkas\nvaksin", ha="center", va="center", fontsize=6)
    rect(ax, h0 + 60, yi1 - 1060, h0 + 1680, yi1 - 60, "#e8dcc0", z=3); ax.text(h0 + 870, yi1 - 560, "gudang pakan\n(2 palet)", ha="center", va="center", fontsize=6)
    tx, ty = h1 - 520, yi1 - 520
    ax.add_patch(plt.Circle((tx, ty), 430, fc="#7aa7e6", ec="#1d4f9c", zorder=3))
    ax.text(tx, ty, "toren\n500 L\n+medikator", ha="center", va="center", fontsize=5.5, zorder=4)
    ax.text(hc, a1c + 250, "RUANG SERVIS", ha="center", va="center", fontsize=9, weight="bold", zorder=4)
    # doors
    dw, dh = P["door_w"], P["harvest_door_w"]
    door(ax, hc - P["hub_door_w"] / 2, Y0 + wt / 2, P["hub_door_w"], "N")
    door(ax, sum(st["part_w"]) / 2, a1c - dw / 2, dw, "W")
    door(ax, sum(st["part_e"]) / 2, a1c - dw / 2, dw, "E")
    door(ax, X0 + wt / 2, a1c - dw / 2, dw, "E")
    door(ax, X1 - wt / 2, a1c - dh / 2, dh, "W")
    ax.text(X0 - 120, a1c, "pintu keluar\nkotoran", ha="right", va="center", fontsize=6.5)
    ax.text(X1 + 120, a1c, "pintu panen\nbroiler", ha="left", va="center", fontsize=6.5)
    ax.text(X0 - 300, a2c, "kipas\nexhaust", ha="right", va="center", fontsize=6.5)
    ax.text(X1 + 300, a2c, "kipas\nexhaust", ha="left", va="center", fontsize=6.5)
    for x in (X0 - 40, X1 + 40):
        rect(ax, x - 200 if x > X0 else x - 200, a2c - 520, x + 200, a2c + 520, "#333", ec="none", z=4)
    for k in ("part_w", "part_e"):
        rect(ax, st[k][0] - 15, a2c - 500, st[k][1] + 15, a2c + 500, "#bfe3f2", ec="#2b6c8a", z=5)
    ax.text(sum(st["part_w"]) / 2 + 180, a2c, "jendela\npantau", fontsize=5.5, va="center", zorder=6)
    # compost bin
    rect(ax, X1 + 80, P["plot_w"] - 1500, X1 + 880, P["plot_w"] - 560, "#c9a27a", z=2)
    ax.text(X1 + 480, P["plot_w"] - 1030, "kompos\nkotoran", ha="center", va="center", fontsize=6)
    # flow arrows: people / eggs
    def arrow(pts, col, lab=None):
        for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):
            ax.add_patch(FancyArrowPatch((xa, ya), (xb, yb), arrowstyle="-|>", mutation_scale=9, lw=1.1, color=col, zorder=7))
        if lab:
            ax.text(pts[-1][0], pts[-1][1] + 120, lab, color=col, fontsize=6.5, ha="center", zorder=7)
    arrow([(hc, 500), (hc, Y0 + 900), (hc - 700, a1c), (st["layer_cross"][0] + 300, a1c - 250)], "#b3261e", "alur petugas")
    ax.text(G["zones"][0]["x0"] + 1200, a2c - 200, "alur telur", color="#8a5a00", fontsize=6.5, zorder=7)
    arrow([(G["zones"][0]["x0"] + 400, a2c - 300), (st["layer_cross"][0] + 200, a2c - 300), (h0 + 300, ey0 + 1600)], "#8a5a00", None)
    # dims
    dim(ax, 0, P["plot_l"], -700, "15.000 (lahan)")
    dim(ax, X0, X1, -350, f"{G['L']:,.0f}".replace(",", ".") + " (bangunan)")
    xs = [X0 + wt, st["layer_rows"][0], st["layer_rows"][1], st["layer_cross"][1], st["hub"][0], st["hub"][1],
          st["broiler_cross"][0], st["broiler_rows"][0], st["broiler_rows"][1], X1 - wt]
    for a, b in zip(xs[:-1], xs[1:]):
        dim(ax, a, b, Y1 + 150, fs=6)
    dim(ax, 0, P["plot_w"], -1250, "8.000 (lahan)", vertical=True)
    ys = [Y0 + wt + P["row_gap"]]
    for v in (cd + tw, P["aisle_w"], 2 * (cd + tw), P["aisle_w"], cd + tw):
        ys.append(ys[-1] + v)
    for a, b in zip(ys[:-1], ys[1:]):
        dim(ax, a, b, -250, fs=6, vertical=True)
    dim(ax, Y0, Y1, -750, f"{G['W']:,.0f}".replace(",", "."), vertical=True)
    # legend
    lx, ly = 300, P["plot_w"] + 1500
    items = [(C_CAGE_L, "sangkar petelur (lantai miring 8°, 3 tingkat)"), (C_CAGE_B, "sangkar broiler (lantai slat, 3 tingkat)"),
             (C_TROUGH, "tempat pakan + talang telur (depan sangkar)"), (C_IOT, "provisi IoT: rak kabel + lampu, kotak sambung")]
    for i, (c, t) in enumerate(items):
        rect(ax, lx + i * 3800, ly, lx + i * 3800 + 350, ly + 250, c, z=9)
        ax.text(lx + i * 3800 + 450, ly + 125, t, va="center", fontsize=7)
    ax.plot([lx, lx + 350], [ly - 300, ly - 300], color=C_WATER, lw=1.4)
    ax.text(lx + 450, ly - 300, "pipa air header + jalur nipel tiap tingkat (titik kuning = regulator)", va="center", fontsize=7)
    ax.set_title(f"DENAH KANDANG AYAM BERTINGKAT v01  ·  lahan 8 × 15 m  ·  bangunan {G['L']/1000:.1f} × {G['W']/1000:.1f} m  ·  ukuran dalam mm",
                 fontsize=12, weight="bold", loc="left")
    ax.set_xlim(-2000, P["plot_l"] + 1500)
    ax.set_ylim(-1100, P["plot_w"] + 2000)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.annotate("U", (P["plot_l"] + 900, P["plot_w"] - 300), (P["plot_l"] + 900, P["plot_w"] - 1300), ha="center", fontsize=10, weight="bold",
                arrowprops=dict(arrowstyle="-|>", lw=1.5))
    p = os.path.join(OUT, f"kandang-ayam_v01_denah_{DATE}.png")
    fig.savefig(p, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return p


def section():
    """Cross section through a cage module (looking east), with a layer tier detail."""
    fig, (ax, ad) = plt.subplots(1, 2, figsize=(17, 8.5), gridspec_kw=dict(width_ratios=[2.15, 1]))
    Y0, Y1, Z0, wt = G["Y0"], G["Y1"], G["Z0"], P["wall_t"]
    W = G["W"]
    r = G["roof"]
    t, E, yu, yl, zu, zr = r["t"], r["E"], r["yu"], r["yl"], r["zu"], r["zr"]
    oh = P["roof_oh"]
    cd, tw, ch = P["cage_d"], P["trough_w"], P["cage_h"]
    sl = math.tan(math.radians(P["egg_slope"]))
    # ground, slab
    rect(ax, Y0 - 1200, -150, Y1 + 1200, 0, "#c9b79a", ec="none")
    rect(ax, Y0, 0, Y1, Z0, "#b9b9b5", ec="#555")
    for y0 in (Y0, Y1 - wt):
        rect(ax, y0, Z0, y0 + wt, Z0 + P["knee_h"], "#9a9a9a", ec="#222", z=3)
        rect(ax, y0 + wt / 2 - 50, Z0, y0 + wt / 2 + 50, E, "#2b3a48", ec="none", z=2)
        ax.plot([y0 + wt / 2] * 2, [Z0 + P["knee_h"], E - 150], color="#777", lw=1, ls=(0, (2, 2)), zorder=2)
        yc = y0 - 110 if y0 == Y0 else y0 + wt + 110
        ax.add_patch(plt.Circle((yc, Z0 + P["knee_h"] + 70), 65, fc="#1f62b8", zorder=3))
    ax.text(Y0 - 200, Z0 + P["knee_h"] - 250, "tirai\nterpal", ha="right", fontsize=7)
    ax.text(Y0 - 200, Z0 + 1700, "kawat\nram", ha="right", fontsize=7, color="#555")
    # roof
    def Yp(y, s):
        return Y0 + y if s > 0 else Y0 + W - y
    for s in (1, -1):
        ax.plot([Yp(-oh, s), Yp(yl, s)], [E - t * oh + 65, E + t * yl + 65], color="#5d6670", lw=2.5)
        ax.plot([Yp(yu - 60, s), Yp(W / 2, s)], [zu - t * 60 + 65, zr + 65], color="#5d6670", lw=2.5)
        ax.plot([Yp(yu, s)] * 2, [E + 45, zu], color="#8a9099", lw=1.2)
        ax.plot([Yp(yu * 0.5, s)] * 2, [E + 45, E + t * yu * 0.5], color="#8a9099", lw=0.8)
        ax.plot([Yp(yu * 0.5, s), Yp(yu, s)], [E + 45, E + t * yu], color="#8a9099", lw=0.8)
        ax.plot([Yp(yu, s), Yp(W / 2, s)], [E + 45, zr - 30], color="#8a9099", lw=0.8)
    ax.plot([Y0, Y1], [E + 45, E + 45], color="#8a9099", lw=1.2)
    ax.plot([Y0 + W / 2] * 2, [E + 45, zr], color="#8a9099", lw=1)
    ax.annotate("celah ventilasi\natap monitor", (Y0 + yu, (E + t * yu + zu) / 2), (Y0 + yu - 1900, zr + 300), fontsize=7,
                arrowprops=dict(arrowstyle="->", lw=0.6))
    for k in range(3):
        ax.add_patch(FancyArrowPatch((Y0 + W / 2 + (k - 1) * 600, Z0 + 2300), (Y0 + W / 2 + (k - 1) * 900, zr - 200),
                                     arrowstyle="-|>", mutation_scale=10, color="#d0453a", lw=1, alpha=0.6, zorder=1))
    ax.text(Y0 + W / 2 + 200, Z0 + 2700 + 600, "udara panas\nnaik keluar", color="#d0453a", fontsize=7)
    ax.add_patch(FancyArrowPatch((Y0 - 1500, Z0 + 2550), (Y0 + 150, Z0 + 2550), arrowstyle="-|>", mutation_scale=12, color="#2f8fd6", lw=1.5))
    ax.text(Y0 - 1500, Z0 + 2650, "udara segar", color="#2f8fd6", fontsize=7)
    # cages
    for name, yb, d in G["faces"]:
        yf, yt = yb + d * cd, yb + d * (cd + tw)
        for tz in G["tiers"]:
            ax.add_patch(Polygon([(yb, tz + cd * sl), (yf, tz), (yf, tz + ch), (yb, tz + ch)], fc="#f3dcc4", ec="#666", lw=0.6, zorder=3))
            ax.plot([yf, yf + d * 150], [tz, tz - 150 * sl], color="#555", lw=1.4, zorder=4)
            ax.plot([yf + d * 150] * 2, [tz - 150 * sl, tz - 150 * sl + 30], color="#555", lw=1.4, zorder=4)
            ya, yz = sorted((yf + d * 25, yf + d * 145))
            ax.add_patch(Polygon([(ya, tz + 170), (ya, tz + 85), (yz, tz + 85), (yz, tz + 170)], closed=False, fill=False, ec="#8a6a20", lw=1.3, zorder=4))
            rect(ax, ya + 4, tz + 88, yz - 4, tz + 140, C_TROUGH, ec="none", z=3.9)
            ya, yz = sorted((yb, yf))
            ax.add_patch(Polygon([(ya, tz - 55), (ya, tz - 100), (yz, tz - 100), (yz, tz - 55)], closed=False, fill=False, ec="#444", lw=1.1, zorder=4))
            ax.plot(yb + d * cd * 0.45, tz + ch - 70, "o", ms=4, color=C_WATER, zorder=5)
        for yy in (yf - d * 20, yb + d * 20):
            rect(ax, yy - 20, Z0, yy + 20, G["tiers"][-1] + ch + 40, "#3d4650", ec="none", z=2.5)
    for a0, a1 in G["aisles"]:
        ac = (a0 + a1) / 2
        rect(ax, ac - 100, Z0 + P["tray_z"], ac + 100, Z0 + P["tray_z"] + 60, C_IOT, ec="#a04d00", z=5)
        ax.plot([ac, ac], [Z0 + P["tray_z"], Z0 + P["tray_z"] - 230], color="#333", lw=0.6)
        ax.add_patch(plt.Circle((ac, Z0 + P["tray_z"] - 280), 55, fc="#fff3c4", ec="#a07a00", zorder=5))
        # worker silhouette
        ax.add_patch(plt.Circle((ac, Z0 + 1600), 110, fc="#6b7f99", zorder=4))
        rect(ax, ac - 170, Z0 + 0, ac + 170, Z0 + 1470, "#6b7f99", ec="none", z=3.5)
        dim(ax, a0, a1, Z0 - 600, fs=7)
    ax.annotate("rak kabel IoT +\nlampu LED", (G["aisle_c"][0] + 100, Z0 + P["tray_z"] + 60), (Y0 - 1500, E + 1000),
                fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.6))
    # vertical dims
    yd = Y1 + 450
    dim(ax, 0, Z0, yd, fs=6.5, vertical=True)
    dim(ax, Z0, Z0 + P["knee_h"], yd, fs=6.5, vertical=True)
    dim(ax, Z0 + P["knee_h"], E, yd, fs=6.5, vertical=True)
    dim(ax, E, zr, yd, fs=6.5, vertical=True)
    yd2 = Y1 + 1100
    dim(ax, 0, zr, yd2, f"{zr:,.0f} total".replace(",", "."), fs=6.5, vertical=True)
    xs_t = [Z0] + [tz for tz in G["tiers"]] + [G["tiers"][-1] + ch]
    for a, b in zip(xs_t[:-1], xs_t[1:]):
        dim(ax, a, b, Y0 - 1000, fs=6, vertical=True)
    ys = [Y0, Y0 + wt + P["row_gap"]]
    dim(ax, Y0, Y1, -900, f"{W:,.0f}".replace(",", "."), fs=7)
    ax.set_xlim(Y0 - 1600, Y1 + 1500)
    ax.set_ylim(-1100, zr + 900)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("POTONGAN MELINTANG (lihat ke timur) · mm", loc="left", fontsize=11, weight="bold")

    # ---------- detail: one layer tier
    yb, d = G["faces"][0][1], +1
    yf = yb + cd
    tz = 0
    ad.add_patch(Polygon([(yb, cd * sl), (yf, 0), (yf, ch), (yb, ch)], fc="#f8e7d6", ec="#555", lw=1, zorder=2))
    ad.plot([yb, yf], [cd * sl, 0], color="#333", lw=2)
    ad.plot([yf, yf + 150, yf + 150], [0, -150 * sl, -150 * sl + 30], color="#333", lw=2.2)
    ad.add_patch(Polygon([(yf + 25, 170), (yf + 25, 85), (yf + 145, 85), (yf + 145, 170)], closed=False, fill=False, ec="#8a6a20", lw=2))
    rect(ad, yf + 29, 88, yf + 141, 140, C_TROUGH, ec="none")
    ad.add_patch(Polygon([(yb, -55), (yb, -100), (yf, -100), (yf, -55)], closed=False, fill=False, ec="#444", lw=1.8))
    ad.plot(yb + cd * 0.45, ch - 70, "o", ms=10, color=C_WATER)
    ad.plot([yb + cd * 0.45] * 2, [ch - 82, ch - 125], color="#d23", lw=3)
    for y in range(int(yf - 0), int(yf) + 1):
        pass
    ad.add_patch(plt.Circle((yf + 110, -150 * sl + 25), 22, fc="#d6a46e", ec="#7a5a30", zorder=5))
    ad.annotate("", (yf + 105, -150 * sl + 30), (yb + 150, cd * sl * 0.7 + 25),
                arrowprops=dict(arrowstyle="->", color="#b56b00", lw=1.2, connectionstyle="arc3,rad=0.1"))
    notes = [
        ((yb + cd * 0.45, ch - 70), (yb - 330, ch + 170), "pipa nipel PVC ¾\" + nipel tiap petak"),
        ((yf + 85, 165), (yf + 120, ch + 60), "tempat pakan U galvanis"),
        ((yf + 150, -150 * sl + 20), (yf + 40, -250), "talang telur (bibir 30 mm)"),
        ((yb + 200, cd * sl * 0.55), (yb - 330, -230), f"lantai kawat miring {P['egg_slope']:.0f}°"),
        ((yb + 220, -100), (yb - 330, -370), "baki kotoran tarik (cabut ke lorong)"),
    ]
    for xy, xyt, txt in notes:
        ad.annotate(txt, xy, xyt, fontsize=7.5, arrowprops=dict(arrowstyle="->", lw=0.6))
    dim(ad, yb, yf, ch + 30 + 0, f"{cd:.0f}", fs=7)
    dim(ad, 0, ch, yb - 40, f"{ch:.0f}", vertical=True, fs=7)
    ad.text(yf + 40, ch - 40, "depan /\nlorong →", fontsize=7.5)
    ad.set_xlim(yb - 380, yf + 300)
    ad.set_ylim(-450, ch + 260)
    ad.set_aspect("equal")
    ad.axis("off")
    ad.set_title("DETAIL 1 TINGKAT SANGKAR PETELUR", loc="left", fontsize=10, weight="bold")
    p = os.path.join(OUT, f"kandang-ayam_v01_potongan_{DATE}.png")
    fig.savefig(p, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return p


if __name__ == "__main__":
    print(plan())
    print(section())
