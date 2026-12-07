"""Short report (Bahasa Indonesia) for the pig barn v01 as .docx in kandang-babi/notes/.
The PDF is made from it with MS Word (COM), see the PowerShell line at the bottom of notes/kandang-babi-v01.md.
Needs python-docx and the images from kandang-babi_v01.py render() and kandang-babi_v01_plans.py.
"""
import os
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATE = "2026-12-07"
OUT_DOCX = os.path.join(ROOT, "notes", f"kandang-babi_v01_laporan_{DATE}.docx")
L = {}
exec(open(os.path.join(HERE, "kandang-babi_v01_layout.py"), encoding="utf-8-sig").read(), L)
CAP = L["capacity"]()


def IMG(n):
    return os.path.join(ROOT, "images", f"kandang-babi_v01_{n}_{DATE}.png")


def num(v, d=1):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin = sec.right_margin = Cm(2.0)
sec.top_margin = sec.bottom_margin = Cm(1.8)
st = doc.styles["Normal"]
st.font.name = "Calibri"; st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
ACC = RGBColor(0x1F, 0x4E, 0x6B)
for h, sz in (("Heading 1", 15), ("Heading 2", 12)):
    doc.styles[h].font.color.rgb = ACC; doc.styles[h].font.size = Pt(sz); doc.styles[h].font.name = "Calibri"


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hexcolor)
    tcPr.append(sh)


def table(rows, widths=None):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            c = t.cell(i, j); c.text = ""
            run = c.paragraphs[0].add_run(str(v)); run.font.size = Pt(9.5)
            if i == 0:
                run.bold = True; shade(c, "D6E6EF")
    if widths:
        for row in t.rows:
            for j, w in enumerate(widths):
                row.cells[j].width = Cm(w)
    doc.add_paragraph()


def para(text, bold=False, italic=False, size=None):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = bold; r.italic = italic
    if size:
        r.font.size = Pt(size)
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


# ================================================================ content
t = doc.add_heading("Kandang Babi Modern v01 — Lahan 30 × 30 m", level=0)
para(f"Konsep desain, {DATE}. Model FreeCAD: kandang-babi/freecad/kandang-babi_v01.FCStd", italic=True, size=9)

doc.add_heading("1. Ringkasan", level=1)
para("Usaha babi siklus penuh (pembibitan sampai penggemukan) untuk 12 induk dan 2 pejantan dalam lahan 900 m². "
     "Semua ternak berada dalam satu kandang utama 22 × 12 m yang terbuka samping (ventilasi alami), "
     "dengan lorong pakan di tengah dan pen menghadap lorong. Kotoran dialirkan lewat selokan tertutup ke bak penampung, "
     "lalu diolah di digester biogas dan kolam stabilisasi, sehingga kandang tetap bersih dan bau terkendali. "
     "Dengan asumsi 2,2 kelahiran per induk per tahun dan 10 anak disapih, unit ini menghasilkan sekitar 260 babi siap jual per tahun.")
image("eksterior", 16.5, "Gambar 1. Tampak tapak dari tenggara")

doc.add_heading("2. Pembagian lahan", level=1)
table([
    ["Zona", "Isi", "Letak"],
    ["Kandang utama", "22 × 12 m, peil +0,30 m, 18 pen", "tengah, sumbu panjang timur-barat"],
    ["Pintu masuk & biosekuriti", "gerbang + kolam celup roda, kantor + ruang ganti/mandi (kotor → bersih), papan biosekuriti", "selatan"],
    ["Logistik", "gudang pakan di tepi pagar, menara air 2 × 1.000 L, ramp muat babi di pagar (truk tetap di luar)", "selatan"],
    ["Pengolahan limbah", "bak penampung, digester biogas kubah tetap Ø3,5 m, bak outlet, separator + rumah kompos, kolam stabilisasi 2 sel, genset biogas", "timur (hilir)"],
    ["Karantina & bangkai", "kandang isolasi 2 pen untuk babi baru/sakit, lubang bangkai beton bertutup", "barat laut, terpisah"],
    ["Penyangga hijau", "pohon peneduh/penahan angin di sisi barat dan utara, rumput", "barat & utara"],
], [3.5, 9.0, 4.5])
image("denah-tapak", 16.0, "Gambar 2. Denah tapak 30 × 30 m")

doc.add_heading("3. Kandang utama", level=1)
bullets([
    "Dinding bata 1,0 m di atas lantai (mudah dicuci), di atasnya kawat ram + tirai terpal gulung; atap panel sandwich berinsulasi 20° dengan ventilasi bubungan (monitor). Udara panas keluar di bubungan, angin silang masuk dari samping.",
    "Lantai beton kasar miring 2 % ke belakang pen. Tiap pen punya pintu kotoran 0,6 m ke lorong kotoran 0,9 m yang berisi selokan 0,3 m tertutup kisi, miring 1 % ke timur menuju bak penampung.",
    "Baris utara (bersih/pembibitan): 2 pen pejantan, 3 pen kelompok induk bunting dengan sekat makan individu (4 induk per pen), 4 pen beranak dengan crate 0,62 × 2,30 m, kotak penghangat anak dan lampu pemanas.",
    "Baris selatan: 6 pen pembesaran-penggemukan (12 ekor per pen) dengan feeder otomatis kering, 2 pen sapih dengan lantai slat plastik +0,35 m dan lampu pemanas, bersebelahan dengan pen beranak.",
    "Air minum: pipa PVC dari menara air di sepanjang dinding belakang pen, 2 nipel per pen pada tinggi sesuai umur. Pendinginan: pipa pengkabutan di atas pen + 6 kipas sirkulasi. Lampu LED di lorong.",
    "Pintu baja di kedua ujung lorong pakan dengan bak celup kaki. Pintu barat untuk orang, pakan dan babi keluar ke ramp muat; pintu timur untuk pembersihan dan arah limbah.",
])
rows = [["Kode", "Fungsi", "Jumlah pen", "Ekor/pen", "Luas/ekor (m²)", "Acuan umum (m²/ekor)"]]
ref = {"boar": "≥ 6 (10 bila untuk kawin)", "gest": "≥ 2,25 (kelompok)", "farrow": "± 4–7 per pen",
       "nursery": "0,3–0,4 (s.d. 30 kg)", "finish": "0,65–1,0 (s.d. 110 kg)"}
nm = {"boar": ("PJ", "Pejantan"), "gest": ("BT", "Induk kering/bunting"), "farrow": ("BR", "Beranak"),
      "nursery": ("SP", "Sapih"), "finish": ("PG", "Pembesaran-penggemukan")}
for k in ("boar", "gest", "farrow", "nursery", "finish"):
    n, h, a = CAP[k]
    rows.append([nm[k][0], nm[k][1], str(n), str(h // n), num(a, 2), ref[k]])
table(rows, [1.3, 4.6, 2.0, 1.8, 2.6, 4.7])
para("Acuan luas mengikuti batas minimum yang lazim dipakai (mis. Direktif UE 2008/120/EC untuk babi) dan praktik peternakan tropis; "
     "semua pen di desain ini memenuhi atau melebihi batas tersebut.", italic=True, size=8.5)
image("denah-kandang", 16.5, "Gambar 3. Denah kandang utama berdimensi")
image("potongan", 16.5, "Gambar 4. Potongan melintang: ventilasi silang dan bubungan, selokan, lantai miring")

doc.add_heading("4. Alur ternak dan kapasitas", level=1)
bullets([
    "Induk bunting (BT) → masuk pen beranak (BR) ±1 minggu sebelum melahirkan → anak disapih umur ±4 minggu → induk kembali ke BT, anak pindah ke pen sapih (SP) di seberang lorong.",
    "Anak sapih tinggal ±6 minggu di SP (rata-rata ±30 ekor, kapasitas 30), lalu pindah ke pen penggemukan (PG) ±14 minggu (rata-rata ±69 ekor, kapasitas 72) sampai ±100 kg.",
    "Pen beranak: 26 kelahiran/tahun × 6 minggu (termasuk cuci & kosongkan) = 158 pen-minggu dari 208 yang tersedia (76 %).",
    "Pengeluaran babi: dari PG lewat pintu barat ke ramp muat di pagar, sehingga truk pembeli tidak pernah masuk ke dalam lahan.",
])

doc.add_heading("5. Kebersihan, bau, dan limbah", level=1)
bullets([
    "Pembersihan harian dengan sekop + semprot air bertekanan; sanitasi menyeluruh dengan disinfektan saat pen dikosongkan (all-in all-out per pen). Referensi menyarankan pembersihan rutin minimal tiap 3 hari.",
    "Kotoran cair + air cucian → selokan → bak penampung → digester biogas (gas untuk genset/lampu pemanas) → bak outlet → kolam anaerob → kolam aerob. Padatan disaring di separator dan dikomposkan di rumah kompos beratap untuk dijual sebagai pupuk.",
    "Limbah dan kolam ditempatkan di sisi timur (hilir) dan sejauh mungkin dari pintu masuk, sesuai saran referensi untuk menjauhkan penampungan kotoran dari kandang.",
])
image("limbah-biogas", 15.0, "Gambar 5. Jalur limbah: bak penampung, digester biogas, rumah kompos")

doc.add_heading("6. Biosekuriti (penting untuk ASF / demam babi Afrika)", level=1)
bullets([
    "Satu gerbang dengan kolam celup roda; pagar BRC 1,8 m keliling lahan.",
    "Orang: kantor → ruang ganti kotor → mandi → ruang ganti bersih (baju & sepatu bot kandang) → bak celup kaki → kandang.",
    "Pakan diterima di gudang di tepi pagar; babi keluar lewat ramp di pagar; truk tidak masuk.",
    "Babi baru diisolasi ±30 hari di kandang karantina barat laut sebelum digabung; bangkai dikubur/dibakar di lubang bangkai, tidak dibuang ke luar.",
    "Tidak memberi sisa makanan dapur (swill) yang belum dimasak; pengendalian tikus, lalat dan burung (kawat ram).",
])

doc.add_heading("7. Gambar 3D", level=1)
image("isometrik-tanpa-atap", 16.5, "Gambar 6. Isometrik tanpa atap")
image("lorong-pakan", 16.5, "Gambar 7. Lorong pakan: pen beranak (kanan) dan sapih/penggemukan (kiri)")
image("detail-beranak", 15.0, "Gambar 8. Pen beranak: crate, kotak penghangat anak, lampu pemanas")
image("tampak-timur", 15.0, "Gambar 9. Tampak timur: atap monitor, digester, rumah kompos")

doc.add_heading("8. Catatan dan langkah berikut", level=1)
bullets([
    "Referensi: gdm.id (kandang ternak babi) dan kumparan (5 rekomendasi kandang babi) terbaca; dokumen DED Scribd hanya terbaca deskripsinya (berisi denah, potongan, detail kolom/pondasi, saluran), jadi ukuran rinci di desain ini memakai praktik umum.",
    "Belum dihitung: RAB, struktur atap/pondasi, kebutuhan listrik, ukuran digester terhadap volume kotoran (±14 induk + ±100 babi muda ≈ 0,6–0,8 m³ kotoran+air per hari).",
    "Periksa izin lingkungan dan jarak ke permukiman setempat sebelum membangun; lahan 30 × 30 m relatif kecil sehingga pengolahan limbah wajib berjalan baik.",
    "Model, skrip dan gambar: kandang-babi/freecad/ (layout, model, plans, report) dan kandang-babi/images/.",
])

os.makedirs(os.path.dirname(OUT_DOCX), exist_ok=True)
doc.save(OUT_DOCX)
print(OUT_DOCX)
