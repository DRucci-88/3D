# Kandang babi v01 - penampil 3D (three.js)

Penampil web interaktif untuk model `kandang-babi_v01` (kandang babi farrow-to-finish, lahan 30 x 30 m). Tanpa build step.

## Menjalankan
```
npx http-server C:\le\3d\kandang\web -p 8091 -c-1
# buka http://localhost:8091/
```
Perlu internet (three.js r170 + Draco decoder dimuat dari jsDelivr / gstatic). Harus lewat HTTP (bukan file://) karena ES module + GLB.

## Fitur
- Fly-in awal, orbit damping, preset kamera (tombol / tombol angka 1-5): ikhtisar, jalan lorong pakan (walk-through, Esc/klik untuk berhenti), kandang beranak, area biogas, potongan atas.
- Lapisan: atap, dinding/tirai, fasilitas tapak, mode X-ray.
- Zona klik (28 pen + 13 fasilitas): hover = sorot, klik = panel info (ukuran, luas, kapasitas, fungsi) + fokus kamera. Data dari `zones.js`.
- Animasi: 93 babi (bergerak/bernafas), 6 kipas berputar, partikel aliran udara (biru masuk lewat tirai, oranye keluar lewat monitor atap), aliran limbah selokan -> bak -> digester -> outlet -> kolam (+ biogas ke genset).
- Slider waktu (siang/malam, tombol putar): matahari + langit (Sky), bintang, bayangan, lampu LED lorong & lampu pemanas menyala malam hari.
- Dimensi (CSS2D), kode pen, alat ukur jarak (klik 2 titik).
- Layar loading dengan progres, responsif (menu hamburger di layar sempit), resolusi otomatis turun bila FPS rendah.

## Berkas
- `index.html`, `main.js`, `style.css` - penampil
- `zones.js` - data zona (dibuat oleh `tools/gen_zones.py` dari `freecad/kandang-babi_v01_layout.py`; koordinat meter, x timur, y utara)
- `models/kandang-babi_v01.glb` - model (Draco, ~1,7 MB, tanpa material; material dipasang di JS menurut nama objek)
- `tools/export_glb.py` - ekspor headless dari Blender; `tools/dump.py` - daftar objek .blend

## Pemetaan nama objek (GLB)
Satu objek per jenis komponen (nama dari FreeCAD, mis. `Atap_Sandwich_Panel`, `Kolom_Baja`). Material: tabel `RULES` di `main.js` (awalan nama -> material), meniru `RULES` di `blender/kandang-babi_v01_blender.py`.
- Atap: `Atap_Sandwich_Panel`, `Atap_Monitor`. Dinding/tirai: `Tirai_Gulung`, `Kawat_Ram`, `Dinding_Rendah_Bata`, `Pintu_Ujung_Lorong`. Fasilitas tapak: daftar `SITEP` di `main.js`.
- Dipecah oleh `export_glb.py`: babi `Pig_001..` / `Boar_01..` (dengan anak `*_snout`, pivot di kaki, dikurangi poligonnya ke 12 %), kipas `Fan_01_blades..` (pivot di tengah, berputar pada sumbu X lokal). Pen tidak ada sebagai objek: zona klik dibuat dari koordinat layout.

## Ekspor ulang GLB
```
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b C:\le\3d\kandang\blender\kandang-babi_v01.blend --python C:\le\3d\kandang\web\tools\export_glb.py
python C:\le\3d\kandang\web\tools\gen_zones.py   # bila layout berubah
```
Skrip tidak menyimpan .blend. Catatan: babi yang bersentuhan bisa tergabung menjadi satu klaster (93 objek hasil, bukan jumlah babi sebenarnya).

## Batasan
Tekstur prosedural Blender tidak ikut (diganti warna + sedikit noise/rusuk atap lewat shader); tanpa pantulan/GI. Alur udara dan limbah hanya ilustrasi, bukan simulasi.
