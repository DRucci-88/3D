"""Builds the full report (Bahasa Indonesia) for the chicken coop v01 as .docx (kandang/notes/),
then the PDF goes to kandang/notes/ (MS Word COM, see run_pdf()).
Run:  python kandang/freecad/kandang-ayam_v01_report.py
Needs: python-docx; images from kandang-ayam_v01_plans.py and kandang-ayam_v01.py render().
"""
import os
import sys
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LAY = {}
exec(open(os.path.join(HERE, "kandang-ayam_v01_layout.py"), encoding="utf-8-sig").read(), LAY)
G = LAY["layout"]()
DATE = sys.argv[1] if len(sys.argv) > 1 else "2026-12-04"
IMG = lambda n: os.path.join(ROOT, "images", f"kandang-ayam_v01_{n}_{DATE}.png")
OUT_DOCX = os.path.join(ROOT, "notes", f"kandang-ayam_v01_laporan_{DATE}.docx")
OUT_PDF = os.path.join(ROOT, "notes", f"kandang-ayam_v01_laporan_{DATE}.pdf")

# ================================================================ assumptions (Desember 2026)
NL, NB = G["cap_layer"], G["cap_broiler"]
PRICE = dict(
    egg=22.0,          # rb Rp/kg di kandang (peternak Okt 2026: 19-22 rb; acuan HAP 26,5 rb)
    egg_retail=26.0,   # rb Rp/kg bila dijual langsung ke warung/tetangga
    live=22.0,         # rb Rp/kg ayam hidup (Okt 2026: 20-22,5 rb; BEP ±23,5 rb)
    doc=7.0,           # rb Rp/ekor DOC broiler (Bapanas Nov 2026: 6,5-7 rb)
    feed_layer=8.0,    # rb Rp/kg pakan layer jadi (Okt 2026: 7,8-8 rb)
    feed_broiler=9.2,  # rb Rp/kg pakan broiler (starter 9,4 rb, finisher ±9 rb)
    pullet=75.0,       # rb Rp/ekor pullet siap telur 16-18 minggu (ASUMSI, cek pemasok)
    afkir=35.0,        # rb Rp/ekor ayam afkir
    kwh=1.45,          # rb Rp/kWh (R1 900-1.300 VA, perkiraan)
)
LAYER = dict(hdp=0.85, egg_g=62, feed_g=115, mort=0.06, laying_weeks=80, health=3.0)  # health rb Rp/ekor/th
BROILER = dict(days=35, rest=14, mort=0.04, bw=2.0, fcr=1.55, health=1.2, heat=0.25)    # heat jt/siklus
CYCLES = round(365 / (BROILER["days"] + BROILER["rest"]), 1)


def layer_year(egg_price=PRICE["egg"]):
    hens = NL * (1 - LAYER["mort"] / 2)
    eggs_day = hens * LAYER["hdp"]
    kg_day = eggs_day * LAYER["egg_g"] / 1000
    rev = kg_day * egg_price * 365 / 1000                       # jt Rp
    feed_kg_day = hens * LAYER["feed_g"] / 1000
    feed = feed_kg_day * PRICE["feed_layer"] * 365 / 1000
    years = LAYER["laying_weeks"] / 52
    depr = (NL * PRICE["pullet"] - NL * (1 - LAYER["mort"]) * PRICE["afkir"]) / 1000 / years
    health = NL * LAYER["health"] / 1000
    return dict(eggs_day=eggs_day, kg_day=kg_day, rev=rev, feed_kg_day=feed_kg_day, feed=feed, depr=depr,
                health=health, net=rev - feed - depr - health, trays_day=eggs_day / 30)


def broiler_cycle(live_price=PRICE["live"]):
    sold = NB * (1 - BROILER["mort"])
    kg = sold * BROILER["bw"]
    rev = kg * live_price / 1000
    feed_kg = kg * BROILER["fcr"]
    feed = feed_kg * PRICE["feed_broiler"] / 1000
    doc = NB * PRICE["doc"] / 1000
    health = NB * BROILER["health"] / 1000
    cost = feed + doc + health + BROILER["heat"]
    return dict(sold=sold, kg=kg, rev=rev, feed_kg=feed_kg, feed=feed, doc=doc, health=health, cost=cost, net=rev - cost)


LY, BC = layer_year(), broiler_cycle()
BY_NET = BC["net"] * CYCLES
# electricity: 2 fans 0.55 kW x 8 h, 12 aisle LED 10 W x 16 h (petelur) / 24 h minggu 1 broiler, 2 hub lamps, small pump/fridge 0.1 kW x 24 h
KWH_DAY = 2 * 0.55 * 8 + 12 * 0.010 * 16 + 2 * 0.010 * 4 + 0.10 * 24
ELEC = KWH_DAY * 365 * PRICE["kwh"] / 1000
OTHER = 3.0      # jt/th: sekam/serbuk untuk kompos, desinfektan, egg tray, perawatan kecil
OPS_NET = LY["net"] + BY_NET - ELEC - OTHER
COMPOST = (NL * 0.10 + NB * 0.08) * 365 / 1000 * 0.4      # ton kompos/th (kotoran segar ±40% jadi kompos kering)

# water (L/day), feed per day
WATER_L = NL * 0.25 + NB * 0.35
FEED_L_MONTH = LY["feed_kg_day"] * 30
FEED_B_CYCLE = BC["feed_kg"]

# construction cost (jt Rp, borongan termasuk upah, Jawa, Desember 2026, ±20%)
L, W = G["L"] / 1000, G["W"] / 1000
AREA = L * W
CAPEX = [
    ("Persiapan, urugan & pemadatan, bowplank", 6.0),
    (f"Pondasi batu kali + sloof keliling & sekat (±{2 * (L + W) + 2 * W:.0f} m')", round((2 * (L + W) + 2 * W) * 0.45, 1)),
    (f"Lantai beton K-175 tebal 10 cm, {AREA:.1f} m², kemiringan ke saluran", round(AREA * 0.25, 1)),
    ("Dinding rendah 0,6 m + dinding ruang servis bata ringan, plester-aci (±66 m²)", 16.5),
    ("12 kolom baja hollow 100×100 + ring balok", 10.0),
    ("Rangka atap baja ringan + atap zincalume dengan atap monitor (±111 m²)", 29.0),
    ("Kawat ram dinding & gevel, tirai terpal gulung + rel & katrol", 7.5),
    ("5 pintu (masuk, 2 zona, kotoran, panen 1,2 m) + 2 jendela pantau", 7.0),
    ("Talang, pipa talang, apron beton & saluran drainase keliling", 6.0),
    ("Sangkar petelur galvanis 3 tingkat, 36 modul-tingkat (tempat pakan + talang telur)", 36.0),
    ("Sangkar broiler 3 tingkat, 36 modul-tingkat (lantai slat + tempat pakan)", 39.6),
    ("Tiang rak + 72 baki kotoran tarik", 10.8),
    ("Air minum: toren 500 L + dudukan, filter, medikator, pipa, 24 regulator, ±252 nipel", 14.0),
    ("Listrik: panel, kabel, 14 lampu LED, 2 kipas exhaust 36\"", 10.0),
    ("Isi ruang servis: rak & meja telur, meja vaksin, kulkas vaksin, wastafel, rak sepatu, palet", 10.0),
    ("Pagar BRC keliling (±46 m) + gerbang + bak celup gerbang, bak kompos beratap", 17.5),
    ("Troli pakan ×2, troli telur, tangga dorong, keranjang panen, gerobak sorong", 5.0),
    ("Provisi IoT: rak kabel ±40 m, kotak sambung, plat dudukan sensor/CCTV, conduit cadangan", 4.0),
]
CONT = 0.10
CAPEX_SUB = sum(v for _, v in CAPEX)
CAPEX_TOT = CAPEX_SUB * (1 + CONT)
START = [
    (f"Pullet siap telur {NL} ekor × Rp {PRICE['pullet']:.0f} rb", NL * PRICE["pullet"] / 1000),
    (f"DOC broiler siklus pertama {NB} ekor × Rp {PRICE['doc']:.1f} rb", NB * PRICE["doc"] / 1000),
    ("Stok pakan 1 bulan petelur + 1 siklus broiler", FEED_L_MONTH * PRICE["feed_layer"] / 1000 + BC["feed"]),
    ("Vaksin, vitamin, desinfektan awal", 2.0),
]
START_TOT = sum(v for _, v in START)
PAYBACK = CAPEX_TOT / OPS_NET if OPS_NET > 0 else float("inf")


def rp(x, dec=1):
    s = f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"Rp {s} jt"


def num(x, dec=1):
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def mm(x):
    return num(x / 1000, 2) + " m"


# ================================================================ docx helpers (same style as the kost report)
doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
for m in ("left_margin", "right_margin"):
    setattr(sec, m, Cm(2.0))
sec.top_margin, sec.bottom_margin = Cm(1.8), Cm(1.8)
st = doc.styles["Normal"]
st.font.name = "Calibri"; st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
ACC = RGBColor(0x2E, 0x5E, 0x2A)
for h, sz in (("Heading 1", 15), ("Heading 2", 12)):
    doc.styles[h].font.color.rgb = ACC; doc.styles[h].font.size = Pt(sz); doc.styles[h].font.name = "Calibri"


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hexcolor)
    tcPr.append(sh)


def table(rows, widths=None, header=True, bold_last=False):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            c = t.cell(i, j); c.text = ""
            p = c.paragraphs[0]; run = p.add_run(str(v)); run.font.size = Pt(9.5)
            if (header and i == 0) or (bold_last and i == len(rows) - 1):
                run.bold = True
            if header and i == 0:
                shade(c, "DCEBD5")
            if j > 0 and any(ch.isdigit() for ch in str(v)) and len(str(v)) < 22:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if widths:
        for row in t.rows:
            for j, w in enumerate(widths):
                row.cells[j].width = Cm(w)
    doc.add_paragraph()
    return t


def para(text, bold=False, italic=False, size=None):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    return p


def bullets(items):
    for it in items:
        doc.add_paragraph(it, style="List Bullet")


def numbered(items):
    for it in items:
        doc.add_paragraph(it, style="List Number")


def image(name, width=16.5, caption=None):
    p = IMG(name)
    if not os.path.exists(p):
        para(f"[gambar tidak ditemukan: {os.path.basename(p)}]", italic=True); return
    doc.add_picture(p, width=Cm(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if caption:
        c = para(caption, italic=True, size=9); c.alignment = WD_ALIGN_PARAGRAPH.CENTER


# ================================================================ content
P = G
tz = [t - G["Z0"] for t in G["tiers"]]
t = doc.add_paragraph()
r = t.add_run("KANDANG AYAM BERTINGKAT MEMANJANG"); r.bold = True; r.font.size = Pt(22); r.font.color.rgb = ACC
para(f"Ayam petelur + ayam potong (broiler)  •  lahan 8 × 15 m  •  bangunan {num(L)} × {num(W)} m  •  versi v01, {DATE}", size=11)
image("eksterior", 16.0, "Model 3D FreeCAD (kandang/freecad/kandang-ayam_v01.FCStd)")

doc.add_heading("1. Ringkasan", level=1)
para("Kandang dirancang sebagai rumah kandang terbuka yang memanjang dengan sangkar 3 tingkat. Ruang servis di tengah membagi "
     "bangunan menjadi zona petelur (barat) dan zona broiler (timur), masing-masing dengan pintu sendiri. Semua pekerjaan "
     "rutin (memberi pakan, mengambil telur, membersihkan kotoran, memantau, dan vaksinasi) dilakukan dari lorong kerja selebar "
     "1,3 m tanpa perlu masuk ke sangkar atau memakai tangga.")
table([
    ["Item", "Nilai"],
    ["Luas lahan", "8 × 15 m = 120 m²"],
    ["Bangunan kandang", f"{num(L)} × {num(W)} m = {num(AREA)} m² (tapak {num(AREA / 120 * 100, 0)}% lahan)"],
    ["Tinggi", f"peil lantai +{num(P['floor_z'] / 1000, 2)} m, tepi atap {num(P['eave_h'] / 1000, 2)} m, bubungan ±{num(G['roof']['zr'] / 1000, 1)} m dari tanah"],
    ["Zona petelur", f"{NL} ekor (4 muka × 3 tingkat × {G['cells_per_row']} petak × {P['hens_per_cell']} ekor)"],
    ["Zona broiler", f"{NB} ekor per siklus, ±{num(CYCLES)} siklus/tahun (35 hari + 14 hari istirahat kandang)"],
    ["Produksi telur", f"±{num(LY['eggs_day'], 0)} butir/hari ≈ {num(LY['kg_day'])} kg ≈ {num(LY['trays_day'])} tray"],
    ["Panen broiler", f"±{num(BC['sold'], 0)} ekor × {num(BROILER['bw'])} kg ≈ {num(BC['kg'], 0)} kg per siklus"],
    ["Air minum", f"±{num(WATER_L, 0)} L/hari (toren 500 L ≈ {num(500 / WATER_L)} hari)"],
    ["Biaya bangun (borongan, ±20%)", rp(CAPEX_TOT)],
    ["Modal awal ternak & pakan", rp(START_TOT)],
    ["Hasil bersih operasional/tahun (harga Des 2026)", rp(OPS_NET)],
])
image("isometrik-tanpa-atap", 16.0, "Gambar 1. Isometrik tanpa atap: zona petelur (kiri), ruang servis, zona broiler (kanan)")

doc.add_heading("2. Asumsi dan dasar perancangan", level=1)
bullets([
    "Iklim tropis lembap dataran rendah–menengah (Jawa), suhu siang 30–34 °C. Karena itu dipilih kandang terbuka dengan ventilasi alami (dinding kawat, atap monitor) dibantu kipas, bukan closed house.",
    "Lahan datar, akses jalan di sisi selatan (sisi 15 m). Bila arah berbeda, tata letak tetap; posisi gerbang dan arah tirai disesuaikan. Sumbu panjang kandang sebaiknya timur–barat agar dinding panjang tidak terkena matahari sore.",
    "Peternakan skala keluarga, dikelola 1 orang (±2–3 jam/hari) dengan bantuan saat panen.",
    "Harga Desember 2026 dari berita pasar (lihat bagian 11). Harga pullet siap telur adalah asumsi dan wajib dicek ke pemasok.",
    "Cek aturan setempat: izin lingkungan/usaha peternakan skala kecil, jarak ke permukiman (bau & lalat), dan persetujuan tetangga.",
    "Ini konsep fungsional, bukan gambar kerja. Struktur atap/kolom dan RAB final harus dihitung ulang oleh tukang/kontraktor.",
])

doc.add_heading("3. Tata letak", level=1)
para(f"Urutan memanjang (barat → timur): dinding, lorong ujung {num(P['end_aisle'] / 1000, 1)} m, sangkar petelur {num(P['n_mod'] * P['mod_l'] / 1000, 1)} m, "
     f"lorong melintang {num(P['cross_aisle'] / 1000, 1)} m, ruang servis {num(P['hub_l'] / 1000, 1)} m, lorong melintang, sangkar broiler, lorong ujung. "
     f"Urutan melintang (selatan → utara): baris tunggal di dinding, lorong kerja {num(P['aisle_w'] / 1000, 1)} m, baris ganda punggung-ke-punggung, "
     f"lorong kerja, baris tunggal di dinding. Lorong ujung, lorong kerja, dan lorong melintang membentuk jalur keliling sehingga troli tidak perlu putar balik.")
image("denah", 16.5, "Gambar 2. Denah berdimensi dengan alur petugas, alur telur, pipa air, dan rak kabel IoT")
table([
    ["Ruang / elemen", "Ukuran", "Fungsi"],
    ["Zona petelur", f"{num(P['n_mod'] * P['mod_l'] / 1000, 1)} m × 4 muka, 3 tingkat", f"{NL} ekor, lantai miring 8°, talang telur di depan"],
    ["Zona broiler", f"{num(P['n_mod'] * P['mod_l'] / 1000, 1)} m × 4 muka, 3 tingkat", f"{NB} ekor/siklus, lantai slat plastik datar"],
    ["Lorong kerja (2 per zona)", f"{num(P['aisle_w'] / 1000, 1)} m", "troli pakan, troli telur, vaksinasi, pantau"],
    ["Lorong melintang", f"{num(P['cross_aisle'] / 1000, 1)} m", "penghubung lorong, regulator air, sensor"],
    ["Lorong ujung", f"{num(P['end_aisle'] / 1000, 1)} m", "putar arah, pintu kotoran/panen, kipas"],
    ["Ruang servis", f"{num(P['hub_l'] / 1000, 1)} × {num((W * 1000 - 2 * P['wall_t']) / 1000, 1)} m", "masuk + desinfeksi, telur, vaksin, pakan, air, listrik"],
    ["Pintu panen broiler", f"{num(P['harvest_door_w'] / 1000, 1)} m", "keluar keranjang panen langsung ke kendaraan"],
    ["Pintu kotoran (barat)", f"{num(P['door_w'] / 1000, 1)} m", "gerobak kotoran ke bak kompos tanpa lewat ruang servis"],
])

doc.add_heading("4. Sangkar bertingkat", level=1)
para(f"Setiap modul sangkar panjang {num(P['mod_l'] / 1000, 1)} m dan dalam {P['cage_d']:.0f} mm, tinggi {P['cage_h']:.0f} mm. Tiga tingkat berada pada "
     f"tinggi lantai sangkar {', '.join(num(z / 1000, 2) for z in tz)} m dari lantai kandang. Talang telur tertinggi ±1,5 m sehingga terjangkau "
     "orang berdiri. Di bawah setiap tingkat ada baki kotoran galvanis yang ditarik ke lorong.")
image("potongan", 16.5, "Gambar 3. Potongan melintang dan detail satu tingkat sangkar petelur")
table([
    ["Bagian", "Petelur", "Broiler"],
    ["Lantai sangkar", "kawat galvanis miring 8°, telur menggelinding ke depan", "slat plastik datar (kaki sehat, tidak lecet)"],
    ["Petak", f"{P['cell_l']:.0f} mm, {P['hens_per_cell']} ekor (±450 cm²/ekor)", f"1 modul {num(P['mod_l'] / 1000, 1)} m, {P['broilers_per_mod']} ekor (±30 kg/m² saat panen)"],
    ["Jeruji depan", "jarak 75 mm, kepala keluar untuk makan", "jarak 80 mm, pintu geser per modul"],
    ["Tempat pakan", "talang U galvanis di depan, di atas talang telur", "talang U galvanis di depan, lebih rendah"],
    ["Air minum", "jalur nipel 1 nipel per petak + regulator per tingkat", "jalur nipel tiap 30 cm + regulator per tingkat"],
    ["Kotoran", "baki tarik di bawah tiap tingkat", "baki tarik di bawah tiap tingkat"],
])
image("detail-sangkar", 15.5, "Gambar 4. Detail sangkar petelur: talang telur, tempat pakan, nipel, baki kotoran")
image("lorong-petelur", 15.5, "Gambar 5. Lorong kerja zona petelur (troli pakan di lorong)")
image("lorong-broiler", 15.5, "Gambar 6. Lorong kerja zona broiler, kipas exhaust di dinding ujung")

doc.add_heading("5. Ruang servis dan biosekuriti", level=1)
para("Ruang servis adalah satu-satunya pintu masuk orang ke kandang. Urutan masuk: gerbang dengan bak celup → bak celup kaki → "
     "ganti sepatu boot khusus kandang → cuci tangan → baru ke zona. Zona petelur dan broiler punya pintu terpisah dari ruang servis, "
     "dan jendela pantau memungkinkan pengecekan tanpa masuk zona.")
image("ruang-servis", 14.5, "Gambar 7. Ruang servis: rak telur, meja sortir, meja vaksin, kulkas vaksin, gudang pakan, toren")
bullets([
    "Bak celup kaki dan bak celup gerbang berisi desinfektan (ganti 2–3 kali seminggu atau saat kotor).",
    "Aturan arah kerja: setiap hari mulai dari zona yang paling rentan. Saat ada DOC broiler minggu 1–2, kerjakan broiler dulu; setelah itu petelur. Ganti sepatu antar zona.",
    "Broiler all-in all-out: semua ayam masuk dan keluar bersamaan, lalu kandang dicuci, disemprot desinfektan, dan dikosongkan 14 hari.",
    "Ayam sakit dipisahkan ke petak karantina di ujung baris (petak paling dekat pintu kotoran).",
    "Tamu tidak masuk zona; pembeli telur dilayani di ruang servis/gerbang. Kendaraan panen berhenti di luar pintu panen timur.",
    "Pagar BRC keliling mencegah hewan liar; talang dan saluran mencegah genangan (sarang nyamuk/lalat).",
])

doc.add_heading("6. Alur kerja harian", level=1)
table([
    ["Waktu", "Kegiatan", "Fasilitas yang membantu"],
    ["05.30–06.30", "Cek ayam mati/sakit, cek nipel & tekanan regulator, isi pakan pagi", "lorong 1,3 m, troli pakan, selang pantau regulator"],
    ["09.00–10.00", "Ambil telur pagi dari talang telur, sortir & tata di tray", "talang telur depan, troli telur, meja sortir"],
    ["11.00", "Cek suhu & ventilasi; atur tirai dan kipas", "tirai gulung, kipas exhaust, (nanti) sensor suhu"],
    ["14.00–15.00", "Ambil telur sore, isi pakan sore, beri vitamin lewat air bila perlu", "medikator di jalur air"],
    ["2–3 hari sekali", "Tarik dan kosongkan baki kotoran ke gerobak → bak kompos", "baki tarik, pintu kotoran barat"],
    ["Mingguan", "Timbang sampel broiler, cuci talang pakan, ganti desinfektan bak celup", "tangga dorong, wastafel"],
    ["Akhir siklus broiler", "Panen, cuci-desinfeksi zona broiler, istirahat 14 hari", "pintu panen 1,2 m, keranjang panen"],
])
para("Program cahaya petelur: total terang 16 jam/hari (cahaya matahari + lampu LED pagi/sore). Broiler: 23 jam terang minggu pertama, lalu dikurangi.", size=9.5)

doc.add_heading("7. Pakan, air, dan kotoran", level=1)
table([
    ["Item", "Petelur", "Broiler", "Catatan"],
    ["Pakan", f"{num(LY['feed_kg_day'])} kg/hari ({num(FEED_L_MONTH, 0)} kg/bulan)", f"{num(FEED_B_CYCLE, 0)} kg/siklus (FCR {num(BROILER['fcr'], 2)})",
     "gudang 2 palet ±16 karung 50 kg"],
    ["Air minum", f"±{num(NL * 0.25, 0)} L/hari", f"±{num(NB * 0.35, 0)} L/hari (umur akhir)", f"total ±{num(WATER_L, 0)} L/hari"],
    ["Kotoran segar", f"±{num(NL * 0.10, 0)} kg/hari", f"±{num(NB * 0.08, 0)} kg/hari", f"kompos ±{num(COMPOST)} ton/tahun"],
])
bullets([
    "Pakan diberikan 2 kali sehari dengan troli dorong di lorong kerja; talang pakan di depan sangkar bisa diisi dari lorong tanpa membuka sangkar.",
    "Air dari toren 500 L di dudukan 1,9 m → filter → medikator → pipa header 2,3 m di lorong melintang → regulator di ujung tiap baris → jalur nipel tiap tingkat. "
    f"Kebutuhan ±{num(WATER_L, 0)} L/hari berarti toren habis dalam ±{num(500 / WATER_L)} hari: pasang pelampung otomatis dari sumur/PDAM atau toren kedua.",
    "Kotoran dari baki diangkut ke bak kompos beratap di sudut timur laut, dicampur sekam/serbuk gergaji, dibalik mingguan. Kompos bisa dijual atau dipakai sendiri.",
])

doc.add_heading("8. Vaksinasi dan kesehatan", level=1)
para("Vaksinasi dilakukan dari lorong: vaksin tetes/semprot dikerjakan per sangkar lewat pintu depan, vaksin suntik oleh dua orang "
     "(satu memegang, satu menyuntik) dengan ayam dikeluarkan sementara ke meja/keranjang. Vaksin lewat air minum masuk dari medikator, "
     "sehingga semua tingkat menerima dosis yang sama. Vaksin disimpan di kulkas vaksin (2–8 °C) di ruang servis.")
para("Contoh jadwal (sesuaikan dengan dokter hewan/poultry shop setempat):", bold=True)
table([
    ["Ayam", "Umur", "Vaksin", "Cara"],
    ["Broiler", "hari 4", "ND-IB", "tetes mata/hidung"],
    ["Broiler", "hari 12–14", "Gumboro (IBD)", "air minum"],
    ["Broiler", "hari 18–21", "ND (ulangan)", "air minum / semprot"],
    ["Petelur (pullet dibeli)", "saat datang", "cek kartu vaksin dari pemasok", "dokumen"],
    ["Petelur produksi", "tiap 3 bulan", "ND-IB (booster)", "air minum / suntik"],
    ["Petelur produksi", "sesuai wilayah", "AI (flu burung), EDS bila disarankan", "suntik"],
])
bullets([
    "Puasakan air 1–2 jam sebelum vaksin air minum; tutup medikator untuk obat lain 24 jam sebelum dan sesudah.",
    "Catat tanggal, jenis, dosis, dan nomor batch vaksin di buku kandang (nanti bisa digital lewat IoT).",
    "Pemantauan harian: konsumsi pakan & air, produksi telur, kematian, dan perilaku (megap-megap = terlalu panas).",
])

doc.add_heading("9. Ventilasi, suhu, dan pencahayaan", level=1)
bullets([
    f"Dinding rendah {P['knee_h']:.0f} mm, di atasnya kawat ram sampai tepi atap: udara segar masuk dari samping.",
    f"Atap monitor dengan celah {P['mon_gap']:.0f} mm di bubungan: udara panas naik dan keluar (efek cerobong).",
    "Tirai terpal gulung di kedua sisi: diturunkan saat hujan angin atau malam dingin, terutama untuk broiler minggu pertama.",
    "1 kipas exhaust 36\" di dinding ujung tiap zona untuk siang terik (bisa dengan termostat sederhana sekarang, IoT nanti).",
    "Lampu LED 10 W tergantung di rak kabel tiap 1,2 m di atas lorong, menerangi talang pakan dan telur secara merata.",
    "Broiler minggu 1–2 butuh pemanas: lampu pemanas/brooder di tingkat bawah, tirai diturunkan.",
])
image("tampak-selatan", 16.0, "Gambar 8. Tampak selatan: dinding rendah, kawat, tirai gulung, pintu masuk ruang servis")

doc.add_heading("10. Kesiapan IoT (disiapkan, belum dirancang)", level=1)
para("Sesuai permintaan, otomasi belum dirancang. Yang sudah disiapkan di model (warna oranye) adalah jalur dan tempat pemasangan, "
     "supaya nanti tidak perlu membongkar:")
table([
    ["Provisi", "Lokasi", "Kegunaan nanti"],
    ["Rak kabel 200 mm", f"di atas tiap lorong kerja, tinggi {num(P['tray_z'] / 1000, 2)} m, tersambung ke ruang servis", "kabel sensor, lampu, motor; satu jalur rapi"],
    ["Kotak sambung IoT", "di samping panel listrik ruang servis", "controller, router, catu daya, UPS kecil"],
    ["Plat sensor suhu/RH", "ujung baris ganda, tinggi 1,3 m (dua ujung tiap zona)", "otomasi kipas & tirai"],
    ["Plat sensor NH3", "ujung baris ganda, tinggi 0,35 m", "peringatan amonia → jadwal buang kotoran"],
    ["Plat sensor cahaya", "di rak kabel tengah zona", "program cahaya 16 jam otomatis"],
    ["Dudukan CCTV", "lorong melintang, sudut utara", "pantau dari HP"],
    ["Plat motor feeder", "ujung jauh tiap muka sangkar, di atas tingkat 3", "feeder rantai/auger otomatis"],
    ["Ruang meter air", "pipa header setelah medikator", "flow meter: konsumsi air harian = indikator kesehatan"],
])
para("Usulan tahapan nanti (opsional): (1) sensor suhu/RH/NH3 + notifikasi HP, (2) timer lampu & kipas/tirai otomatis, "
     "(3) flow meter air + timbangan pakan, (4) feeder otomatis dan pencatatan produksi telur, (5) dashboard & buku kandang digital.", size=9.5)

doc.add_heading("11. Estimasi biaya", level=1)
doc.add_heading("11.1 Biaya pembangunan (tanpa tanah)", level=2)
rows = [["Pekerjaan", "Biaya"]] + [[n, rp(v)] for n, v in CAPEX]
rows += [["Subtotal", rp(CAPEX_SUB)], [f"Cadangan tak terduga {int(CONT * 100)}%", rp(CAPEX_SUB * CONT)], ["TOTAL", rp(CAPEX_TOT)],
         ["Per m² bangunan", rp(CAPEX_TOT / AREA, 2)]]
table(rows, widths=[13.0, 4.0], bold_last=False)
para("Harga borongan termasuk upah, Jawa, Desember 2026, akurasi ±20%. Sangkar bambu/kayu buatan sendiri bisa memangkas ±Rp 40–50 jt, "
     "tetapi lebih cepat rusak dan sulit dibersihkan.", size=9.5)
doc.add_heading("11.2 Modal awal ternak", level=2)
table([["Item", "Biaya"]] + [[n, rp(v)] for n, v in START] + [["TOTAL modal awal", rp(START_TOT)]], widths=[13.0, 4.0], bold_last=True)

doc.add_heading("12. Perkiraan hasil usaha per tahun", level=1)
para(f"Harga acuan: telur di kandang Rp {num(PRICE['egg'], 1)} rb/kg, ayam hidup Rp {num(PRICE['live'], 1)} rb/kg, pakan layer Rp {num(PRICE['feed_layer'], 1)} rb/kg, "
     f"pakan broiler Rp {num(PRICE['feed_broiler'], 1)} rb/kg, DOC broiler Rp {num(PRICE['doc'], 1)} rb/ekor, pullet Rp {num(PRICE['pullet'], 0)} rb/ekor (asumsi).", size=9.5)
table([
    ["Petelur (per tahun)", "Nilai"],
    [f"Penjualan telur ({num(LY['kg_day'])} kg/hari, HDP {int(LAYER['hdp'] * 100)}%)", rp(LY["rev"])],
    ["− Pakan", rp(LY["feed"])],
    [f"− Penyusutan pullet ({LAYER['laying_weeks']} minggu produksi, dikurangi jual afkir)", rp(LY["depr"])],
    ["− Vaksin, vitamin, obat", rp(LY["health"])],
    ["Hasil petelur", rp(LY["net"])],
], widths=[13.0, 4.0], bold_last=True)
table([
    ["Broiler", "Per siklus", "Per tahun"],
    [f"Penjualan ({num(BC['kg'], 0)} kg hidup)", rp(BC["rev"], 2), rp(BC["rev"] * CYCLES)],
    ["− DOC", rp(BC["doc"], 2), rp(BC["doc"] * CYCLES)],
    ["− Pakan", rp(BC["feed"], 2), rp(BC["feed"] * CYCLES)],
    ["− Vaksin, vitamin, pemanas", rp(BC["health"] + BROILER["heat"], 2), rp((BC["health"] + BROILER["heat"]) * CYCLES)],
    ["Hasil broiler", rp(BC["net"], 2), rp(BY_NET)],
], widths=[9.0, 4.0, 4.0], bold_last=True)
table([
    ["Gabungan (per tahun)", "Nilai"],
    ["Hasil petelur + broiler", rp(LY["net"] + BY_NET)],
    [f"− Listrik (±{num(KWH_DAY)} kWh/hari)", rp(ELEC)],
    ["− Lain-lain (sekam, desinfektan, egg tray, perawatan)", rp(OTHER)],
    ["Hasil bersih operasional (belum termasuk upah pemilik)", rp(OPS_NET)],
    ["Payback biaya bangunan", f"± {num(PAYBACK)} tahun" if PAYBACK < 50 else "tidak tercapai pada harga ini"],
], widths=[13.0, 4.0], bold_last=False)
para("Sensitivitas hasil bersih per tahun terhadap harga jual:", bold=True)
eggs = [19.0, 22.0, 26.0]
lives = [20.0, 22.0, 25.0]
rows = [["Telur ↓ / ayam hidup →"] + [f"Rp {num(v, 1)} rb/kg" for v in lives]]
for e in eggs:
    rows.append([f"Rp {num(e, 1)} rb/kg"] + [rp(layer_year(e)["net"] + broiler_cycle(v)["net"] * CYCLES - ELEC - OTHER) for v in lives])
table(rows, widths=[5.0, 4.0, 4.0, 4.0])
bullets([
    "Usaha skala ini tipis margin dan sangat bergantung pada harga pakan dan harga jual, yang sepanjang 2026 berfluktuasi (harga kandang sering di bawah HPP).",
    f"Menjual telur langsung ke warung/tetangga (± Rp {num(PRICE['egg_retail'], 0)} rb/kg) menaikkan hasil petelur sekitar {rp(layer_year(PRICE['egg_retail'])['net'] - LY['net'])}/tahun.",
    "Broiler pada kandang kecil lebih aman lewat kemitraan (inti-plasma: DOC, pakan, dan harga jual dijamin) daripada mandiri.",
    "Kompos dari kotoran adalah pendapatan tambahan yang belum dihitung.",
])

doc.add_heading("13. Model 3D dan berkas", level=1)
para("Model dibuat di FreeCAD dengan struktur BIM: Tapak > Kandang > Lantai_Kandang berisi pelat lantai, dinding (Arch Wall), kolom "
     "(Arch Structure), pintu dan jendela (Arch Window yang memotong dinding), lalu grup sangkar, utilitas air, ruang servis, troli, "
     "penerangan, provisi IoT, dan atap. Ukuran utama ada di spreadsheet Params; tinggi dinding, tinggi kolom, dan ukuran pelat "
     "terhubung lewat rumus.")
image("tampak-timur", 12.0, "Gambar 9. Tampak timur: atap monitor, pintu panen, kipas exhaust")
bullets([
    "Model: kandang/freecad/kandang-ayam_v01.FCStd",
    "Skrip: kandang/freecad/kandang-ayam_v01_layout.py (data), kandang-ayam_v01.py (model 3D & render), kandang-ayam_v01_plans.py (denah & potongan), kandang-ayam_v01_report.py (laporan ini)",
    "Gambar: kandang/images/; laporan .docx dan PDF: kandang/notes/",
])

doc.add_heading("14. Risiko dan langkah berikut", level=1)
bullets([
    "Bau dan lalat bagi tetangga: buang kotoran rutin, kompos beratap, saluran tidak tergenang; cek jarak dan izin lingkungan.",
    "Panas berlebih siang hari pada tingkat atas: pertimbangkan insulasi di bawah atap (aluminium foil bubble) di atas zona sangkar.",
    "Penyakit (AI, ND): biosekuriti ketat, satu pintu masuk, vaksinasi teratur, dan hubungan dengan dokter hewan setempat.",
    "Harga: kunci harga lewat kemitraan broiler dan pelanggan tetap telur sebelum membangun.",
    "Langkah berikut: survei harga pullet & sangkar ke 2–3 pemasok, minta RAB ke tukang/kontraktor dengan denah ini, tentukan sumber air (sumur/PDAM) dan daya listrik (minimal 1.300 VA).",
])
para("Sumber harga (berita pasar 2026): Bapanas (harga telur produsen & DOC), Asosiasi Peternak Layer Nasional via Kontan (pakan & telur Okt 2026), "
     "GOPAN/Permindo via Detik & Kontan (ayam hidup Okt 2026), SP2KP Kemendag (harga eceran 1 Des 2026).", italic=True, size=8.5)

os.makedirs(os.path.dirname(OUT_DOCX), exist_ok=True)
doc.save(OUT_DOCX)
print(OUT_DOCX)
print(f"capex {CAPEX_TOT:.1f} start {START_TOT:.1f} layer net {LY['net']:.1f} broiler/yr {BY_NET:.1f} elec {ELEC:.1f} "
      f"ops {OPS_NET:.1f} payback {PAYBACK:.1f} water {WATER_L:.0f} cycles {CYCLES}")
