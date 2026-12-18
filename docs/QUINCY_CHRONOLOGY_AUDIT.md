# Audit Kronologi dan Identitas Footprint Quincy

## Perluasan batas timur, 12 Desember 2026

Poligon analisis diperluas sekitar 127 m ke timur hingga bujur −119,82249°, mengikuti tepi area beraspal sebelum area peralatan. Fungsi parkir dan batas persil masih berupa asumsi. Luas geodesik WGS84 berubah dari 2,7847 menjadi 4,7632 ha. Gabungan anotasi atap seluas 1,5097 ha kini mencakup 31,70% area studi.

![Tujuh citra NAIP dengan batas timur baru](../data/processed/quincy_scene_qa/quincy_naip_east.png)

Ekspor GEE pada 12 Desember 2026 memakai skrip quincy-east-common-lst.js (versi lokal d442a5c). Sebanyak 160 dari 278 citra memenuhi ambang kampus dan seluruh 84 zona-tahun lolos kedua aturan. NDVI kampus penuh turun dari 0,776 pada 2015 menjadi 0,077 pada 2016. [NDVI NAIP](../data/processed/quincy_scene_qa/naip_east.csv) dihitung terpisah.

Pada pengujian lintas lokasi, MAE turun dari 4,09 ke 2,60 °C untuk semua zona dan dari 3,88 ke 1,67 °C untuk kampus penuh. Regresi linier OLS berbasis indeks tanpa zona memberi MAE 1,85 °C untuk semua zona, lebih rendah daripada RF + kedua indeks; ablasi RF (NDVI / NDBI / keduanya) memberi 3,12 / 2,71 / 2,60 °C. Pada cakupan zona terpisah, MAE turun dari 4,19 ke 2,88 °C. Pada aturan ketat, MAE kampus turun dari 3,97 ke 2,21 °C. [Kesalahan absolut tahunan](quincy_campus_errors.csv) meningkat pada 2016, 2018 dan 2020 serta turun pada 11 tahun lainnya. Perubahan batas memengaruhi target dan fitur sekaligus. Perbandingan dengan poligon awal (2,78 ha) bersifat eksploratif: pada poligon itu MAE kampus naik dari 3,18 ke 3,91 °C, dan angka tersebut dipertahankan di manuskrip sebagai uji sensitivitas batas, bukan hasil utama. Hasil aktif berada di `data/processed/research_common_revision/` dan `data/processed/research_common_strict_revision/`.

**Arsip** — angka dan pemeriksaan piksel di bagian berikut memakai batas 2,78 ha sebelum ekspor ulang. Berkas data aktif dan tabel kesalahan kini menggunakan batas 4,76 ha.

## Audit tabel ekspor umum, 11 Desember 2026

`tools/quincy_data_audit.py` memeriksa empat tabel tersimpan: ekspor zonal umum, manifest scene, seri legacy `h5_quincy2_timeseries.csv`, dan lintasan bangunan legacy. Dua puluh pemeriksaan struktur lolos. Audit ini hanya membaca tabel; ia tidak membaca citra, tidak mencocokkan persil atau izin, dan tidak menetapkan tanggal operasi.

| Pemeriksaan | Hasil |
|---|---|
| Kelengkapan ekspor umum | 84/84 zone-years, 14 tahun (2013–2026), enam zona, tanpa duplikasi; semua LST/NDVI/NDBI/EMIS finite |
| Fraksi valid zonal | 1,000 pada seluruh 84 baris |
| Perubahan NDVI kampus | Paling tajam pada 2016 (−0,693 year over year); rerata 2013–2015 0,815 → 2017–2026 0,062 (perubahan −0,753) |
| Perubahan NDVI ring | −0,066 pada periode yang sama; rasio kampus/ring 11,5× |
| Hubungan NDVI–NDBI kampus | r = −0,999, konsisten dengan penggantian vegetasi oleh permukaan terbangun |
| LST kampus | 33,8 °C (2013–2015) → 43,7 °C (2017–2026), perubahan +9,9 °C |
| LST ring | Perubahan +0,4 °C pada periode yang sama |
| Aturan cakupan | 84/84 baris lolos aturan utama dan 84/84 lolos aturan ketat; tidak ada eksklusi ring |
| Seri legacy | NDVI MAE 0,010 (r = 0,999); LST MAE 0,32 °C (r = 0,996) terhadap ekspor umum |
| Lintasan bangunan legacy | 0 ha pada 2013–2015 → 1,39 ha pada 2016 dan bertahan |

Manifest memuat 278 scene; 159 di antaranya lolos cakupan kampus ≥0,70. Seri legacy dan lintasan bangunan hampir identik dengan ekspor umum, sehingga keduanya merupakan duplikat/derivat, bukan konfirmasi independen. Lompatan 0 → 1,39 ha pada 2016 konsisten dengan break spektral, tetapi tetap produk turunan ambang, bukan tanggal konstruksi. Dengan demikian 2016 tetap **transisi fisik kandidat**, bukan tanggal pembangunan atau operasi terverifikasi.

## Audit scene per-scene dan NAIP, 12 Desember 2026

`tools/quincy_scene_qa.py` membaca ulang 26 scene bersih (2015–2017) langsung dari arsip publik Microsoft Planetary Computer dan menghitung ulang fraksi valid kampus dengan aturan yang sama seperti ekspor umum: `QA_PIXEL` bit 0–5 bersih, `QA_RADSAT` = 0, `ST_QA` < 3 K, dan `ST_CDIST` > 0,2 km. Pencocokan memakai path/row dan tanggal, bukan hanya tanggal dan sensor.

| Pemeriksaan | Hasil |
|---|---|
| Scene manifest bersih | 26 scene pada 2015–2017 |
| Kecocokan manifest | 26/26 `matched`; 0 `not_found`, 0 `ambiguous`, 0 `read_error` |
| Selisih fraksi valid kampus | Maksimum 0,000 (identik dengan manifest) |
| NDVI kampus 2015 | 8 scene, 0,456–0,833; rerata 0,712 |
| NDVI kampus 2016 | 7 scene, 0,051–0,070; rerata 0,059 |
| NDVI kampus 2017 | 11 scene, 0,037–0,209; rerata 0,074 |
| LST kampus rerata | 37,09 °C (2015), 43,23 °C (2016), 44,08 °C (2017) |

Rentang NDVI 2015 dan 2016 tidak beririsan, dan seluruh tujuh scene 2016 berada di bawah 0,071. Karena itu break 2016 bukan artefak satu scene atau satu komposit median. Nilai ini tetap deskriptif: ia menunjukkan perubahan permukaan pada tanggal akuisisi Landsat, bukan tanggal konstruksi.

Urutan NAIP pada poligon kampus yang sama:

| Tahun | Tanggal | NDVI kampus | NDVI atap | Interpretasi visual |
|---|---|---|---|---|
| 2011 | 2011-07-02 | 0,027 | 0,049 | Lahan terbuka/pertanian |
| 2013 | 2013-07-02 | 0,628 | 0,730 | Vegetasi rapat |
| 2015 | 2015-06-23 | 0,071 | 0,109 | Baris tanaman/bare soil; belum ada atap baru |
| 2017 | 2017-07-18 | −0,154 | −0,098 | Kompleks beratap terlihat |
| 2019 | 2019-07-31 | −0,182 | −0,053 | Atap bertahan |
| 2021 | 2021-07-06 | −0,082 | −0,029 | Atap bertahan |
| 2023 | 2023-06-25 | −0,061 | −0,030 | Atap bertahan |

Perubahan berada di antara 23 Juni 2015 dan 18 Juli 2017, dan break Landsat 2016 berada di dalam interval tersebut. NAIP 2015 yang masih memperlihatkan baris tanaman mencegah klaim bahwa atap sudah ada sebelum 2015. Kesimpulan tetap: 2016 adalah **transisi fisik kandidat**, bukan tanggal pembangunan atau operasi terverifikasi.

## Pemeriksaan citra udara dan hasil model, 10 Desember 2026

![Perbandingan USDA NAIP pada batas tampilan yang sama](quincy-naip-comparison.jpg)

Garis sian menunjukkan poligon kampus studi dan garis merah menunjukkan anotasi atap dari konfigurasi Quincy, diproyeksikan pada dua potongan RGB dengan batas WGS84 yang sama (barat −119.8305, selatan 47.2455, timur −119.8225, utara 47.2498). Data berasal dari USDA NAIP melalui Microsoft Planetary Computer. ID pada nama file menyimpan tanggal akuisisi dan pengolahan secara terpisah.

| Tanggal akuisisi | Bukti pada area anotasi atap |
|---|---|
| 23 Juni 2015 | Pola barisan tanaman terlihat di dalam anotasi. Kompleks ber atap terang sudah terlihat di sebelah barat. [Potongan asli](wa_m_4711950_nw_11_1_20150623_20160104.png) · [Metadata citra](https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip/items/wa_m_4711950_nw_11_1_20150623_20160104) |
| 18 Juli 2017 | Atap memanjang terlihat di dalam poligon, sejajar dengan anotasi, di sebelah timur kompleks lama. [Potongan asli](wa_m_4711950_nw_11_1_20170718_20171128.png) · [Metadata citra](https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip/items/wa_m_4711950_nw_11_1_20170718_20171128) |

Perubahan lahan menjadi area beratap terjadi di antara kedua pengambilan citra. Estimasi Landsat tahun 2016 berada dalam interval ini. Permohonan Project Genesis tertanggal 23 Desember 2015 menempatkan rencana kompleks baru di 1500 M Street NE, tepat di timur fasilitas lama di 1010 Yahoo Way. Susunan timur–barat pada citra mendukung kecocokan lokasi ekspansi secara kualitatif. Pencocokan batas persil secara geometris dan tanggal mulai operasi masih terbuka. Gunakan istilah **subtapak Quincy yang didigitasi** untuk poligon studi. [Deskripsi lokasi, hlm. 9](https://ecology.wa.gov/getattachment/68ce68d0-598a-4504-b900-edb7d2022517/20151223YahooNoticeofConstructionApp.pdf#page=9) · [Denah permohonan, Gambar 2](https://ecology.wa.gov/getattachment/68ce68d0-598a-4504-b900-edb7d2022517/20151223YahooNoticeofConstructionApp.pdf#page=36)

### Arsip kesalahan estimasi batas 2,78 ha (10–11 Desember 2026)

> Bagian ini dipertahankan sebagai arsip eksploratif untuk poligon 2,78 ha. Hasil utama manuskrip kini memakai batas 4,76 ha di `data/processed/research_common_revision/` dan `data/processed/research_common_strict_revision/`.

Pada semua zona, MAE RF turun dari 3,80 menjadi 2,75 °C setelah NDVI dan NDBI ditambahkan. Pada pengujian khusus zona kampus penuh, rata-rata kesalahan absolut naik dari 3,18 menjadi 3,91 °C dalam 14 musim. Selisih dihitung sebagai kesalahan absolut RF dengan indeks dikurangi kesalahan absolut RF berbasis zona, pada tahun yang sama. Kesalahan meningkat pada 9 dari 14 tahun. Kenaikan terbesar terjadi pada 2018 (+5,14 °C), 2024 (+5,08 °C), dan 2019 (+4,72 °C). Perbaikan terbesar terjadi pada 2014 (−10,64 °C). Dengan penyaringan lebih ketat, MAE kampus juga naik, dari 3,23 menjadi 3,88 °C. Perbandingan ini mengukur perubahan kinerja prediksi; penyebab fisik perbedaan tahunan masih terbuka. [Tabel tahunan](quincy_campus_errors.csv) · [Prediksi utama](../data/processed/research_common_run/predictions.csv) · [Prediksi penyaringan ketat](../data/processed/research_common_strict/predictions.csv)

## Catatan audit awal, 20 November 2026

Tanggal pemeriksaan: 20 November 2026. Status: **belum cukup bukti untuk menetapkan
periode pra/pasca konstruksi pada poligon pengguna**. Jangan mengisi kekosongan ini
dengan periode AWS Boardman.

## Bukti yang diperiksa

| Sumber primer | Informasi yang didukung | Yang tidak dapat disimpulkan |
|---|---|---|
| [Operator H5 Quincy II](https://h5datacenters.com/quincy-II-data-center.html) | Operator memasarkan Quincy II/III bersama, beralamat 1305 Intermodal Way NE; tautan petanya mengarah ke 1500 M Street NE | Penamaan listing tidak menentukan bahwa poligon pengguna tepat sama dengan seluruh kampus |
| [Ecology, dokumen teknis 13 Juli 2017](https://ecology.wa.gov/getattachment/399a8926-5aa6-4cbd-bf04-bf97f41f088f/20170713YahooTechSupport.pdf) | Memisahkan fasilitas Yahoo yang sudah ada dari Project Genesis; permohonan ekspansi 2015 serta perubahan penjadwalan 2017 | Tanggal izin bukan tanggal konstruksi selesai atau operasi semua atap dalam poligon |
| [H5, akuisisi Intuit 18 Juli 2018](https://h5datacenters.com/h5-acquires-quincy-data-center.html) | Akuisisi fasilitas Intuit yang sudah ada | Bukan bukti pembangunan baru Quincy II pada 2018 |

Operator memasarkan kampus II/III dengan cakupan lebih luas daripada metadata
2.93 ha di konfigurasi. Ini tidak membuktikan poligon salah: poligon mungkin
subtapak. Tetapi label seluruh kampus dan batas subtapak tidak boleh dipertukarkan.
Koordinat pengguna sekitar (-119.8253, 47.2476) tetap dipertahankan; tidak digeser
ke titik listing tanpa verifikasi lapangan/citra.

## Keputusan konfigurasi

- `SITES['h5_quincy2']['pre_years'] = None` dan `post_years = None`.
- Analisis tahunan tetap diperbolehkan. `fetch_epoch_composites()` menolak Quincy
  sampai konfigurasi periode terisi berdasarkan bukti.
- Boardman mempertahankan 2019–2021/2025–2026 sebagai **asumsi lama**, bukan
  kronologi yang diperiksa ulang dalam audit ini.
- Kandidat kontrol Quincy (-119.8550, 47.2340) belum dipastikan sebagai lokasi
  industri non-DC dengan histori dan tutupan lahan sebanding.
- Enam feature atap adalah enam anotasi, bukan enam gedung terverifikasi; beberapa
  poligon saling tumpang tindih dan harus di-union untuk menghitung luas.

## Bukti yang masih diperlukan

1. Cocokkan footprint dengan batas persil, alamat operator dan bentuk atap pada
   citra resolusi tinggi bertanggal. Simpan sumber/tanggal dan tangkapan layar.
2. Susun urutan citra sebelum pembukaan lahan, konstruksi, atap selesai, serta
   sesudahnya. Catat per gedung bila pembangunan bertahap.
3. Cocokkan ke site plan/izin yang mencakup lokasi yang sama. Pisahkan tanggal
   permohonan, persetujuan, instalasi generator, selesai bangunan dan operasi.
4. Pilih tahun pra dengan tapak belum berubah dan pasca setelah konstruksi selesai,
   cukup observasi, serta musim setara. Keluarkan tahun transisi.
5. Bila fasilitas lama telah ada sebelum 2013, Landsat 8/9 tidak menyediakan
   baseline sebelum pembangunan awal. Ubah pertanyaan menjadi perubahan selama
   operasi/ekspansi, atau rancang analisis Landsat 5/7 dengan harmonisasi sensor.

Perubahan NDVI/LST sekitar 2015–2016 pada grafik pengguna adalah petunjuk yang
perlu diperiksa, bukan bukti tanggal pembangunan. Belum dilakukan analisis ulang
citra historis atau audit geodesik luas dalam pembaruan ini.

Setelah bukti tersedia, isi periode spesifik Quincy di `config.py`, simpan daftar
sumber dan versi, lalu ekspor ulang hasil pra/pasca. Jangan mengubah tanggal hanya
agar cocok dengan dugaan kenaikan suhu.
