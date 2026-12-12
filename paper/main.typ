#set page(
  paper: "a4",
  margin: (x: 17mm, y: 17mm),
  numbering: "1",
  number-align: center,
)
#set text(size: 10pt, lang: "id")
#set par(justify: true, leading: 0.62em)
#set heading(numbering: "1.")
#show heading.where(level: 1): set text(size: 13pt, weight: "bold")
#show heading.where(level: 2): set text(size: 11pt, weight: "bold")
#show table: set text(size: 8.5pt)
#show table: set par(leading: 0.55em)
#show figure: set block(width: 100%)

#align(center)[
  #text(size: 16pt, weight: "bold")[Evaluasi Lintas Lokasi Estimasi Suhu Permukaan Lahan Berbasis Landsat di Sekitar Tiga Pusat Data]
  #v(7pt)
  #text(size: 11pt)[Arkan Ramadhan Nugraha#super[1], Julian Dio Saputra#super[1], Gilang Maulana#super[1]] \
  #text(size: 9pt)[#super[1] D4 Teknik Informatika / Politeknik Negeri Bandung]
  #v(4pt)
  #text(size: 9pt, style: "italic")[Draf artikel untuk Tugas Besar Digital Image Processing]
]

#v(8pt)
#block(fill: luma(245), inset: 8pt, radius: 4pt)[
  *DRAF ARTIKEL — Tugas Besar Digital Image Processing.* Target minimum adalah jurnal SINTA 3; SINTA 2 merupakan target aspiratif, bukan jaminan. Kandidat awal Jurnal Geografi Gea perlu diperiksa kembali status akreditasi, cakupan, dan formatnya sebelum pengajuan. Pemeriksaan geometri dan citra Quincy masih berlanjut; angka dan batas interpretasi dilaporkan apa adanya.
]

= Abstrak

Penelitian ini menguji apakah indeks NDVI dan NDBI dari komposit musiman Landsat memperbaiki estimasi suhu permukaan lahan (land surface temperature, LST) ketika satu lokasi studi dikeluarkan seluruhnya dari data latih. Unit analisis adalah satu zona pada satu musim Juni–September, dan target prediksi adalah LST dalam °C. Data Landsat 8/9 Collection 2 Level-2 diproses dengan protokol masking kualitas, komposit median, dan ekstraksi statistik zonal serta manifest scene yang sama di Boardman, Quincy, dan Prineville. Model yang dibandingkan adalah rerata zona data latih, Random Forest (RF) dengan informasi zona, dan RF yang sama dengan NDVI serta NDBI. Evaluasi mencakup site holdout, year holdout 2013–2022 ke 2023–2026, dan joint site-and-year holdout. Pada aturan cakupan utama, 211 dari 252 zone-years dipertahankan; aturan sensitivitas yang lebih ketat mempertahankan 201. Pada pengujian lintas lokasi untuk semua zona, MAE RF turun dari 7,03 menjadi 2,34 °C di Boardman, 4,09 menjadi 2,60 °C di Quincy, dan 9,69 menjadi 3,44 °C di Prineville. Pada zona kampus Quincy seluas 4,76 ha, MAE turun dari 3,88 menjadi 1,67 °C. Arah perubahan pada zona ini bergantung pada batas yang digunakan. Jumlah lokasi dan hilangnya 41 dari 42 observasi cincin Prineville membatasi generalisasi.

*Keywords:* Landsat; suhu permukaan lahan; NDVI; NDBI; Random Forest regression; validasi lintas lokasi

#v(6pt)

*Abstract.* This study tests whether NDVI and NDBI from seasonal Landsat composites improve land surface temperature (LST) estimation when one study site is excluded entirely from training. The unit of analysis is one zone in one June–September season, and the target is LST in °C. Landsat 8/9 Collection 2 Level-2 data were processed with the same quality-masking, median-compositing, zonal-statistics, and scene-manifest protocol at Boardman, Quincy, and Prineville. The compared models are the training-zone mean, Random Forest (RF) with zone information, and the same RF with NDVI and NDBI added. Evaluation covers site holdout, year holdout from 2013–2022 to 2023–2026, and joint site-and-year holdout. Under the primary coverage rule, 211 of 252 zone-years are retained; the stricter rule retains 201. For all-zone site holdout, adding the indices reduced RF MAE from 7.03 to 2.34 °C at Boardman, 4.09 to 2.60 °C at Quincy, and 9.69 to 3.44 °C at Prineville. With the expanded 4.76 ha Quincy boundary, campus-only MAE fell from 3.88 to 1.67 °C. The direction of this campus-only result differed under the earlier boundary. Only three sites were studied, and 41 of 42 Prineville ring observations failed the primary coverage rule.

*Keywords:* Landsat; land surface temperature; NDVI; NDBI; Random Forest regression; cross-site validation

= Pendahuluan

Suhu permukaan lahan yang diturunkan dari penginderaan jauh merekam kondisi termal permukaan pada waktu akuisisi, dan berbeda dari suhu udara. Studi Landsat telah menggunakan indeks vegetasi dan karakteristik permukaan untuk menjelaskan variasi LST perkotaan; kekuatan hubungan dapat berubah menurut tipe tutupan dan skala pengamatan [@weng2004; @voogt2003]. Di Indonesia, studi di Medan menghitung LST, NDVI, dan NDBI dari Landsat untuk mengkaji distribusi urban heat island dengan regresi langsung [@pisyam2024]. Kajian tersebut dan studi sejenis umumnya berfokus pada hubungan spasial dalam satu kota atau beberapa tanggal, bukan pengujian transfer model ke lokasi yang seluruhnya ditahan.

NDVI dan NDBI merangkum respons spektral dari pasangan band yang berbeda [@rouse1974; @zha2003]. Keduanya dapat memberi informasi tentang keadaan permukaan yang terkait dengan LST, tetapi bukan pengukuran langsung vegetasi, material, atau proses penyebab suhu. Kontribusi prediktifnya perlu diuji dengan membandingkan fitur pada sampel dan pembagian evaluasi yang identik.

Random Forest dapat memodelkan hubungan nonlinier antara prediktor dan target [@breiman2001]. Namun, evaluasi acak pada data berstruktur spasial atau temporal dapat menempatkan pengamatan yang berdekatan di data latih dan uji. Skor tersebut tidak otomatis mewakili kinerja pada lokasi baru. Desain validasi perlu mengikuti struktur dependensi dan pertanyaan generalisasi [@roberts2017]. Evaluasi transfer LST lintas kota terbaru juga menunjukkan bahwa performa lokal tidak cukup untuk menyatakan model dapat dipindahkan tanpa validasi setempat [@zaki2026].

Penelitian ini berfokus pada pertanyaan: *apakah NDVI dan NDBI satu musim yang sama memperbaiki estimasi LST zonal ketika satu lokasi pusat data ditahan dari pelatihan?* Kontribusinya adalah protokol pengolahan citra yang seragam, pembandingan RF berpasangan dengan baseline rerata zona, tiga skema evaluasi yang sesuai dengan pertanyaan transfer, dan pemeriksaan sensitivitas cakupan serta agregasi zona. Perbandingan dibatasi pada Boardman, Quincy, dan Prineville. Penelitian tidak memprediksi titik atau tahun masa depan, tidak mengestimasi panas buangan komputasi, dan tidak menyimpulkan efek kausal operasional fasilitas.

= Data dan Metode

== Lokasi, unit analisis, dan data

Lokasi studi adalah AWS PDX Boardman, H5 Quincy II di Quincy, dan Meta Prineville. Jendela pengamatan adalah Juni–September 2013–2026. Data standar berasal dari Landsat 8/9 Collection 2 Level-2 [@usgsc2], dengan geometri dan UTM grid yang ditetapkan bersama. Setiap lokasi memiliki 84 kemungkinan observasi (14 tahun × enam zona), sehingga tabel mentah mencakup 252 zone-years. Manifest memuat 180 scene Boardman, 278 scene Quincy, dan 278 scene Prineville sebelum penyaringan cakupan. Pada 12 Desember 2026 kami mengekspor ulang seri Quincy dengan batas timur diperluas sekitar 127 m hingga tepi area beraspal. Poligon 4,76 ha diterapkan pada seluruh tahun. Perluasan mengubah wilayah agregasi dan titik awal cincin jarak. Dari 278 citra Quincy, 160 memenuhi ambang cakupan kampus 70%.

Unit analisis adalah rerata zonal pada satu tahun-musim, bukan piksel individual. Enam zona mencakup kampus penuh, area anotasi atap, sisa kampus, dan tiga ring jarak dari batas kampus. Kampus penuh merupakan agregat yang tumpang tindih dengan dua subzona kampus; karena itu hasil utama all-zones dilengkapi analisis disjoint-zones dan campus-only. Identitas serta kesesuaian sebagian geometri lokasi masih perlu diverifikasi terhadap citra bertanggal dan dokumen tapak.

#figure(
  image("figures/fig01_study_area.png", width: 100%),
  caption: [Tiga lokasi studi: Boardman (Oregon), Quincy (Washington), dan Prineville (Oregon). Batas county dan negara bagian digambar dari data U.S. Census Bureau; titik adalah pusat poligon kampus proyek. Inset menunjukkan posisi di Amerika Serikat kontinental.],
) <fig-map>

== Pemrosesan citra digital dan aturan cakupan

Alur DIP dijalankan dengan skrip GEE `03_common_lst_export.js`. Protokol menyaring produk Landsat yang sesuai, menerapkan masking piksel dan kualitas termal, membentuk komposit median Juni–September, lalu mengekstrak LST, NDVI, NDBI, fraksi piksel valid, dan daftar scene untuk zona yang sama. Rekaman termal Landsat beresolusi lebih kasar daripada grid keluaran 30 m; pengubahan grid tidak menambah resolusi informasi termal. Scene ID, tanggal, dan fraksi valid disimpan untuk audit.

Aturan cakupan utama mensyaratkan LST, NDVI, dan NDBI finite, validitas komposit zonal sekurang-kurangnya 70%, serta sedikitnya satu scene pada musim tersebut dengan cakupan valid kampus sekurang-kurangnya 70%. Ambang ini merupakan keputusan awal penelitian. Analisis sensitivitas menggunakan validitas zona 80% dan sedikitnya dua scene yang memenuhi ambang cakupan kampus. Baris dan tahun yang dikeluarkan dilaporkan; setiap model dalam satu perbandingan menggunakan baris yang sama.

#figure(
  image("figures/fig02_workflow.png", width: 100%),
  caption: [Alur penelitian: protokol citra yang sama di tiga lokasi, diikuti tiga desain holdout dan metrik error yang sama.],
) <fig-workflow>

#figure(
  table(
    columns: (1.25fr, 0.8fr, 0.8fr, 0.8fr, 0.8fr),
    table.header([Lokasi], [Baris awal], [Aturan utama], [Aturan ketat], [Catatan utama]),
    [Boardman], [84], [84], [84], [Perubahan indeks terlokalisasi di kampus; sinyal mulai 2021.],
    [Quincy], [84], [84], [84], [Tapak 4,76 ha termasuk area beraspal timur.],
    [Prineville], [84], [43], [33], [Eksklusi 41 dari 42 baris ring pada aturan utama.],
    [Total], [252], [211], [201], [Ketat: validitas zona ≥80%, ≥2 scene bersih.],
  ),
  caption: [Baris zone-year sebelum dan sesudah aturan cakupan.],
) <tab-coverage>

Pada aturan utama, 41 baris yang dikeluarkan seluruhnya berasal dari ring Prineville: 13 pada ring 0–500 m, 14 pada 500 m–1 km, dan 14 pada 1–2 km. Diagnosis piksel per scene (`tools/prineville_scene_qa.py`, 27 scene) menunjukkan gerbang dominan adalah `ST_QA < 3 K` di semua zona, sedangkan `QA_PIXEL`, `QA_RADSAT`, dan `ST_CDIST` hampir tidak menghapus piksel; eksklusi ring karena itu merupakan konsekuensi ambang ketidakpastian LST, bukan kontaminasi awan. Pada aturan ketat, jumlah baris tersisa turun menjadi 201. Ketiadaan hampir seluruh ring Prineville membatasi perbandingan all-zones dan wajib dilaporkan bersama hasil campus-only.

Audit tabel Boardman (`tools/boardman_data_audit.py`) menunjukkan ekspor umum lengkap (84/84 zone-years) dan perubahan NDVI/NDBI terkonsentrasi di tiga zona kampus, sementara tiga ring jarak tetap mendekati baseline. Penurunan NDVI kampus terbesar terjadi pada 2021, satu musim sebelum izin zonasi Maret 2022. Pembacaan piksel independen dari arsip Landsat publik (`tools/boardman_scene_qa.py`) mereproduksi fraksi cakupan per scene 2023–2024 dalam selisih 0,008 dan menunjukkan kampus sudah berada pada kondisi vegetasi rendah pada 9 Juni 2021 sementara ring tetap hijau. Pemeriksaan seluruh scene bersih 2020–2024 (24 scene) menunjukkan rentang NDVI 2020 dan 2021 tidak tumpang tindih, sehingga onset bukan artefak satu scene; enam scene bersih 2022 tidak tersedia di arsip publik. Onset 2021 karena itu merupakan perubahan tutupan lahan nyata, bukan artefak komposit, tetapi pembersihan tersebut mendahului izin dan bukan tanggal konstruksi. Seri legacy tidak mereproduksi pola terlokalisasi tersebut dan tidak dipakai sebagai bukti independen.

== Model regresi

Target adalah LST observasi dalam °C. Tiga metode dipasang pada data latih setiap split:

1. *Training-zone mean*: rerata LST training untuk kategori yang relevan pada split. Untuk site holdout, kategori baseline adalah tipe zona; untuk year holdout, kategori meliputi lokasi dan zona.
2. *RF + zone*: Random Forest dengan fitur kategori zona; site ID hanya digunakan untuk year holdout pada lokasi yang sudah dikenal. Site ID tidak diberikan pada evaluasi transfer lintas lokasi.
3. *RF + zone + NDVI/NDBI*: konfigurasi RF yang sama dengan dua indeks sezaman ditambahkan sebagai prediktor; site ID tetap tidak dipakai untuk site holdout dan joint holdout.

RF memakai 150 pohon, `min_samples_leaf=3`, dan seed 42. Encoder kategori dipasang dalam pipeline model. Seluruh baseline dan varian RF dilatih hanya menggunakan bagian latih pada split yang bersangkutan. Penambahan indeks diuji sebagai perubahan MAE antara RF + zone dan RF + zone + NDVI/NDBI pada observasi uji identik. Tidak ada SVM atau eksperimen klasifikasi tutupan lahan dalam rancangan maupun hasil paper ini.

== Desain evaluasi dan metrik

Tiga split menjawab pertanyaan berbeda:

- *Site holdout* (utama): melatih model pada dua lokasi dan menguji seluruh tahun yang memenuhi cakupan pada lokasi ketiga, diulang untuk ketiga lokasi.
- *Year holdout*: melatih pada 2013–2022 dan menguji 2023–2026 untuk setiap lokasi yang dikenal.
- *Joint site-and-year holdout*: melatih pada 2013–2022 di dua lokasi lain dan menguji 2023–2026 pada lokasi yang ditahan.

Metrik adalah MAE, RMSE, dan signed bias yang didefinisikan sebagai estimasi dikurangi LST observasi. Bias positif menunjukkan estimasi lebih tinggi dari observasi; bias negatif menunjukkan estimasi lebih rendah. Tidak dibuat interval kepercayaan dengan menganggap setiap zone-year independen. Zona dan tahun berulang dalam lokasi, sedangkan jumlah lokasi hanya tiga; struktur ketergantungan ini membatasi inferensi statistik.

= Hasil

== Site holdout: all-zones

Pada aturan utama, site holdout mempertahankan 84 test rows untuk Boardman dan Quincy serta 43 untuk Prineville. Tabel @tab-site menampilkan MAE ketiga metode dan RMSE/bias RF dengan indeks. RF + zone tanpa indeks hampir sama dengan baseline rerata zona. Penambahan NDVI/NDBI menurunkan MAE all-zones pada ketiga lokasi.

#figure(
  table(
    columns: (1.05fr, 0.55fr, 0.55fr, 0.65fr, 0.75fr, 0.75fr, 0.75fr, 0.7fr),
    table.header([Target], [n train/test], [Tahun uji], [Zone mean MAE], [RF+zone MAE], [RF+indices MAE], [RF+indices RMSE], [RF+indices bias]),
    [Boardman], [127/84], [14], [7.02], [7.03], [2.34], [3.21], [+1.08],
    [Quincy], [127/84], [14], [4.12], [4.09], [2.60], [3.33], [−0.04],
    [Prineville], [168/43], [14], [9.70], [9.69], [3.44], [3.89], [−3.44],
  ),
  caption: [Site holdout all-zones pada ekspor umum (suhu dalam °C). `RF+indices` berarti RF dengan zona, NDVI, dan NDBI.],
) <tab-site>

Penurunan MAE setelah penambahan indeks mencapai 4,69 °C di Boardman, 1,49 °C di Quincy, dan 6,25 °C di Prineville. Selisih dihitung sebelum pembulatan.

#figure(
  image("figures/fig03_model_mae.png", width: 100%),
  caption: [MAE lintas lokasi pada semua zona (kiri) dan zona kampus penuh (kanan). Penambahan indeks menurunkan MAE pada ketiga lokasi di kedua panel.],
) <fig-mae>

#figure(
  image("figures/fig04_predictions.png", width: 100%),
  caption: [LST observasi versus estimasi RF+zone+NDVI/NDBI pada site holdout semua zona. Garis putus-putus adalah garis 1:1. Prineville menyumbang 42 observasi zona internal dan satu observasi cincin.],
) <fig-predictions>

== Perbandingan campus-only dan sensitivitas zona

Analisis kampus penuh membandingkan 14 musim per lokasi. Penambahan indeks menurunkan MAE di tiga lokasi pada kedua aturan cakupan.

#figure(
  table(
    columns: (1.15fr, 1fr, 1fr, 1fr, 1fr),
    table.header([Lokasi], [All-zones utama], [Campus utama], [All-zones ketat], [Campus ketat]),
    [Boardman], [+4.69], [+5.27], [+4.40], [+5.23],
    [Quincy], [+1.49], [+2.21], [+1.97], [+1.76],
    [Prineville], [+6.25], [+5.96], [+6.28], [+5.97],
  ),
  caption: [Pengurangan MAE (°C) dari RF+zone ke RF+indices. Nilai positif berarti error menurun; nilai negatif berarti error meningkat.],
) <tab-sensitivity>

MAE kampus penuh dengan indeks mencapai 3,93 °C di Boardman, 1,67 °C di Quincy, dan 3,82 °C di Prineville. Di Quincy, MAE turun dari 3,88 menjadi 1,67 °C pada aturan utama dan dari 3,97 menjadi 2,21 °C pada aturan ketat. Kesalahan absolut turun pada 11 dari 14 musim dalam pengujian utama. Pada zona tanpa agregat kampus penuh, MAE Quincy turun dari 4,19 menjadi 2,88 °C.

== Year holdout dan joint holdout

Pada year holdout, model dilatih menggunakan data sampai 2022 dan diuji pada 2023–2026 di lokasi yang dikenal. Joint holdout sekaligus menahan lokasi target dan tahun terbaru. Tabel @tab-temporal melaporkan hasil RF+indices; jumlah test rows untuk Prineville lebih kecil karena aturan cakupan.

#figure(
  table(
    columns: (1.1fr, 1.2fr, 0.65fr, 0.65fr, 0.8fr, 0.8fr, 0.8fr),
    table.header([Split], [Target], [n test], [Tahun], [MAE], [RMSE], [Bias]),
    [Year], [Boardman], [24], [4], [3.28], [4.40], [+1.00],
    [Year], [Quincy], [24], [4], [1.31], [1.63], [−1.02],
    [Year], [Prineville], [12], [4], [2.01], [2.14], [+2.01],
    [Joint], [Boardman], [24], [4], [2.94], [4.10], [+1.23],
    [Joint], [Quincy], [24], [4], [2.43], [3.00], [+1.85],
    [Joint], [Prineville], [12], [4], [2.84], [2.92], [−2.84],
  ),
  caption: [RF+indices pada year holdout dan joint site-and-year holdout dengan aturan cakupan utama; suhu dan error dalam °C.],
) <tab-temporal>

Bias Prineville berubah dari +2,01 °C saat tahun ditahan menjadi −3,44 °C saat lokasi ditahan. Ketika lokasi dan tahun ditahan bersama, bias mencapai +1,85 °C di Quincy dan −2,84 °C di Prineville.

== Konteks tapak Boardman

Sinyal Boardman perlu dibaca sebagai konteks tapak, bukan sebagai label konstruksi. Gambar @fig-boardman-ts menunjukkan NDVI kampus turun tajam pada 2021, sementara ring 0–2 km tetap stabil; NDBI kampus berubah dari negatif ke sekitar nol, dan LST kampus naik. Pola ini konsisten dengan perubahan tutupan lokal, tetapi LST tahun 2024 tetap outlier dan tidak boleh dibaca sebagai deret operasional.

#figure(
  image("figures/fig05_boardman_timeseries.png", width: 100%),
  caption: [Rerata zonal Boardman 2013–2026: kampus penuh versus gabungan ring 0–2 km. Area kuning menandai periode pasca-onset 2021; garis titik adalah izin zonasi Maret 2022. LST 2024 adalah outlier dan tidak dipakai sebagai bukti operasional.],
) <fig-boardman-ts>

Pembacaan piksel independen dari arsip Landsat publik menunjukkan kampus sudah berada pada kondisi vegetasi rendah pada 9 Juni 2021, lebih dari sembilan bulan sebelum izin zonasi, sementara ring tetap hijau. Panel citra lengkap untuk 2019–2024 ada di Lampiran (Gambar @fig-boardman-imagery). Ini menjelaskan onset 2021 sebagai perubahan tutupan lahan nyata, tetapi penyebabnya masih dapat berupa pertanian, persiapan lahan, atau pekerjaan awal; bukan tanggal konstruksi.

== Tinjauan pustaka terkait dan posisi penelitian

Studi LST perkotaan di Jurnal Geografi Gea, misalnya analisis Medan 2013–2022, menurunkan LST, NDVI, dan NDBI dari Landsat serta menggunakan regresi langsung untuk mengkaji UHI dalam satu wilayah [@pisyam2024]. Studi Gea di Kotamobagu menelaah perubahan kepadatan vegetasi dan LST dengan dukungan interpretasi lapangan [@dama2025]. Keduanya memberi konteks komparatif lokal, sedangkan penelitian ini berfokus pada estimasi prediktif dan uji transfer ke lokasi yang tidak dilatih. Studi LST–vegetasi Landsat lainnya menekankan bahwa hubungan suhu dan indeks bergantung pada tipe tutupan dan skala [@weng2004]. Penelitian ini tidak membandingkan besar koefisien atau error secara langsung karena unit analisis dan tujuan inferensinya berbeda. Perbedaannya adalah pertanyaan generalisasi: apakah fitur yang sama membantu ketika lokasi geografis tidak hadir pada pelatihan.

Validasi lintas lokasi sejalan dengan perhatian pada struktur spasial dan temporal dalam evaluasi model [@roberts2017]. Studi lintas kota terbaru yang menggunakan Random Forest untuk downscaling LST juga melaporkan penalti transfer dan perlunya validasi lokal [@zaki2026], tetapi target resolusi, prediktor, unit analisis, dan jumlah kota berbeda dari studi ini. Tinjauan final harus menambahkan perbandingan terstruktur dengan artikel terbaru dari jurnal target, khususnya studi yang melaporkan desain transfer, baseline, dan metrik error yang dapat dibandingkan.

= Pembahasan

Hasil Quincy peka terhadap batas spasial. Pada poligon awal 2,78 ha, MAE kampus penuh meningkat dari 3,18 menjadi 3,91 °C ketika indeks ditambahkan. Pada poligon 4,76 ha yang mencakup area beraspal timur, MAE turun dari 3,88 menjadi 1,67 °C. Batas direvisi setelah hasil awal diketahui. Kedua eksperimen menggunakan target dan fitur yang dirata-ratakan atas luasan berbeda, sehingga perbandingan ini merupakan analisis sensitivitas eksploratif.

Baseline rerata zona dan RF+zone memiliki MAE yang hampir sama pada site holdout. Hal ini menunjukkan bahwa model kategori saja tidak memberi perbaikan yang berarti dibanding baseline sederhana pada tabel utama. Perbaikan RF+indices karena itu merupakan bukti awal bahwa fitur spektral mengandung informasi prediktif tambahan dalam sebagian pengaturan, bukan bukti bahwa dua indeks tersebut adalah mekanisme fisik atau variabel kausal. Pemeriksaan residual per tahun dan zona serta analisis `disjoint_zones` diperlukan untuk memastikan pola tidak didominasi agregat kampus yang bertumpang tindih.

Bias rata-rata RF dengan indeks pada semua zona mencapai +1,08 °C di Boardman, −0,04 °C di Quincy, dan −3,44 °C di Prineville. Bias yang mendekati nol di Quincy masih menyertai MAE 2,60 °C karena kesalahan positif dan negatif dapat saling mengimbangi.

#figure(
  image("figures/fig06_residuals.png", width: 100%),
  caption: [Bias rerata per lokasi dan tahun uji pada site holdout semua zona dengan RF+indices. Sel biru berarti estimasi lebih rendah dari observasi; sel merah berarti lebih tinggi. Nilai Boardman 2024 dipengaruhi outlier LST tahun tersebut.],
) <fig-residuals>

== Keterbatasan dan pekerjaan lanjutan

1. Prineville kehilangan 41 dari 42 observasi ring pada aturan utama, terutama karena ambang `ST_QA < 3 K` dan bukan karena awan. Pelaporan harus menyertakan matched campus-only dan aturan cakupan ketat, bukan menyembunyikan eksklusi.
2. Zone-years berulang dan zona agregat bertumpang tindih. Pengamatan tidak independen; ringkasan skor tidak boleh diperlakukan sebagai ribuan sampel independen.
3. Hanya ada tiga lokasi. Bootstrap atau interval yang memperlakukan setiap baris sebagai independen akan memberi ketidakpastian terlalu optimistis. Jika interval ditambahkan, unit resampling harus berupa tahun atau lokasi dan keterbatasan tiga lokasi harus dinyatakan.
4. Audit tabel, QA piksel per scene, dan pemeriksaan citra bertanggal Boardman sudah selesai; citra menunjukkan pembersihan lahan sebelum izin 2022 dan perubahan berskala bangunan pada 2022–2024, tetapi bukan tanggal konstruksi atau operasi. Pencocokan poligon dengan rencana tapak Z-2956-22 masih opsional dan belum tersedia. Quincy memerlukan pencocokan geometri atap dan dokumen izin; 2016 tetap transisi kandidat. Audit tabel dan QA piksel Prineville juga sudah selesai: perubahan spektral 2018 terlokalisasi di kampus, ring gugur karena `ST_QA`, dan seri legacy serta piksel referensi satu tanggal bukan konfirmasi independen; pemisah 2018 tetap transisi kandidat, bukan tanggal konstruksi.
5. LST Landsat adalah suhu permukaan pada waktu lintasan. Hasil tidak membuktikan suhu udara, panas server, beban AI, ataupun hubungan sebab-akibat dengan operasi pusat data.
6. Sebelum pengajuan, reproduksi semua tabel dari enam ekspor asli, tambahkan peta area dan plot residual final, dokumentasikan versi skrip/geometri/tanggal ekspor, dan lengkapi tinjauan pustaka jurnal sasaran.

= Kesimpulan

Dengan batas studi terbaru, penambahan NDVI dan NDBI menurunkan MAE lintas lokasi pada ketiga tapak, baik untuk semua zona maupun kampus penuh. Hasil Quincy sensitif terhadap delineasi kampus. Evaluasi lanjutan memerlukan lebih banyak lokasi dan batas yang ditetapkan sebelum pengujian.

= Ketersediaan data dan kode

Tabel zonal dan manifest scene untuk ketiga lokasi disimpan di `data/processed/research_common_inputs/`. Keluaran audit tabel dan QA piksel disimpan di `data/processed/boardman_data_audit/`, `data/processed/boardman_scene_qa/`, `data/processed/prineville_data_audit/`, `data/processed/prineville_scene_qa/`, `data/processed/quincy_data_audit/`, dan `data/processed/quincy_scene_qa/`. Skrip ekspor bersama berada di `gee_scripts/03_common_lst_export.js`, sedangkan skrip audit berada di direktori `tools/`. Citra Landsat 8/9 Collection 2 Level-2 berasal dari USGS dan diakses melalui Google Earth Engine; QA piksel independen memakai Microsoft Planetary Computer. Citra NAIP berasal dari USDA. Tidak ada data pribadi atau data operasional fasilitas yang digunakan.

*Benturan kepentingan.* Penulis menyatakan tidak ada benturan kepentingan. *Pendanaan.* Penelitian ini tidak menerima pendanaan eksternal.

= Lampiran: citra Landsat bertanggal Boardman

#figure(
  image("figures/fig07_boardman_imagery.png", width: 74%),
  caption: [Panel true colour, NDVI, dan NDBI Boardman untuk scene Landsat 8/9 yang paling bersih pada 2019–2024. Garis hitam adalah batas kampus dan ring; garis biru muda adalah poligon atap. Semua panel menggunakan skala warna yang sama.],
) <fig-boardman-imagery>

#bibliography("references.bib", style: "ieee")
