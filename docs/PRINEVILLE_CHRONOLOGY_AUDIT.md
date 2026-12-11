# Audit Kronologi, Cakupan Scene, dan Identitas Footprint Prineville

## Pemeriksaan deret waktu Landsat, manifest scene, dan hasil model, 11 Desember 2026

Audit ini memeriksa ekspor standar Landsat 8/9 Collection 2 Level-2 (`meta_prineville_common_lst.csv` dan `meta_prineville_scene_manifest.csv`) serta konfigurasi geometri `meta_prineville` pada `gee_scripts/03_common_lst_export.js`. Berbeda dari Quincy yang memakai citra udara USDA NAIP resolusi tinggi, pemeriksaan ini mendokumentasikan sinyal spektral dan termal Landsat 2013–2026, dukungan scene per tahun, eksklusi ring jarak, serta kesalahan prediksi ketika Prineville menjadi lokasi uji. Pemeriksaan citra resolusi tinggi bertanggal dan dokumen izin tapak Prineville masih harus dilengkapi sebelum klaim tanggal konstruksi maupun operasi dibuat.

### Kronologi sinyal spektral dan termal pada zona kampus Prineville

Konfigurasi `meta_prineville` mendefinisikan satu batas kampus penuh (`0_tapak_penuh`, ~146,71 ha) dan sepuluh poligon anotasi atap tahap akhir (`0a_bangunan`, total ~30,68 ha) yang diterapkan secara seragam ke seluruh musim Juni–September 2013–2026.

| Periode | `0a_bangunan` NDVI | `0a_bangunan` NDBI | `0a_bangunan` LST (°C) | `0b_sisa_tapak` NDVI | Interpretasi fisik pada poligon tahap akhir |
|---|---|---|---|---|---|
| 2013–2017 (pra-ekspansi penuh) | 0,166 – 0,184 | +0,062 – +0,093 | 48,16 – 51,41 | 0,191 – 0,215 | Lahan didominasi tanah terbuka kering dan semak *sagebrush* semi-arid dengan pantulan SWIR1 tinggi |
| 2018 (masa transisi) | 0,109 | +0,037 | 50,79 | 0,118 | Pembukaan lahan terdeteksi; tahap konstruksi belum terverifikasi dan dukungan citra bersih menyempit |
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

Pada aturan cakupan utama (`min_coverage = 0,70`, `min_clean_scenes = 1`), seluruh 42 baris zona kampus (`0_tapak_penuh`, `0a_bangunan`, `0b_sisa_tapak`) lolos, sedangkan 41 dari 42 baris ring jarak gugur karena `valid_fraction` kompositnya tertahan di `0,489–0,679`. Pada aturan ketat (`min_coverage = 0,80`, `min_clean_scenes = 2`), baris yang lolos menyusut menjadi 33/84: seluruh 42 baris ring gugur, ditambah tiga baris kampus tahun 2020, lima baris `0a_bangunan` pada 2013–2019, dan satu baris `0_tapak_penuh` tahun 2019.

Angka pada tabel ini dihitung dari `meta_prineville_scene_manifest.csv`. File
`meta_prineville_availability.csv` yang tersimpan berbeda satu scene pada 2021
(manifest 4 vs 5), 2022 (11 vs 12), dan 2026 (9 vs 10); total scene bersih
menurut manifest adalah 77, bukan 80. Manifest dipakai sebagai sumber
per-scene yang otoritatif dan perbedaannya dicatat di
`data/processed/prineville_data_audit/availability_comparison.csv`.

### Audit tabel dan konsistensi ekspor (11 Desember 2026)

`tools/prineville_data_audit.py` memeriksa ekspor umum, manifest, seri legacy,
CSV availability, dan piksel referensi tanpa mengakses Earth Engine. Seluruh
pemeriksaan skema dan kelengkapan lolos: 84/84 zone-year, 14 tahun, enam zona,
tidak ada duplikat, dan semua tanggal manifest berada pada Juni–September.

| Pemeriksaan | Hasil |
|---|---|
| NDVI kampus 2013–2017 → 2019–2026 | 0,194 → 0,095 (**−0,099**) |
| NDVI ring 2013–2017 → 2019–2026 | −0,010 |
| Rasio perubahan kampus : ring | **9,6×** |
| Tahun penurunan NDVI kampus terbesar | **2018** (−0,084) |
| NDBI kampus 2013–2017 → 2019–2026 | 0,096 → 0,017 |
| Korelasi NDVI–NDBI kampus | **+0,93** |
| Baris kampus lolos aturan utama | **42/42** |
| Baris ring lolos aturan utama | **1/42** (41 gagal) |
| Baris lolos aturan ketat | **33/84** |

Pola ini terlokalisasi: penurunan NDVI/NDBI kampus sekitar sepuluh kali
perubahan ring, dan seluruh 41 kegagalan cakupan berasal dari ring. Korelasi
NDVI–NDBI yang positif bukan kesalahan indeks; pada tapak semi-arid yang
berubah menjadi atap ber-albedo tinggi, vegetasi dan SWIR turun bersamaan.
LST kampus juga turun dari 50,3 °C (2013–2017) ke 47,7 °C (2019–2026), tetapi
LST tetap deret yang bising dan tidak dipakai sebagai bukti operasional.

Seri legacy Prineville hampir identik dengan ekspor umum (NDVI MAE 0,004,
*r* = 0,996; LST MAE 0,14 °C, *r* = 0,994). Ini berarti seri legacy adalah
salinan/derivatif, bukan pengukuran kedua yang independen, sehingga tidak boleh
dihitung sebagai konfirmasi tambahan.

Piksel referensi juga belum layak menjadi label akurasi historis. Tabel
`reference_pixels_meta_prineville.csv` berisi 164 piksel dari 24 ID, tetapi
seluruhnya berasal dari satu tanggal Landsat, 2025-07-19. Komposisi kelasnya
49 vegetasi, 43 terbangun, 60 tanah terbuka, dan 12 air; kelas air hanya lima
ID. Sebaran koordinatnya jauh lebih luas daripada batas kampus. Label
satu-tanggal ini dapat dipakai sebagai titik awal interpretasi 2025, tetapi
bukan sebagai referensi independen untuk deret 2013–2026.

Reproduksi:

```bash
python tools/prineville_data_audit.py
python -m unittest tests.test_prineville_data_audit -v
```

Output: `data/processed/prineville_data_audit/{summary.json,yearly_summary.csv,scene_support.csv,coverage_exclusions.csv,coverage_by_zone.csv,availability_comparison.csv,legacy_reconciliation.csv,reference_class_counts.csv}`.

### Pemeriksaan piksel per scene dan diagnosis kehilangan ring (11 Desember 2026)

`tools/prineville_scene_qa.py` membaca piksel Landsat 8/9 C2 L2 dari arsip
publik Microsoft Planetary Computer tanpa login Earth Engine. Untuk 45 scene
manifest bersih (2017–2024), 41 scene cocok dengan arsip publik dan empat scene
2022 tidak tersedia. Selisih fraksi valid kampus rata-rata 0,006
(*r* = 0,973); satu scene (2022-08-07) menyimpang 0,074 karena versi
pemrosesan arsip berbeda. Manifest tetap dapat direproduksi.

Diagnosis gerbang QA memakai 27 scene pada 2017, 2018, 2021, 2022, dan 2024,
yaitu 162 baris scene–zona. Hasilnya konsisten di seluruh zona:

| Zona | Fraksi valid rata-rata | `ST_QA` gagal | `ST_QA` eksklusif | `QA_PIXEL` gagal | `QA_RADSAT` gagal | `ST_CDIST` gagal |
|---|---:|---:|---:|---:|---:|---:|
| `0_tapak_penuh` | 0,815 | 0,185 | 0,185 | 0,000 | 0,001 | 0,000 |
| `0a_bangunan` | 0,780 | 0,220 | 0,220 | 0,000 | 0,000 | 0,000 |
| `0b_sisa_tapak` | 0,824 | 0,176 | 0,176 | 0,000 | 0,001 | 0,000 |
| `1_0-500m` | 0,580 | 0,420 | 0,420 | 0,000 | 0,000 | 0,000 |
| `2_500-1000m` | 0,504 | 0,496 | 0,458 | 0,005 | 0,000 | 0,037 |
| `3_1-2km` | 0,561 | 0,439 | 0,386 | 0,017 | 0,000 | 0,048 |

Gerbang dominan di semua zona adalah `ST_QA < 3 K`, bukan awan atau bayangan.
`QA_PIXEL` dan `QA_RADSAT` hampir tidak menghapus piksel, dan tidak ada piksel
yang gugur karena band nol. Artinya eksklusi ring bukan akibat kontaminasi
awan atau tepi scene, melainkan ambang ketidakpastian suhu permukaan: piksel
optik yang sebenarnya sah ikut dibuang ketika ketidakpastian LST-nya melebihi
3 K. Kegagalan `ST_QA` eksklusif di ring (0,39–0,46) kira-kira dua kali lipat
kampus (0,18–0,22), sehingga aturan cakupan 70% otomatis menggugurkan hampir
seluruh baris ring. Untuk perbandingan ring, hasil ini berarti sampel ring
tetap dapat dipakai tetapi dengan dukungan piksel yang lebih tipis dan bias
ke piksel berketidakpastian rendah; jangan menafsirkan baris ring yang gugur
sebagai observasi yang hilang atau sebagai perbedaan tutupan lahan.

Lima scene bertanggal dipilih dari manifest bersih dan dirender sebagai panel
warna asli, NDVI, dan NDBI:

| Tanggal | Scene | Valid kampus | NDVI kampus | NDBI kampus | LST kampus (°C) |
|---|---|---:|---:|---:|---:|
| 2017-06-30 | `LC08_L2SP_044029_20170630` | 0,71 | 0,203 | +0,082 | 52,5 |
| 2018-07-19 | `LC08_L2SP_044029_20180719` | 0,80 | 0,118 | +0,051 | 50,8 |
| 2021-07-11 | `LC08_L2SP_044029_20210711` | 0,85 | 0,089 | +0,012 | 53,1 |
| 2022-07-22 | `LC09_L2SP_044029_20220722` | 0,85 | 0,097 | +0,029 | 48,4 |
| 2024-06-25 | `LC09_L2SP_044029_20240625` | 0,84 | 0,134 | +0,015 | 48,8 |

Panel visual menunjukkan penurunan NDVI kampus yang jelas antara Juni 2017 dan
Juli 2018, lalu level rendah pada 2021–2024; cincin di luar kampus tetap
bervegetasi lebih tinggi. LST per scene tetap bising (2021 justru 53,1 °C),
jadi LST satu scene tidak dipakai sebagai bukti operasional. Panel disimpan di
`data/processed/prineville_scene_qa/prineville_chronology_panels.png`.

Reproduksi:

```bash
python tools/prineville_scene_qa.py
python -m unittest tests.test_prineville_scene_qa -v
```

Output: `data/processed/prineville_scene_qa/{summary.json,manifest_comparison.csv,gate_scene_zone.csv,gate_by_zone.csv,scene_zonal.csv,prineville_chronology_panels.png}`.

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

1. Periksa citra udara/satelit resolusi tinggi bertanggal (misalnya koleksi NAIP Oregon atau arsip historis) untuk memetakan urutan pembangunan bertahap dari 10 poligon atap di dalam batas kampus Prineville. Ini tetap satu-satunya jalan untuk mengubah pemisah spektral 2018 menjadi tanggal konstruksi.
2. ~~Audit penyebab hilangnya fraksi piksel valid pada ring jarak 0–2 km~~ **Selesai (11 Desember 2026):** gerbang dominan adalah `ST_QA < 3 K` di semua zona, dengan `QA_PIXEL`/`QA_RADSAT`/`ST_CDIST` hampir nol; lihat bagian diagnosis di atas. Sisa pekerjaan adalah memutuskan apakah ambang `ST_QA` akan dilonggarkan pada analisis sensitivitas ring, tanpa mengubah ekspor utama.
3. Verifikasi kecocokan dokumen izin bangunan/perluasan dengan batas poligon kampus sebelum menetapkan tahun pemisah pra/pasca konstruksi.
4. Putuskan apakah ring Prineville tetap dilaporkan sebagai pembanding deskriptif dengan dukungan piksel tipis, atau diekspor ulang dengan ambang `ST_QA` yang lebih longgar sebagai analisis sensitivitas terpisah.
