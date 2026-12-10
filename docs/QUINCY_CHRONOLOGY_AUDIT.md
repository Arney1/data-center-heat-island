# Audit Kronologi dan Identitas Footprint Quincy

## Pemeriksaan citra udara dan hasil model, 10 Desember 2026

![Perbandingan USDA NAIP pada batas tampilan yang sama](quincy-naip-comparison.jpg)

Garis sian menunjukkan poligon kampus studi dan garis merah menunjukkan anotasi atap dari konfigurasi Quincy, diproyeksikan pada dua potongan RGB dengan batas WGS84 yang sama (barat −119.8305, selatan 47.2455, timur −119.8225, utara 47.2498). Data berasal dari USDA NAIP melalui Microsoft Planetary Computer. ID pada nama file menyimpan tanggal akuisisi dan pengolahan secara terpisah.

| Tanggal akuisisi | Bukti pada area anotasi atap |
|---|---|
| 23 Juni 2015 | Pola barisan tanaman terlihat di dalam anotasi. Kompleks ber atap terang sudah terlihat di sebelah barat. [Potongan asli](wa_m_4711950_nw_11_1_20150623_20160104.png) · [Metadata citra](https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip/items/wa_m_4711950_nw_11_1_20150623_20160104) |
| 18 Juli 2017 | Atap memanjang terlihat di dalam poligon, sejajar dengan anotasi, di sebelah timur kompleks lama. [Potongan asli](wa_m_4711950_nw_11_1_20170718_20171128.png) · [Metadata citra](https://planetarycomputer.microsoft.com/api/stac/v1/collections/naip/items/wa_m_4711950_nw_11_1_20170718_20171128) |

Perubahan lahan menjadi area beratap terjadi di antara kedua pengambilan citra. Estimasi Landsat tahun 2016 berada dalam interval ini. Permohonan Project Genesis tertanggal 23 Desember 2015 menempatkan rencana kompleks baru di 1500 M Street NE, tepat di timur fasilitas lama di 1010 Yahoo Way. Susunan timur–barat pada citra mendukung kecocokan lokasi ekspansi secara kualitatif. Pencocokan batas persil secara geometris dan tanggal mulai operasi masih terbuka. Gunakan istilah **subtapak Quincy yang didigitasi** untuk poligon studi. [Deskripsi lokasi, hlm. 9](https://ecology.wa.gov/getattachment/68ce68d0-598a-4504-b900-edb7d2022517/20151223YahooNoticeofConstructionApp.pdf#page=9) · [Denah permohonan, Gambar 2](https://ecology.wa.gov/getattachment/68ce68d0-598a-4504-b900-edb7d2022517/20151223YahooNoticeofConstructionApp.pdf#page=36)

### Kesalahan estimasi ketika Quincy menjadi lokasi uji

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
