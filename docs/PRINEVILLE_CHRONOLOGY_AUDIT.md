# Audit Kronologi, Cakupan Scene, dan Identitas Footprint Prineville

## Pemeriksaan deret waktu Landsat, manifest scene, dan hasil model, 11 Desember 2026

Audit ini memeriksa ekspor standar Landsat 8/9 Collection 2 Level-2 (`meta_prineville_common_lst.csv` dan `meta_prineville_scene_manifest.csv`) serta konfigurasi geometri `meta_prineville` pada `gee_scripts/03_common_lst_export.js`. Berbeda dari Quincy yang memakai citra udara USDA NAIP resolusi tinggi, pemeriksaan ini mendokumentasikan sinyal spektral dan termal Landsat 2013–2026, dukungan scene per tahun, eksklusi ring jarak, serta kesalahan prediksi ketika Prineville menjadi lokasi uji. Pemeriksaan citra resolusi tinggi bertanggal dan dokumen izin tapak Prineville masih harus dilengkapi sebelum klaim tanggal konstruksi maupun operasi dibuat.

### Kronologi sinyal spektral dan termal pada zona kampus Prineville

Konfigurasi `meta_prineville` mendefinisikan satu batas kampus penuh (`0_tapak_penuh`, ~146,71 ha) dan sepuluh poligon anotasi atap tahap akhir (`0a_bangunan`, total ~30,68 ha) yang diterapkan secara seragam ke seluruh musim Juni–September 2013–2026.

| Periode | `0a_bangunan` NDVI | `0a_bangunan` NDBI | `0a_bangunan` LST (°C) | `0b_sisa_tapak` NDVI | Interpretasi fisik pada poligon tahap akhir |
|---|---|---|---|---|---|
| 2013–2017 (pra-ekspansi penuh) | 0,166 – 0,184 | +0,062 – +0,093 | 48,16 – 51,41 | 0,191 – 0,215 | Lahan didominasi tanah terbuka kering dan semak *sagebrush* semi-arid dengan pantulan SWIR1 tinggi |
| 2018 (masa transisi) | 0,109 | +0,037 | 50,79 | 0,118 | Pembukaan lahan dan konstruksi ekspansi berlangsung; dukungan citra bersih menyempit |
| 2019–2021 (pasca-ekspansi awal) | 0,044 – 0,046 | −0,009 – +0,006 | 44,59 – 49,96 | 0,097 – 0,121 | Semak hilang (NDVI turun) dan digantikan atap membran reflektif (*cool roof*) yang memantulkan NIR tinggi sehingga NDBI ikut turun mendekati nol |
| 2022–2026 (Landsat 8 + 9) | 0,042 – 0,049 | −0,010 – +0,001 | 45,03 – 48,51 | 0,123 – 0,152 | Kondisi atap reflektif stabil dengan kepadatan observasi dua kali lipat |

Berbeda dari Boardman ($r = -0{,}908$) dan Quincy ($r = -0{,}999$) yang mengonversi lahan pertanian hijau beririgasi menjadi bangunan, NDVI dan NDBI pada `0a_bangunan` Prineville berkorelasi positif kuat ($r = +0{,}976$). Penurunan simultan NDVI dan NDBI sejak 2018–2019 bukan kesalahan rumus, melainkan konsekuensi penerapan poligon atap tahap akhir pada tapak semi-arid yang berubah menjadi permukaan atap ber-albedo tinggi; penurunan LST `0a_bangunan` sebesar $\sim 4	ext{--}5\,^\circ	ext{C}$ pasca-2019 mendukung efek pendinginan radiatif atap reflektif secara independen.

### Audit ketersediaan scene dan eksklusi ring jarak

Dari 278 record pada `meta_prineville_scene_manifest.csv` (Path/Row `044029` dan `045029`), jumlah scene bersih dengan `campus_valid_fraction >= 0,70` bervariasi tajam antar-periode:

| Rentang tahun | Sensor aktif | Total scene | Scene bersih (≥70% kampus) | `valid_fraction` kampus penuh | Status ring jarak (`1_0-500m` s.d. `3_1-2km`) |
|---|---|---|---|---|---|
| 2013–2017 | Landsat 8 | 14–15 / tahun | 2–5 / tahun | 0,813 – 0,923 | Seluruh 15 baris ring gugur (`valid_fraction` 0,489 – 0,655) |
| 2018–2020 | Landsat 8 | 15–16 / tahun | 2–3 / tahun | 0,785 – 0,827 | Seluruh 9 baris ring gugur (`valid_fraction` 0,502 – 0,605) |
| 2021 | Landsat 8 | 15 | 4 | 0,851 | Seluruh 3 baris ring gugur (`valid_fraction` 0,527 – 0,615) |
| 2022–2026 | Landsat 8 + 9 | 27–30 / tahun | 9–11 / tahun | 0,861 – 0,945 | 14 dari 15 baris ring gugur; hanya `1_0-500m` tahun 2022 (0,702) yang lolos aturan utama |

Pada aturan cakupan utama (`min_coverage = 0,70`, `min_clean_scenes = 1`), seluruh 42 baris zona kampus (`0_tapak_penuh`, `0a_bangunan`, `0b_sisa_tapak`) lolos, sedangkan 41 dari 42 baris ring jarak gugur karena `valid_fraction` kompositnya tertahan di `0,489–0,679`. Pada aturan ketat (`min_coverage = 0,80`, `min_clean_scenes = 2`), baris yang lolos menyusut menjadi 33/84 (seluruh 42 baris ring gugur, ditambah seluruh baris tahun 2020 serta 6 baris `0a_bangunan` periode 2013–2019).

### Kesalahan estimasi ketika Prineville menjadi lokasi uji

Pada pengujian *site holdout* semua zona (`all_zones`), penambahan NDVI dan NDBI menurunkan MAE Random Forest dari 9,83 menjadi 4,69 °C (43 baris uji). Pada perbandingan yang disetarakan khusus zona kampus penuh (`campus_only`, 14 musim), MAE juga turun dari 10,01 menjadi 5,02 °C (RMSE 5,34 °C; bias −5,02 °C). Selisih dihitung sebagai kesalahan absolut RF dengan indeks dikurangi kesalahan absolut RF berbasis zona pada tahun yang sama:

- Kesalahan absolut **menurun pada seluruh 14 dari 14 musim** (rentang perbaikan `−3,21` hingga `−5,60 °C`).
- Perbaikan terbesar terjadi pada musim dengan NDBI masih positif tinggi (`2013–2018` serta `2025–2026`, masing-masing `−5,60 °C`), sedangkan perbaikan terkecil terjadi pada `2020` dan `2021` (`−3,21 °C`) ketika penurunan ganda NDVI dan NDBI membuat model lintas-lokasi memprediksi suhu atap terlalu rendah.
- Dengan penyaringan ketat (`campus_only`, 12 musim), MAE kampus juga turun dari 10,39 menjadi 5,26 °C.

Tabel tahunan tersimpan pada `prineville_campus_errors.csv` dan merujuk pada `data/processed/research_common_run/predictions.csv` serta `data/processed/research_common_strict/predictions.csv`.

## Keputusan konfigurasi dan pelaporan

- Pertahankan dataset `common_gee_exports` apa adanya; tidak ada perubahan rumus indeks maupun penghapusan baris Prineville di luar aturan cakupan terdokumentasi.
- Gunakan istilah **poligon kampus dan anotasi atap tahap akhir Prineville**; jangan mengklaim tanggal selesai konstruksi atau mulai operasi tiap bangunan sebelum verifikasi citra resolusi tinggi bertanggal.
- Laporkan hasil `all_zones` dan `campus_only` secara berdampingan pada naskah karena 41 dari 42 observasi ring jarak Prineville tidak lolos ambang cakupan utama.

## Bukti yang masih diperlukan

1. Periksa citra udara/satelit resolusi tinggi bertanggal (misalnya koleksi NAIP Oregon atau arsip historis) untuk memetakan urutan pembangunan bertahap dari 10 poligon atap di dalam batas kampus Prineville.
2. Audit penyebab hilangnya fraksi piksel valid pada ring jarak 0–2 km di Prineville (memisahkan kontribusi `QA_PIXEL`, `QA_RADSAT`, `ST_QA < 3`, dan `ST_CDIST > 0.2` per scene).
3. Verifikasi kecocokan dokumen izin bangunan/perluasan dengan batas poligon kampus sebelum menetapkan tahun pemisah pra/pasca konstruksi.
