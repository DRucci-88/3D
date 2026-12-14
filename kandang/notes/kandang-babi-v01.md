# Kandang babi modern v01 (lahan 30 × 30 m)

Tanggal: 2026-12-07

## Berkas
- Model: `kandang/freecad/kandang-babi_v01.FCStd` (dokumen FreeCAD `Kandang_Babi_v01`, 108 objek, 0 error)
- Skrip:
  - `kandang-babi_v01_layout.py`: data tata letak bersama (meter; pen, zona tapak, Params, kapasitas)
  - `kandang-babi_v01.py`: model 3D + render. `g = {"AUTORUN": False}; exec(open(r"C:\le\3d\kandang\freecad\kandang-babi_v01.py", encoding="utf-8-sig").read(), g); g["build_all"](); g["save"](); g["render"]()`
  - `kandang-babi_v01_plans.py`: denah tapak, denah kandang, potongan berdimensi (python user, matplotlib)
  - `kandang-babi_v01_report.py`: laporan singkat .docx; PDF lewat Word COM:
    `$w = New-Object -ComObject Word.Application; $d = $w.Documents.Open("<docx>"); $d.SaveAs([ref]"<pdf>", [ref]17); $d.Close(); $w.Quit()`
- Gambar (`kandang/images/kandang-babi_v01_*_2026-12-07.png`): denah-tapak, denah-kandang, potongan, eksterior, isometrik-tanpa-atap, isometrik-barat-laut, lorong-pakan, detail-beranak, detail-sapih-penggemukan, limbah-biogas, denah-atas, tampak-selatan, tampak-timur
- Laporan: `kandang/notes/kandang-babi_v01_laporan_2026-12-07.docx` + `.pdf`

## Referensi (dari user)
- gdm.id/kandang-ternak-babi: ukuran pen kasar (dewasa 3×2 m, induk/beranak 2,5×1,5 m, anak 1×1 m), ventilasi + cahaya, selokan tiap pen ke penampungan di luar, kotoran sejauh mungkin, bersihkan tiap 3 hari.
- kumparan (5 rekomendasi kandang kekinian): kandang tunggal (depan 2,5 m, belakang 2 m), kandang ganda saling berhadapan, ventilasi baik, sistem buang kotoran efisien.
- Scribd "DED Kandang Babi Modern": hanya deskripsi yang terbaca (denah, potongan, detail kolom/pondasi, saluran). Ukuran rinci memakai praktik umum + batas minimum Direktif UE 2008/120/EC.

## Konsep
- Siklus penuh: 12 induk + 2 pejantan, ±260 babi jual/tahun (2,2 kelahiran × 10 sapih).
- Kandang utama 22 × 12 m, sumbu timur-barat, peil +0,30, dinding bata 1,0 m + kawat ram + tirai gulung, tepi atap +3,30 dari tanah, atap panel sandwich 20° + monitor (celah 0,40).
- Penampang (y): lorong kotoran 0,90 | pen 4,20 | lorong pakan 1,50 | pen 4,20 | lorong kotoran 0,90.
- Baris utara: PJ1-2 pejantan (2,5 m), BT1-3 induk bunting kelompok 4 ekor + sekat makan 0,6 m (3,0 m), BR1-4 beranak + crate 0,62×2,30 + kotak penghangat + lampu (1,93 m).
- Baris selatan: PG1-6 penggemukan 12 ekor + feeder kering (2,78 m), SP1-2 sapih 15 ekor + lantai slat +0,35 + lampu (2,5 m).
- Tiap pen: palung beton/feeder di depan, 2 nipel di dinding belakang, pintu kotoran 0,6 m ke selokan 0,30 tertutup kisi (1 % ke timur).
- Utilitas: pipa pengkabutan di atas pen, 6 kipas sirkulasi, LED lorong, pipa air dari menara 2×1000 L, gerobak pakan.
- Tapak: selatan = gerbang + celup roda, kantor/ganti/mandi, gudang pakan di pagar, ramp muat di pagar, menara air, genset biogas. Timur = bak penampung → digester kubah Ø3,5 → bak outlet → kolam 2 sel; separator + rumah kompos. Barat laut = karantina 2 pen + lubang bangkai. Pohon di barat & utara.

## Isu terbuka
- Params sheet hanya mencatat nilai; tidak ada ekspresi. Ubah `kandang-babi_v01_layout.py`, lalu jalankan ulang `build_all()` dan skrip plans.
- Belum dihitung: RAB, struktur atap/pondasi, listrik, volume digester vs. produksi kotoran.
- Babi di model hanya ilustrasi, bukan jumlah sebenarnya.
- Pintu barat dipakai bersama untuk orang dan babi keluar (lahan kecil); pertimbangkan pintu samping khusus orang di v02.

## Penampil web 3D (2026-12-14)
- Folder `kandang/web/` (three.js, tanpa build): `npx http-server C:\le\3d\kandang\web -p 8091 -c-1` lalu buka http://localhost:8091/. Detail di `web/README.md`.
- Model GLB (Draco, ~1,7 MB) diekspor dari `blender/kandang-babi_v01.blend` lewat `web/tools/export_glb.py` (headless). Fitur: fly-in + preset kamera, toggle atap/dinding/tapak/X-ray, zona pen & fasilitas bisa diklik, babi & kipas bergerak, aliran udara, aliran limbah ke biogas, slider siang-malam, dimensi + alat ukur.
- Gambar: `images/kandang-babi_v01_web-viewer*_2026-12-14.png`.

