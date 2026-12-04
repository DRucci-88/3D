"""Builds the concept report (Bahasa Indonesia) for kost v01 as .docx, then .pdf through MS Word.
Run:  python kost/freecad/kost_konsep_v01_report.py 2026-11-15
Needs: python-docx; images from kost_konsep_v01_plans.py and kost_konsep_v01.py export_views().
"""
import sys, os, subprocess
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kost_konsep_v01_layout as K

DATE = sys.argv[1] if len(sys.argv) > 1 else "2026-11-15"
ROOT = os.path.dirname(HERE)
IMG = lambda n: os.path.join(ROOT, "images", f"kost_konsep_v01_{n}_{DATE}.png")
OUT = os.path.join(ROOT, "notes", f"kost_konsep_v01_laporan_{DATE}")

# ---------------------------------------------------------------- numbers
N = len(K.rental_rooms())
GFA = K.GFA
RATE = {"konv": 4.20, "mod": 3.90}          # juta Rp / m2 bangunan (struktur + arsitektur + MEP dasar)
SITE = [("Pagar depan, paving parkir (grass block) & taman", 60),
        ("Septic tank biofilter / IPAL komunal + sumur resapan", 35),
        ("Air bersih: sumur bor/PDAM, pompa, toren 2 × 1.000 L + menara", 25),
        ("Listrik: 25 kWh-meter prabayar + panel & instalasi bersama", 45),
        ("Waterproofing roof deck + skylight koridor", 20)]
FURN_ROOM = 6.5   # juta / kamar: kasur+divan, lemari, meja-kursi, kipas plafon, shower, cermin
FURN_OWNER = 10
SOFT = 60         # PBG/SLF/KRK + gambar kerja & hitungan struktur
CONT = 0.10
RENT = 1.60       # juta / bulan rata-rata (non-AC), < Rp 2 juta
RENT_AC = 1.90
OCC = 0.85
OPEX = [("Gaji penjaga/pengelola (tinggal di kamar pengelola)", 2.5 * 12),
        ("Internet bersama", 1.0 * 12),
        ("Air & listrik area bersama", 1.5 * 12),
        ("Kebersihan, sampah, iuran lingkungan", 0.5 * 12),
        ("PBB (perkiraan)", 3.0),
        ("Pemasaran & pergantian penghuni", 5.0)]
MAINT = 0.05      # perawatan, % dari pendapatan efektif
TAX = 0.10        # PPh final sewa bangunan 10% dari bruto


def capex(kind):
    bld = RATE[kind] * GFA
    site = sum(v for _, v in SITE)
    furn = FURN_ROOM * N + FURN_OWNER
    sub = bld + site + furn + SOFT
    return dict(bld=bld, site=site, furn=furn, soft=SOFT, cont=sub * CONT, total=sub * (1 + CONT))


def noi(rent=RENT, occ=OCC):
    gross = N * rent * 12
    eff = gross * occ
    opex = sum(v for _, v in OPEX) + MAINT * eff
    tax = TAX * eff
    return dict(gross=gross, eff=eff, opex=opex, tax=tax, noi=eff - opex - tax)


CK, CM = capex("konv"), capex("mod")
R = noi()
PB_K, PB_M = CK["total"] / R["noi"], CM["total"] / R["noi"]


def rp(x, dec=0):
    """x in juta Rp -> 'Rp 1.234 jt' (Indonesian thousands separator)."""
    s = f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"Rp {s} jt"


def num(x, dec=1):
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------- docx helpers
doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
for m in ("left_margin", "right_margin"):
    setattr(sec, m, Cm(2.0))
sec.top_margin, sec.bottom_margin = Cm(1.8), Cm(1.8)
st = doc.styles["Normal"]
st.font.name = "Calibri"; st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
ACC = RGBColor(0x1F, 0x4E, 0x79)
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
                shade(c, "D9E2F3")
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


def image(name, width=16.5, caption=None):
    p = IMG(name)
    if not os.path.exists(p):
        para(f"[gambar tidak ditemukan: {os.path.basename(p)}]", italic=True); return
    doc.add_picture(p, width=Cm(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if caption:
        c = para(caption, italic=True, size=9); c.alignment = WD_ALIGN_PARAGRAPH.CENTER


# ---------------------------------------------------------------- content
t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.LEFT
r = t.add_run("KONSEP SKEMATIK KOST 2 LANTAI"); r.bold = True; r.font.size = Pt(22); r.font.color.rgb = ACC
para(f"Lahan 14 × 30 m  •  {N} kamar sewa dengan KM dalam + 1 kamar pengelola  •  versi v01, {DATE}", size=11)
image("isometrik", 15.5, "Massing 3D (FreeCAD BIM, kost/freecad/kost_konsep_v01.FCStd)")

doc.add_heading("1. Ringkasan angka kunci", level=1)
table([
    ["Item", "Nilai"],
    ["Luas tanah", f"{num(K.LAND, 0)} m² (14 × 30 m)"],
    ["Tapak bangunan / KDB", f"{num(K.FOOTPRINT)} m² / {num(K.KDB * 100)}% (asumsi batas 60%)"],
    ["Luas lantai total / KLB", f"{num(GFA, 0)} m² / {num(K.KLB, 2)} (asumsi batas 1,2)"],
    ["Jumlah kamar sewa", f"{N} kamar (lt 1: 11, lt 2: 13), masing-masing {num(K.ROOM_AREA)} m² termasuk KM 1,5 × 1,5 m"],
    ["Kamar pengelola", "1 unit, 6,0 × 4,75 m + KM + pantry, di depan (mengawasi gerbang & parkir)"],
    ["Parkir", f"2 mobil + {len(K.MOTOR_SLOTS)} motor (bisa ditambah ±6 motor di taman belakang)"],
    ["Biaya total konvensional", f"{rp(CK['total'])} (tanpa tanah)"],
    ["Biaya total modular", f"{rp(CM['total'])} (tanpa tanah)"],
    ["Sewa rata-rata", f"{rp(RENT, 2)}/bulan (non-AC); opsi AC {rp(RENT_AC, 2)} — semua < Rp 2 juta"],
    ["Pendapatan bersih/tahun (okupansi 85%, setelah opex & pajak)", rp(R["noi"], 1)],
    ["Payback sederhana", f"konvensional ± {num(PB_K)} tahun, modular ± {num(PB_M)} tahun"],
], widths=[6.0, 11.0])

doc.add_heading("2. Asumsi", level=1)
bullets([
    "Lokasi: kota menengah di Jawa (mis. Yogyakarta, Semarang, Malang, Solo), kawasan permukiman dekat kampus/kantor. Harga per November 2026, tanpa harga tanah.",
    f"Regulasi (wajib dicek ke KRK/PKKPR & RDTR setempat): GSB depan {num(K.GSB, 0)} m (jalan lingkungan ± {num(K.ROAD_W, 0)} m), KDB maks 60%, KLB maks 1,2 untuk 2 lantai (perlu ≥ 1,8 untuk lantai 3), KDH min 10–20%, tinggi maks 3–4 lantai.",
    "Muka tanah menghadap jalan di sisi 14 m dan diasumsikan menghadap UTARA, sehingga dinding samping panjang menghadap timur–barat (perlu peneduh/kisi-kisi). Bila orientasi berbeda, layout tetap berlaku; hanya peneduh yang disesuaikan.",
    "Tanah datar, daya dukung sedang (pondasi telapak cukup); penyelidikan tanah (sondir) tetap disarankan.",
    "Struktur beton bertulang SNI 2847 & beban gempa SNI 1726; dinding bata ringan (AAC) 10 cm + plester (tebal jadi ± 15 cm).",
    f"Tinggi lantai ke lantai {num(K.FLOOR_H)} m, pelat {int(K.SLAB_T * 100)} cm. Atap sementara baja ringan + skylight di atas pelat dak (roof deck) agar lantai 3 bisa ditambah kemudian.",
    "Penyewa membayar listrik sendiri (token per kamar); sewa sudah termasuk air dan internet.",
    "Interpretasi syarat jendela: setiap kamar punya jendela di sisi belakang (dinding luar, menghadap celah samping/taman/halaman depan) dan bukaan di sisi depan (bovenlicht di atas pintu + jendela KM ke koridor), sehingga terjadi ventilasi silang.",
])

doc.add_heading("3. Konsep tapak dan program ruang", level=1)
para("Massa bangunan dibuat memanjang dengan koridor tengah 2,0 m dan dua deret kamar (Blok A kiri, Blok B kanan). "
     "Halaman depan 6 m menampung parkir, celah 1,25 m di kedua sisi menjadi sumur cahaya & jalur ventilasi untuk jendela belakang kamar, "
     "dan taman belakang 3 m untuk resapan, septic/IPAL, toren dan jemuran.")
image("site-plan", 10.5, "Gambar 1. Site plan skematik")
table([
    ["Ruang", "Jumlah", "Ukuran", "Keterangan"],
    ["Kamar sewa + KM dalam", f"{N}", "3,0 × 4,75 m (14,25 m²)", "kamar tidur ± 10 m² + KM 2,25 m²"],
    ["Kamar pengelola/penjaga", "1", "6,0 × 4,75 m (28,5 m²)", "KM + pantry, jendela ke depan"],
    ["Tangga", "1", "3,0 × 4,75 m", "tangga lurus 18 anak tangga, lebar 1,1 m"],
    ["Koridor", "2 lantai", "2,0 × 21 m", "pintu depan & pintu belakang (jalur darurat)"],
    ["Parkir mobil", "2", "2,5 × 5,0 m", "tegak lurus, grass block"],
    ["Parkir motor", f"{len(K.MOTOR_SLOTS)}", "0,8 × 2,0 m", "2 baris dengan lorong 1 m"],
    ["Taman belakang", "1", "14 × 3 m", "septic/IPAL, toren, jemuran, resapan"],
], widths=[4.2, 1.8, 4.2, 6.8])

doc.add_heading("4. Denah lantai 1 dan 2", level=1)
para("Setiap kamar memakai modul yang sama (3,0 m) sehingga mudah dibangun berulang dan cocok untuk sistem modular. "
     "KM diletakkan di sudut sisi koridor agar pipa air bersih/kotor terkumpul di dekat koridor (shaft mudah dirawat) dan "
     "dinding belakang kamar bebas untuk jendela besar 1,5 × 1,2 m.")
image("denah-lantai1", 11.0, "Gambar 2. Denah lantai 1 (11 kamar sewa + kamar pengelola)")
image("denah-lantai2", 11.0, "Gambar 3. Denah lantai 2 (13 kamar sewa)")

doc.add_heading("5. Model 3D BIM (FreeCAD)", level=1)
para("Model dibuat dengan workbench BIM: Site > Building > Level (Lantai_1, Lantai_2) berisi Arch Wall, kolom & pelat (Arch Structure), "
     "pintu dan jendela (Arch Window yang memotong dinding) serta tangga. Tinggi lantai, tebal dinding, pelat dan kolom terhubung ke "
     "spreadsheet Params. Volume transparan biru menunjukkan rencana ekspansi lantai 3.")
image("lantai1-3d", 15.0, "Gambar 4. Lantai 1 tanpa lantai atas (terlihat kamar, KM, tangga)")
image("ekspansi-lantai3", 13.0, "Gambar 5. Massing dengan ekspansi lantai 3 (transparan)")
image("tampak-samping", 15.0, "Gambar 6. Tampak samping (jendela belakang kamar ke celah samping)")

doc.add_heading("6. Prinsip arsitektur dan teknik sipil", level=1)
doc.add_heading("6.1 Struktur", level=2)
bullets([
    "Grid kolom: arah memanjang 3,0 m (8 as, 1–8); arah melintang 4,75 – 2,0 – 4,75 m (as A–D). Bentang pendek = balok hemat (± 20/35 cm untuk 4,75 m, 15/25 cm untuk 2–3 m).",
    "Kolom 25 × 25 cm (lantai 1 disarankan 30 × 30 cm agar siap 3 lantai), pelat 12 cm, sloof 20/30 cm.",
    "Pondasi telapak (footplat) ± 1,0 × 1,0 m per kolom dihitung untuk 3 lantai; tulangan stek kolom di atap disiapkan untuk ekspansi.",
    "Dinding pemisah antar kamar sekaligus dinding akustik; gunakan bata ringan 10 cm plester dua sisi atau bata merah untuk dinding antar kamar bila ingin lebih kedap.",
])
doc.add_heading("6.2 Sempadan, KDB, KLB, KDH", level=2)
table([
    ["Aturan (asumsi)", "Batas", "Rencana", "Status"],
    ["GSB depan", f"{num(K.GSB, 0)} m", f"{num(K.Y0, 0)} m", "OK"],
    ["Jarak samping", "0–1 m (rumah deret)", "1,25 m", "OK, lebih longgar"],
    ["KDB", "60%", f"{num(K.KDB * 100)}%", "OK"],
    ["KLB (2 lantai)", "1,2", num(K.KLB, 2), "OK"],
    ["KLB (bila 3 lantai)", "perlu ≥ 1,8", num(K.KLB * 1.5, 2), "cek RDTR"],
    ["KDH", "10–20%", "± 22% (taman belakang + celah samping kerikil/rumput)", "OK"],
], widths=[4.0, 3.2, 6.0, 3.8])
doc.add_heading("6.3 Cahaya dan ventilasi", level=2)
bullets([
    "Jendela kamar 1,5 × 1,2 m = 1,8 m² ≈ 18% luas kamar (syarat umum ≥ 10% untuk cahaya dan ≥ 5% untuk ventilasi).",
    "Ventilasi silang: udara masuk dari jendela belakang, keluar lewat bovenlicht pintu ke koridor, lalu naik lewat skylight/ventilasi atap (efek cerobong).",
    "Celah samping 1,25 m: pakai finishing dinding terang, kaca nako/jalusi buram untuk privasi, dan kisi peneduh di sisi barat.",
    "KM punya jendela/kisi ventilasi sendiri ke koridor; exhaust fan kecil untuk lantai 1.",
])
image("potongan", 15.0, "Gambar 7. Potongan melintang: cahaya & ventilasi silang, rencana lantai 3")
doc.add_heading("6.4 Keselamatan, utilitas, dan perawatan", level=2)
bullets([
    "Dua jalur keluar: pintu depan dan pintu belakang koridor; lampu darurat dan APAR di setiap lantai.",
    "Air hujan dari atap ke sumur resapan di celah samping dan taman belakang; septic biofilter komunal di belakang (jauh dari sumur).",
    "Listrik 1 meter per kamar memudahkan penagihan; shaft pipa di dekat koridor memudahkan perbaikan tanpa masuk kamar.",
    "Akses kunci digital/CCTV di gerbang yang terpantau dari kamar pengelola.",
])

doc.add_heading("7. Feng shui (prinsip praktis)", level=1)
bullets([
    "Pintu utama di tengah depan menerima qi dari jalan. Karena koridor lurus depan–belakang (qi lewat terlalu cepat), letakkan kolam kecil/tanaman pot dan karpet di dekat pintu depan, serta pintu belakang dibuat berupa pintu solid yang biasanya tertutup.",
    "Tangga tidak menghadap langsung pintu utama (posisinya di samping koridor dan naik tegak lurus), sehingga energi tidak 'mengalir keluar'.",
    "Kamar pengelola di depan kanan: posisi 'komando' yang bisa melihat gerbang, baik untuk keamanan dan sesuai prinsip penjaga di depan.",
    "KM tidak berada di tengah bangunan dan tidak menghadap pintu masuk utama; pintu kamar tidak saling berhadapan lurus dengan pintu KM.",
    "Septic tank dan toren di belakang, bukan di depan. Halaman depan dijaga terang, bersih, dan ada sedikit hijau/air (elemen kayu & air).",
    "Bentuk bangunan persegi panjang utuh (tanpa sudut hilang) dianggap stabil; tempat tidur diletakkan di dinding solid, tidak segaris dengan pintu.",
])

doc.add_heading("8. Konvensional vs modular", level=1)
table([
    ["Aspek", "Konvensional (RC frame + bata ringan)", "Modular (rangka baja ringan/precast + panel, KM pabrikasi)"],
    ["Biaya bangunan", f"± Rp {num(RATE['konv'], 1)} jt/m² → {rp(CK['bld'])}", f"± Rp {num(RATE['mod'], 1)} jt/m² → {rp(CM['bld'])}"],
    ["Waktu bangun", "7–8 bulan", "4–5 bulan (modul dibuat paralel)"],
    ["Mutu", "tergantung tukang & pengawasan", "lebih seragam (dibuat di pabrik)"],
    ["Akustik & panas", "baik (massa dinding besar)", "perlu insulasi tambahan (rockwool) di dinding & atap"],
    ["Ekspansi lantai 3", "mudah bila kolom/pondasi disiapkan", "mudah (modul ditumpuk), perlu cek sambungan"],
    ["Ketersediaan", "tukang ada di mana-mana", "pemasok terbatas, butuh akses truk/crane"],
    ["Perizinan & bank", "paling umum", "bisa, tapi lampirkan sertifikat produk/struktur"],
    ["Rekomendasi", "struktur utama (pondasi, kolom, pelat) konvensional", "hibrid: KM pabrikasi + dinding panel AAC untuk mempercepat"],
], widths=[3.2, 6.6, 7.2])
para("Rekomendasi: sistem HIBRID — rangka beton konvensional (aman gempa, mudah izin, mudah ditambah lantai) dengan dinding panel AAC dan "
     "unit KM pabrikasi yang berulang. Ini memangkas waktu ± 2 bulan sehingga pendapatan sewa mulai lebih awal.", italic=True)

doc.add_heading("9. Estimasi biaya (tanpa tanah)", level=1)
rows = [["Komponen", "Konvensional", "Modular"],
        [f"Bangunan {num(GFA, 0)} m²", rp(CK["bld"]), rp(CM["bld"])]]
for name, v in SITE:
    rows.append([name, rp(v), rp(v)])
rows += [[f"Perabot {N} kamar (Rp {num(FURN_ROOM)} jt/kamar) + kamar pengelola", rp(CK["furn"]), rp(CM["furn"])],
         ["Perizinan (PBG, SLF), gambar kerja & hitungan struktur", rp(SOFT), rp(SOFT)],
         ["Cadangan tak terduga 10%", rp(CK["cont"]), rp(CM["cont"])],
         ["TOTAL", rp(CK["total"]), rp(CM["total"])],
         ["Per kamar sewa", rp(CK["total"] / N), rp(CM["total"] / N)]]
table(rows, widths=[9.0, 4.0, 4.0])
para("Opsi AC per kamar menambah ± Rp 4,5 jt/kamar (± Rp 108 jt total) dan menaikkan sewa ke ± Rp 1,9 jt.", size=9.5)

doc.add_heading("10. Sewa, pendapatan, dan payback", level=1)
rows = [["Pos (per tahun)", "Nilai"],
        [f"Pendapatan potensial ({N} × {rp(RENT, 2)} × 12)", rp(R["gross"], 1)],
        [f"Pendapatan efektif (okupansi {int(OCC * 100)}%)", rp(R["eff"], 1)]]
for name, v in OPEX:
    rows.append([f"− {name}", rp(v, 1)])
rows += [[f"− Perawatan {int(MAINT * 100)}% dari pendapatan efektif", rp(MAINT * R['eff'], 1)],
         [f"− PPh final sewa {int(TAX * 100)}%", rp(R["tax"], 1)],
         ["Pendapatan bersih (NOI setelah pajak)", rp(R["noi"], 1)],
         ["Payback konvensional", f"± {num(PB_K)} tahun (+ ± 8 bulan masa bangun)"],
         ["Payback modular/hibrid", f"± {num(PB_M)} tahun (+ ± 5 bulan masa bangun)"],
         ["Yield bersih", f"{num(R['noi'] / CK['total'] * 100)}% (konv.) / {num(R['noi'] / CM['total'] * 100)}% (modular)"]]
table(rows, widths=[11.0, 6.0])
para("Sensitivitas payback (tahun, biaya konvensional):", bold=True)
rents = [1.4, 1.6, 1.8]; occs = [0.75, 0.85, 0.95]
rows = [["Sewa / okupansi"] + [f"{int(o * 100)}%" for o in occs]]
for rr in rents:
    rows.append([rp(rr, 2) + "/bln"] + [num(CK["total"] / noi(rr, o)["noi"]) for o in occs])
table(rows, widths=[5.0, 4.0, 4.0, 4.0])

doc.add_heading("11. Rencana ekspansi", level=1)
bullets([
    "Tahap 1 (sekarang): 2 lantai, 24 kamar + pengelola. Pondasi, kolom lantai 1 dan tangga dirancang untuk 3 lantai.",
    f"Tahap 2: tambah lantai 3 dengan pola sama (± 13 kamar, ± {num(K.FOOTPRINT, 0)} m², perkiraan Rp 1,0–1,1 M termasuk perabot). Atap baja ringan sementara dibongkar, tangga diteruskan, roof deck pindah ke atas lantai 3 untuk jemuran.",
    "Syarat: KLB setempat ≥ 1,8 dan PBG perubahan; cek kapasitas listrik & septic (tambah modul biofilter).",
    "Alternatif tanpa menambah lantai: ubah sebagian kamar lantai 1 menjadi kamar AC premium (sewa Rp 1,9 jt) setelah permintaan terbukti.",
])

doc.add_heading("12. Catatan dan langkah berikut", level=1)
bullets([
    "Ini konsep skematik, bukan gambar kerja. Angka biaya ± 15–20%; minta RAB dari 2–3 kontraktor setelah gambar kerja.",
    "Cek KRK/PKKPR untuk GSB, KDB, KLB, KDH dan peruntukan (kost > 10 kamar biasanya perlu izin usaha pondok boarding/PBG fungsi hunian).",
    "Lakukan sondir/uji tanah dan minta insinyur struktur menghitung untuk 3 lantai.",
    "Survei harga sewa pesaing di radius 1 km untuk memastikan Rp 1,5–1,7 jt realistis untuk kamar 14 m² dengan KM dalam.",
    "Berkas: kost/freecad/kost_konsep_v01.FCStd, kost/freecad/kost_konsep_v01*.py, gambar di kost/images/, laporan .docx dan PDF di kost/notes/.",
])

doc.save(OUT + ".docx")
print(OUT + ".docx")
print(f"N={N} GFA={GFA} capex konv={CK['total']:.1f} mod={CM['total']:.1f} NOI={R['noi']:.1f} PB {PB_K:.2f}/{PB_M:.2f}")
