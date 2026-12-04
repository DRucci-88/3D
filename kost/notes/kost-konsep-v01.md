# 05 – Kost konsep v01 (14 × 30 m)

Tanggal: 2026-11-15

## Berkas
- Model: `kost/freecad/kost_konsep_v01.FCStd` (dokumen FreeCAD `Kost_Konsep_v01`)
- Skrip:
  - `kost/freecad/kost_konsep_v01_layout.py` – data layout bersama (ukuran, kamar, parkir, KDB/KLB)
  - `kost/freecad/kost_konsep_v01.py` – model BIM (`g["build"]()`, `g["export_views"]()`); exec dengan `encoding="utf-8-sig"`
  - `kost/freecad/kost_konsep_v01_plans.py` – site plan, denah lt 1/2, potongan (matplotlib)
  - `kost/freecad/kost_konsep_v01_report.py` – laporan .docx; PDF via Word COM (SaveAs format 17)
- Ekspor: `kost/images/kost_konsep_v01_*_2026-11-15.png`, laporan `kost/notes/kost_konsep_v01_laporan_2026-11-15.docx` + `.pdf`

## Konsep
- Koridor tengah 2,0 m, dua deret kamar 4,75 m, celah samping 1,25 m, halaman depan 6 m (parkir 2 mobil + 12 motor), taman belakang 3 m.
- 24 kamar sewa 3,0 × 4,75 m (KM 1,5 × 1,5 m di sisi koridor) + kamar pengelola 6,0 × 4,75 m di depan kanan.
- KDB 57,5%, KLB 1,15. Siap ekspansi lantai 3 (butuh KLB ≥ 1,8).
- Biaya: konvensional ± Rp 2,68 M, modular ± Rp 2,52 M (tanpa tanah). Sewa rata-rata Rp 1,6 jt, okupansi 85%, NOI ± Rp 259 jt/th, payback ± 10,4 / 9,7 th.

## Isu terbuka
- Build penuh berat (±133 dinding, ±111 jendela): panggilan MCP bisa timeout walau proses tetap selesai; cek `get_rpc_status`.
- Mengubah `Params.floor_h` memperbarui tinggi dinding/kolom dan posisi Level, tetapi anak-anak Lantai_2 tidak ikut bergeser. Untuk mengubah tinggi lantai, ubah layout lalu jalankan ulang `build()`.
- Atap baja ringan sementara hanya digambar di potongan 2D, belum dimodelkan.
