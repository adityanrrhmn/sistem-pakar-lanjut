# Sumber data: penyakit daun padi

Semua bahan mentah yang dipakai atau bisa dipakai untuk basis pengetahuan ada di folder ini. Diunduh 25 November 2026. Ringkasan pengetahuannya ada di [docs/pengetahuan_penyakit_daun_padi.md](../../docs/pengetahuan_penyakit_daun_padi.md).

`MANIFEST.csv` mendaftar setiap berkas beserta ukuran dan sha256. Jalankan `python buat_manifest.py` setelah isi folder berubah.

## Isi folder

| Folder | Isi | Ukuran | Ikut Git |
|---|---|---|---|
| `literatur/` | Lembar fakta, buku skala, jurnal, laporan Kementan yang dikutip di dokumen pengetahuan | 14 MB | ya |
| `terstruktur/` | Tesaurus, basis data taksonomi, dan ontologi pembanding | 0,6 MB | ya |
| `statistik_kementan/` | Buku statistik OPT Kementan dan CSV hasil ekstraksinya | 24 MB | ya |
| `dataset_gambar/` | Empat dataset foto daun padi berlabel penyakit | 405 MB | tidak |

`dataset_gambar/` dikecualikan lewat `.gitignore` karena dua arsipnya melebihi batas 100 MB per berkas di GitHub. Anggota lain mendapatkannya dengan `python unduh_dataset_gambar.py`, yang juga memeriksa checksum.

## 1. Literatur

| Berkas | Isi | Asal | Lisensi |
|---|---|---|---|
| `literatur/irri_rkb/` | 13 lembar fakta penyakit, HTML asli dan versi teks | IRRI Rice Knowledge Bank | CC BY-NC-SA 3.0 (tautan di kaki halaman) |
| `literatur/irri_rice_doctor/` | 4 lembar fakta hara: kahat N, K, Zn dan keracunan Fe | IRRI Rice Doctor | CC BY-NC-SA 3.0 |
| `literatur/irri_ses/` | Standard Evaluation System for Rice (PDF) | IRRI | Tidak tercantum di berkas |
| `literatur/irri_manual_2025/` | Manual on Biotic Stress Resistance Evaluation, versi teks dari CGSpace | IRRI 2025 | Hak cipta IRRI; lisensi terbuka tidak tercantum |
| `literatur/jurnal/Aditya_2015_…` | Ketahanan lapangan lima genotipe padi terhadap HDB | J Fitopatol Indones 11(5) | Akses terbuka; lisensi tidak tercantum di PDF |
| `literatur/jurnal/Sudir_Suparyono_1996_…` | Keparahan hawar daun jingga (PDF pindaian, tanpa lapisan teks) | J Perlindungan Tanaman Indonesia 2(1) | Akses terbuka; lisensi tidak tercantum di PDF |
| `literatur/jurnal/Praptana_2009_…` | Keragaman virus tungro di daerah endemis | J Perlindungan Tanaman Indonesia 15(1) | Akses terbuka; lisensi tidak tercantum di PDF |
| `literatur/kementan/BBPPMBTPH_2021_…` | Kajian karakter gejala penyakit padi di lapang | Balai Besar PPMBTPH, Kementan | Publikasi pemerintah; lisensi tidak tercantum |

Lembar fakta IRRI yang juga tersimpan tetapi di luar lingkup daun: `sheath-rot` dan `bacterial-sheath-brown-rot`.

## 2. Data terstruktur

### AGROVOC (`terstruktur/agrovoc/`)

- `konsep_penyakit_daun_padi.csv`: 50 konsep dengan IRI, label Inggris, sinonim, dan konsep induk. Mencakup penyakit (rice blast disease, tungro disease), patogen (*Pyricularia oryzae*, *Xanthomonas oryzae*, *Cochliobolus miyabeanus*, *Rhizoctonia solani*), virus, dan vektor.
- `ambil_agrovoc.py`: skrip yang menghasilkan CSV itu.
- Kegunaan: IRI untuk `skos:exactMatch`, sesuai rencana Peran 2.
- AGROVOC tidak punya label bahasa Indonesia. Label `@id` harus kita isi sendiri.
- Hasil pencarian masih memuat beberapa konsep yang tidak relevan (misalnya *Cercospora* pada tanaman lain). Pilih yang dipakai saja.
- Lisensi: tidak tercantum di endpoint. Cek halaman AGROVOC di situs FAO sebelum redistribusi.

### Wikidata (`terstruktur/wikidata/`)

- `taksa.csv`: 30 takson (patogen, virus, vektor, padi) dengan QID, NCBI Taxonomy ID, kode EPPO, GBIF ID, dan takson induk.
- `penyakit.csv`: item penyakit. Hanya dua yang ditemukan (tungro, sheath blight of rice); cakupan Wikidata untuk penyakit padi tipis.
- `kueri_taksa.rq`, `kueri_penyakit.rq`: kueri SPARQL-nya.
- Lisensi: CC0.

### RiceDO dan TreatO (`terstruktur/ricedo/`)

- `RiceDO.owl`, `RiceDO2.owl`: ontologi penyakit padi dari proyek RiceMan (AIT Thailand). Versi 2 berisi 187 kelas, termasuk 10 kelas penyakit yang juga ada di daftar kita dan kelas gejala seperti `SpotOnLeaf`, `EllipsoidSpotOnLeaf`, `BlightOnBoundaryLeaf`.
- `TreatO.owl`: ontologi tindakan pengendalian, 66 kelas.
- Asal: https://github.com/RiceManFramework/riceman. Makalahnya: Jearanaiwongkul dkk. 2021, Applied Sciences 11(21):10450.
- **Lisensi tidak dinyatakan** di repositori maupun di AgroPortal. Pakai sebagai pembanding rancangan dan kutip makalahnya. Jangan menyalin isinya ke `padi.ttl` tanpa izin penulis.

## 3. Statistik Kementan

`statistik_kementan/luas_serangan_penyakit_daun_padi.csv`: luas tambah serangan per provinsi untuk blas, hawar daun bakteri (kresek), dan tungro. 864 baris.

| Kolom | Arti |
|---|---|
| `penyakit`, `provinsi`, `tahun` | Baris `INDONESIA` adalah total nasional dari buku |
| `terkena_ha` | Luas terkena, termasuk puso |
| `puso_ha` | Luas puso |
| `luas_pengendalian_ha` | Luas pengendalian |
| `angka_sementara`, `catatan` | `ya` bila buku menandai tahun itu belum final, dengan tanggal potong datanya |
| `berkas_sumber`, `halaman_pdf` | Buku dan halaman PDF asal angka |

Cakupan:

| Penyakit | Tahun yang ada | Tahun yang tidak ada |
|---|---|---|
| Blas | 2018–2020, 2022–2024 | 2021, 2025 |
| Hawar daun bakteri | 2018–2020, 2022–2025 | 2021 |
| Tungro | 2018–2020, 2022–2025 | 2021 |

Hal yang perlu diketahui sebelum memakai CSV ini:

- **Tahun yang sama bisa muncul dua kali** dari edisi buku berbeda, dan angkanya bisa berbeda karena edisi lama masih sementara. Contoh: HDB 2024 tercatat 22.856 ha di edisi 2024 dan 27.804,4 ha di edisi 2025. Pakai edisi terbaru.
- Sel kosong berarti buku menulis tanda "-" atau mengosongkan sel. Keduanya tidak dibedakan.
- Edisi 2025 memakai satu angka desimal dan 38 provinsi; edisi sebelumnya bilangan bulat dan 34 provinsi.
- Jumlah provinsi berbeda sampai 5 ha dari baris total di 55 kolom, karena pembulatan di buku. Tidak ada selisih yang lebih besar.
- Tahun 2021 hanya ada di edisi 2023, dan tabel blas 2023–2025 hanya ada di edisi 2025. Kedua bagian itu berupa gambar tanpa lapisan teks, jadi tidak diekstrak. PDF-nya tersimpan untuk dibaca manual: edisi 2023 dan edisi 2025 halaman 71.

`ekstrak_tabel.py` menghasilkan ulang CSV dari PDF. Skrip ini butuh `pdftotext` versi xpdf (bawaan Git for Windows).

Asal: Pusat Data dan Sistem Informasi Pertanian, Kementerian Pertanian, satudata.pertanian.go.id. Data dari Direktorat Jenderal Tanaman Pangan. Lisensi tidak tercantum di buku.

## 4. Dataset gambar

| Folder | Dataset | Kelas dan jumlah gambar | Lisensi |
|---|---|---|---|
| `uci_rice_leaf_diseases/` | Rice Leaf Diseases, UCI ML Repository. DOI 10.24432/C5R013 | Bacterial leaf blight 40, Brown spot 40, Leaf smut 40 | Kolom lisensi kosong di API UCI; cek halaman dataset |
| `mendeley_fwcj7stb8r/` | Rice Leaf Disease Image Samples (Sethy 2020). DOI 10.17632/fwcj7stb8r.2 | Bacterial blight 1.584, Blast 1.440, Brown spot 1.600, Tungro 1.308 | CC BY 4.0 |
| `mendeley_dwtn3c6w6p/` | Rice Leaf Diseases Dataset. DOI 10.17632/dwtn3c6w6p.1 | Bacterial blight 1.604, Brown spot 1.620, Leaf smut 1.460 | CC BY 4.0 |
| `mendeley_sjkptpgv79/` | RiceLeafDisease-BD5. DOI 10.17632/sjkptpgv79.2 | Blast 720, Narrow brown spot 476, Sheath blight 626, Tungro 494, Normal 834 | CC BY 4.0 |

- Arsip disimpan apa adanya (zip, 7z, rar) dan belum diekstrak. `tar` bawaan Windows 11 bisa membuka ketiganya.
- Deskripsi dataset `dwtn3c6w6p` menyebut atribut cuaca, tetapi arsipnya hanya berisi gambar. Tidak ada berkas tabel di dalamnya.
- Foto-foto ini dari India dan Bangladesh, bukan Indonesia.
- Gambar bukan sumber pengetahuan untuk rules. Gunanya untuk komponen hybrid (klasifikasi foto) kalau jadi dikerjakan, dan sebagai contoh visual gejala.

## 5. Yang ditemukan tetapi tidak diunduh

| Sumber | Alasan |
|---|---|
| Mendeley `4sdw6gstgs` (5,9 GB), `zfwkkdj6dk` (8,7 GB), `g7tcwvshff` (1,0 GB), `kx9rx8p2mz` (0,5 GB) | Terlalu besar dan kelasnya sudah terwakili. Semuanya CC BY 4.0 |
| Paddy Doctor (16.225 gambar, ada `metadata.csv` varietas dan umur tanaman) | IEEE DataPort dan Kaggle meminta login |
| Rice Disease Risk Assessment Dataset v1.0 (tabel 236 baris, CC BY 4.0) | IEEE DataPort meminta login |
| Repositori Kementan, Neliti, brosur BPTP | Tidak bisa dijangkau; daftarnya di Bagian 9.1 dokumen pengetahuan |

Dua dataset IEEE DataPort itu yang paling layak diambil manual bila kelompok punya akun.
