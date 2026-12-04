# 06 – Kandang ayam bertingkat v01 (lahan 8 × 15 m)

Tanggal: 2026-12-04

## Berkas
- Model: `kandang/freecad/kandang-ayam_v01.FCStd` (dokumen FreeCAD `Kandang_Ayam_v01`, 214 objek, 0 error)
- Skrip:
  - `kandang/freecad/kandang-ayam_v01_layout.py`: data tata letak bersama (Params + semua koordinat, kapasitas)
  - `kandang/freecad/kandang-ayam_v01.py`: model BIM + peralatan. `g = {"AUTORUN": False}; exec(open(p, encoding="utf-8-sig").read(), g); g["build_all"](); g["save"](); g["render"]()`
  - `kandang/freecad/kandang-ayam_v01_report.py`: laporan lengkap .docx (`kandang/notes/`), PDF lewat Word COM ke `kandang/notes/kandang-ayam_v01_laporan_2026-12-04.pdf` (11 hal)
  - `kandang/freecad/kandang-ayam_v01_plans.py`: denah + potongan berdimensi (python user, matplotlib)
- Ekspor (`kandang/images/kandang-ayam_v01_*_2026-12-04.png`): denah, potongan, eksterior, isometrik-tanpa-atap, lorong-petelur, lorong-broiler, detail-sangkar, ruang-servis, denah-atas, tampak-selatan, tampak-timur

## Konsep
- Bangunan 13,0 × 5,6 m, peil +0,30 m, tepi atap 2,80 m, bubungan ±4,5 m dari tanah. Sisa lahan: 1 m di ujung, 1,2 m di samping (apron beton + drainase, pagar BRC, gerbang dengan bak celup).
- Kandang terbuka: dinding rendah 0,6 m, kawat ram di atasnya, tirai terpal gulung, atap monitor (celah 0,4 m) untuk ventilasi bubungan, 1 kipas exhaust 36" per zona di dinding ujung.
- Ruang servis 2,2 m di tengah memisahkan zona PETELUR (barat) dan BROILER (timur), masing-masing dengan pintu sendiri (biosekuriti, all-in all-out). Isi: bak celup kaki, rak sepatu, wastafel, rak telur + meja sortir, meja vaksin + kulkas vaksin, gudang pakan 2 palet, toren 500 L di dudukan 1,9 m + filter + medikator (vitamin/vaksin lewat air minum), panel listrik + kotak sambung IoT, jendela pantau ke tiap zona.
- Tiap zona: 4 muka sangkar (1 baris tunggal di tiap dinding + baris ganda punggung-ke-punggung), 3 modul × 1,2 m, 3 tingkat (lantai 0,40 / 0,96 / 1,52 m; talang telur tertinggi ±1,5 m). Lorong kerja 1,3 m ×2 + lorong melintang 0,9 m + lorong ujung 0,7 m = jalur keliling.
- Petelur: lantai kawat miring 8°, telur menggelinding ke talang depan di bawah tempat pakan. Broiler: lantai slat plastik datar.
- Tiap tingkat: tempat pakan U galvanis di depan, jalur nipel PVC ¾" + regulator di ujung baris (dekat ruang servis), baki kotoran tarik ke lorong.
- Pintu keluar kotoran di ujung barat (gerobak sorong), pintu panen broiler 1,2 m di ujung timur, bak kompos beratap di sudut timur laut.
- Kapasitas: petelur 432 ekor (4/petak, 450 cm²/ekor), broiler 288 ekor per siklus (8/modul/tingkat, ±30 kg/m² saat panen 2 kg).

## Provisi IoT (belum dirancang, hanya disiapkan; warna oranye di model)
- Rak kabel di atas tiap lorong kerja (2,55 m) tersambung lewat lorong melintang ke kotak sambung di ruang servis; lampu LED digantung dari rak yang sama.
- Plat dudukan sensor: suhu/RH di 1,3 m dan NH3 di 0,35 m pada ujung baris ganda, lux di rak kabel, dudukan CCTV di lorong melintang, plat motor feeder di ujung jauh tiap muka sangkar.
- Ruang untuk meter air di pipa header setelah medikator.

## Parametrik
- Params sheet (alias Bahasa Indonesia); `bld_l`, `bld_w`, `bld_y` diturunkan dengan rumus.
- Hidup lewat ekspresi: pelat lantai (panjang/lebar/tebal/posisi), tinggi & tebal dinding, tinggi & peil kolom, tinggi Level. Diuji 2026-12-04: knee_h 600→800, eave_h 2800→3000, hub_l 2200→2600 memperbarui objek, lalu dikembalikan.
- Peralatan (sangkar, pipa, atap, isi ruang servis) dibangkitkan skrip dari Params: ubah Params lalu jalankan ulang `build_all()` (membuka dokumen baru, nilai Params dipertahankan).

## Isu terbuka
- Posisi dinding (garis dasar Draft) tidak terikat ekspresi; perubahan tata letak perlu `build_all()`.
- Ayam di model hanya ilustrasi (2 per petak petelur, 4 per modul broiler), bukan jumlah sebenarnya.
- Belum dihitung: struktur atap/kolom, RAB, kebutuhan listrik kipas + lampu, kapasitas toren vs konsumsi (petelur ±0,25 L/ekor/hari ≈ 110 L + broiler akhir siklus ±0,35 L ≈ 100 L → ±210 L/hari; toren 500 L cukup ±2 hari, perlu suplai rutin/pelampung).

## Laporan (2026-12-04)
- Asumsi harga Des 2026: telur kandang Rp 22 rb/kg, ayam hidup Rp 22 rb/kg, pakan layer Rp 8 rb, broiler Rp 9,2 rb, DOC Rp 7 rb, pullet Rp 75 rb (asumsi).
- Hasil: biaya bangun ±Rp 296 jt, modal ternak ±Rp 56 jt, hasil bersih ±Rp 26 jt/th, payback ±11 th (margin tipis; sensitif harga).
