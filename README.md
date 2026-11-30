# Sistem Pakar Penyakit Daun Padi

Project akhir mata kuliah Sistem Pakar Lanjut. Sistem pakar berbasis knowledge graph (RDF/OWL) dengan rule IF-THEN bersumber pustaka, reasoning bertingkat sampai fixpoint, dan penjelasan yang bisa ditelusuri dari setiap kesimpulan sampai ke fakta masukan dan sumber tertulisnya.

Pengguna menceritakan gejala atau mengirim foto daun. Model bahasa hanya mengubah cerita itu menjadi fakta pengamatan. Dugaan penyakit, anjuran pengendalian, dan peringatan seluruhnya diturunkan oleh rule.

## Daftar isi

1. [Ringkasan](#1-ringkasan)
2. [Domain dan ruang lingkup](#2-domain-dan-ruang-lingkup)
3. [Arsitektur](#3-arsitektur)
4. [Basis pengetahuan](#4-basis-pengetahuan)
5. [Rule dan mesin inferensi](#5-rule-dan-mesin-inferensi)
6. [Alur konsultasi](#6-alur-konsultasi)
7. [Antarmuka](#7-antarmuka)
8. [Evaluasi](#8-evaluasi)
9. [Cara menjalankan, langkah demi langkah](#9-cara-menjalankan-langkah-demi-langkah)
10. [API](#10-api)
11. [Struktur repo](#11-struktur-repo)
12. [Pengujian](#12-pengujian)
13. [Batasan](#13-batasan)
14. [Sumber](#14-sumber)

## 1. Ringkasan

| | |
|---|---|
| Domain | Diagnosis penyakit daun padi dan rekomendasi pengendaliannya |
| Basis pengetahuan | 10 penyakit, 26 gejala, 40 rule, 18 sumber pustaka |
| Ukuran graf | 1.602 triple ditulis, 1.759 triple tambahan diturunkan reasoner OWL 2 RL |
| Rule | 5 strata: L1 abstraksi (6), L2 dugaan (11), L3 status (6), L4 rekomendasi (11), L5 alert (6) |
| Penjelasan | Rantai alasan (HOW), mengapa-tidak (WHY NOT), diagnosis banding, linimasa rule |
| Evaluasi | 33 dari 33 skenario uji lulus; 20 dari 20 dugaan penyakit benar; 40 dari 40 rule terpicu |
| Teknologi | Python, RDFLib, owlrl, SPARQL 1.1, FastAPI, HTML/CSS/JavaScript polos, OpenRouter atau API Anthropic untuk parser |

## 2. Domain dan ruang lingkup

Sistem mendiagnosis sepuluh penyakit daun padi dan memberi anjuran pengendaliannya.

| Penyakit | Golongan | Gejala khas di KB | Rule dugaan |
|---|---|---|---|
| Blas daun | jamur | 3 | R-L2-01 |
| Bercak coklat | jamur | 3 | R-L2-02 |
| Bercak coklat sempit | jamur | 1 | R-L2-03 |
| Leaf scald | jamur | 3 | R-L2-04 |
| Hawar daun bakteri | bakteri | 8 | R-L2-05, R-L2-06 |
| Bakteri daun bergaris | bakteri | 2 | R-L2-07 |
| Hawar daun jingga | bakteri | 1 | R-L2-08 |
| Tungro | virus | 4 | R-L2-09 |
| Kerdil rumput | virus | 3 | R-L2-10 |
| Kerdil hampa | virus | 3 | R-L2-11 |

Pengetahuannya dikumpulkan dari lembar fakta IRRI Rice Knowledge Bank, Standard Evaluation System IRRI, manual IRRI 2025, jurnal fitopatologi Indonesia, dan laporan Kementan. Ringkasannya ada di [docs/pengetahuan_penyakit_daun_padi.md](docs/pengetahuan_penyakit_daun_padi.md). Lima belas competency question yang harus bisa dijawab knowledge graph ada di [docs/cq.md](docs/cq.md).

## 3. Arsitektur

```mermaid
flowchart LR
    U[Pengguna: teks atau foto daun] --> P[Parser LLM atau kata kunci]
    P <--> A[Agen basis data: cek istilah]
    P --> X[ABox kasus Turtle]
    X --> C[Pemeriksa ABox]
    C --> R[Reasoner: closure OWL RL + rule L1 sampai L5 sampai fixpoint]
    KB[(Knowledge graph: ontologi, KB, rules.ttl)] --> R
    KB --> Q[Kueri SPARQL]
    R --> D[Keputusan: anjuran atau pertanyaan berikutnya]
    Q --> D
    D --> J[Jawaban dari label KB]
    R --> T[Penjelasan: rantai alasan, mengapa-tidak, banding]
    J --> U
    T --> W[Antarmuka web]
```

Prinsipnya: model bahasa tidak pernah menyimpulkan. Ia hanya menyusun fakta pengamatan, dan setiap istilah yang dipakainya dipastikan dulu ke agen basis data. Fakta itu diperiksa secara deterministik sebelum masuk reasoner. Semua kesimpulan, teks pertanyaan, dan teks jawaban disusun dari hasil rule dan label di basis pengetahuan.

| Lapisan | Berkas | Tugas |
|---|---|---|
| Ontologi (TBox) | `ontology/padi.ttl` | kelas, properti, himpunan nilai tertutup |
| Basis pengetahuan | `data/kb/*.csv` lalu `data/kb.ttl` | penyakit, patogen, gejala, tindakan, pemicu, varietas, beserta sumbernya |
| Rule sebagai data | `rules/tabel_rules.csv`, `rules/L*.ru` lalu `data/rules.ttl` | rule yang bisa dijalankan sekaligus ditanyakan lewat SPARQL |
| Pemeriksa ABox | `engine/cek_abox.py` | menolak istilah atau properti yang tidak ada di kosakata |
| Reasoner | `engine/reasoner.py` | closure OWL RL, rule per strata sampai fixpoint, pencatatan derivasi |
| Agen basis data | `app/agen_db.py` | menjawab "istilah ini ada atau tidak", hanya-baca |
| Alur konsultasi | `app/alur.py` | delapan langkah per giliran dengan bukti tiap langkah |
| Penjelasan | `app/telusur.py` | graf alasan, kartu rule, mengapa-tidak, banding, evaluasi, SPARQL |
| Server | `app/server.py` | API FastAPI dan penyaji antarmuka |
| Antarmuka | `app/web/` | lima halaman HTML, CSS, dan JavaScript tanpa framework |
| GraphDB (opsional) | `docker-compose.yml`, `engine/graphdb.py` | menyimpan dan menanyai graf dari luar |
| Proksi GraphDB | `engine/proksi_graphdb.py` | membuka GraphDB ke internet dalam mode hanya-baca |
| Peluncur | `jalankan.py` | satu perintah: GraphDB, UI, proksi, dan tunnel HTTPS |

## 4. Basis pengetahuan

Basis pengetahuan ditulis sebagai CSV supaya mudah diperiksa anggota tim, lalu dibangun menjadi Turtle oleh `data/bangun_kb.py`. Setiap baris CSV punya kolom `sumber` dengan kode pustaka seperti `[I-HDB]` atau `[A15]`.

| CSV | Isi |
|---|---|
| `penyakit.csv` | penyakit, kelas (jamur, bakteri, virus), sinonim, patogen penyebab, padanan AGROVOC dan Wikidata |
| `patogen.csv` | nama ilmiah, sinonim, golongan |
| `gejala.csv` | gejala daun dan tanaman, sinonim untuk parser kata kunci, definisi |
| `penyakit_gejala.csv` | gejala yang ditimbulkan tiap penyakit |
| `faktor_pemicu.csv`, `penyakit_pemicu.csv` | kondisi yang memicu tiap penyakit |
| `tindakan.csv`, `tindakan_penyakit.csv` | tindakan pengendalian (kultur teknis dan kimia) |
| `varietas.csv` | varietas dan ketahanannya |

Reasoner OWL 2 RL melengkapi graf dengan fakta seperti subkelas, properti kebalikan (`menimbulkanGejala` dan `gejalaDari`), dan property chain. Hasilnya 1.759 triple tambahan dari 1.602 triple yang ditulis.

## 5. Rule dan mesin inferensi

### Rule

Empat puluh rule disusun di [rules/tabel_rules.csv](rules/tabel_rules.csv). Setiap rule punya kondisi JIKA, kesimpulan MAKA, penjelasan, sumber, dan status sumbernya: bersumber, bersumber tangan kedua, tafsiran, atau usulan. Padanan SPARQL-nya ada di `rules/L1..L5_*.ru` dalam bentuk `INSERT { kepala } WHERE { badan }`.

| Strata | Jumlah | Peran | Contoh |
|---|---|---|---|
| L1 abstraksi | 6 | mengubah pengamatan mentah menjadi gejala atau kondisi | lesi linear coklat 2 sampai 10 mm menjadi "garis coklat sempit" |
| L2 dugaan | 11 | menduga penyakit dari gejala | bercak runcing dua ujung + pusat abu-abu menjadi dugaan blas daun |
| L3 status | 6 | menghitung keparahan, ambang kerusakan, tingkat serangan | keparahan HDB 20 persen atau lebih menjadi "mencapai ambang kerusakan" |
| L4 rekomendasi | 11 | memberi anjuran pengendalian | dugaan blas menjadi anjuran genangi sawah dan tanam varietas tahan |
| L5 alert | 6 | memberi peringatan | dugaan penyakit bakteri tanpa uji lendir menjadi "lakukan uji lendir" |

Rule juga disimpan sebagai individu `padi:Rule` di `data/rules.ttl`, lengkap dengan syarat wajib, syarat alternatif, butir yang membatalkan, dan simpulannya. Dengan begitu alur konsultasi bisa menanyakan lewat SPARQL rule mana yang paling dekat terpenuhi.

### Mesin inferensi

`engine/reasoner.py` bekerja dalam tiga tahap:

1. Memuat ontologi dan KB yang sudah diberi closure OWL RL (dihitung sekali, lalu disimpan di memori).
2. Menjalankan rule per strata, dari L1 sampai L5. Tiap strata diulang sampai tidak ada fakta baru (fixpoint), paling banyak 20 putaran.
3. Menjalankan closure OWL RL ringkas atas fakta kasus dan hasil rule.

Badan rule dijalankan sebagai SELECT, dan kepalanya diisi untuk tiap solusi. Dengan cara ini setiap triple baru dicatat bersama rule pembuatnya, premis yang cocok, dan nomor putarannya. Catatan derivasi itulah dasar semua penjelasan di antarmuka.

### Penjelasan

`app/telusur.py` mengubah catatan derivasi menjadi:

- **Rantai alasan (HOW)**: graf berjalur per strata, dari fakta lapangan lewat rule dan fakta turunan sampai kesimpulan.
- **Kartu kesimpulan**: tiap kesimpulan dengan rule yang menyimpulkannya, JIKA/MAKA, fakta yang dicocokkan, dan sumbernya.
- **Mengapa tidak (WHY NOT)**: tiap penyakit yang tidak diduga, rule dugaannya, syarat yang sudah ada, yang belum ada, dan yang membatalkan.
- **Diagnosis banding**: semua penyakit diurutkan menurut bagian syarat rule dugaan yang terpenuhi dan banyaknya gejala yang dijelaskan. Tidak ada probabilitas yang dikarang; semua angka dihitung dari `rules.ttl` dan `kb.ttl`.
- **Tingkat tindakan**: Belum, Pantau, Kendalikan, atau Segera, dari hasil rule L3, L4, dan L5.
- **Linimasa rule**: semua penembakan rule menurut strata dan putaran.

## 6. Alur konsultasi

`app/alur.py` menjalankan satu giliran dalam delapan langkah dan menyimpan bukti tiap langkah.

| Langkah | Isi |
|---|---|
| 1. Masukan | teks dan foto dari pengguna |
| 2. Parser | model bahasa (atau parser kata kunci) menyusun ABox Turtle |
| 3. Agen DB | tiap istilah dipastikan ada; ABox diperiksa pemeriksa kosakata |
| 4. Kueri | SPARQL: rule terkait, syaratnya, kandidat penyakit, keterangan tindakan |
| 5. Inferensi | reasoner menjalankan rule; tingkat tindakan, banding, dan rantai alasan disusun |
| 6. Keputusan | anjuran bila rule L4 terpicu; bila belum, satu pertanyaan berikutnya |
| 7. Jawaban | teks dari label basis pengetahuan, bukan tulisan model |
| 8. Memori | fakta, gejala yang ditolak, pertanyaan yang sudah diajukan |

Cara sistem memilih pertanyaan:

- Gejala yang menurut parser mungkin ada tetapi belum pasti ditanyakan lebih dulu. Gejala itu baru menjadi fakta setelah pengguna membenarkannya.
- Setelah itu, sistem menanyakan satu syarat yang belum diketahui dari rule yang paling dekat terpenuhi.
- Jawaban ya atau tidak dicatat langsung tanpa memanggil model, jadi giliran itu selesai sekitar satu detik.
- Satu giliran dengan parser LLM memakan sekitar 10 sampai 40 detik.

Parser memakai OpenRouter bila `OPENROUTER_API_KEY` diisi (bawaan `anthropic/claude-sonnet-5.5`, bisa diganti dengan `OPENROUTER_MODEL`). Bila hanya ada `ANTHROPIC_API_KEY`, parser memakai API Anthropic. Tanpa kunci, parser kata kunci dipakai: hanya teks, mencocokkan kata dengan label dan sinonim di basis pengetahuan.

## 7. Antarmuka

Lima halaman, berpindah lewat menu **Jelajahi** di pita atas. Gaya visualnya buku kunci determinasi lapang: satu tinta biru-hitam, stabilo kuning untuk fakta dari pengguna, dan cap serta stempel untuk keputusan. Catatan keputusan desainnya ada di [DESIGN.md](DESIGN.md).

| Halaman | Alamat | Isi |
|---|---|---|
| Konsultasi | `/` | kiri lembar konsultasi bernomor; kanan jejak bukti delapan langkah. Langkah inferensi memuat lampu tindakan, banding, dan penjelasan lengkap |
| Meja periksa kasus | `/kasus` | korsel 33 skenario uji dengan saringan penyakit dan tombol kasus acak; lembar kasus dengan stempel sesuai atau meleset; lampu tindakan; kartu banding; rantai alasan dengan slider **putar ulang penalaran**; pop-up rincian rule; mengapa-tidak; linimasa rule; ABox |
| Herbarium pengetahuan | `/kb` | angka ringkasan; saringan **tangga strata**; kartu rule yang membuka pop-up; lembar herbarium tiap penyakit; rak sumber pustaka |
| Bengkel kueri | `/sparql` | penyunting SPARQL bernomor baris; **pustaka kueri** (Ctrl+K) berisi 15 competency question dan 8 contoh tambahan; saklar untuk memuat hasil inferensi satu skenario; hasil sebagai tabel atau JSON |
| Rapor sistem | `/evaluasi` | donat kelulusan; cincin metrik; tangga cakupan strata; ablasi interaktif; matriks gelembung; ubin per skenario; awan cakupan rule |

Semua halaman bisa dipakai di ponsel. Semua teks dari server dipasang sebagai teks, bukan HTML. Gerak dimatikan bila pengguna meminta gerak dikurangi.

## 8. Evaluasi

Evaluasi menjalankan 33 skenario uji di `tests/skenario/`. Tiap skenario berisi fakta kasus, fakta yang harus muncul, fakta yang tidak boleh muncul (termasuk kasus batas angka), dan rule yang harus terpicu. Hasilnya bisa dilihat di halaman Rapor sistem.

| Ukuran | Hasil |
|---|---|
| Skenario lulus (semua harapan terpenuhi) | 33 dari 33 |
| Fakta harapan muncul | 110 dari 110 |
| Fakta terlarang tidak muncul | 51 dari 51 |
| Rule harapan terpicu | 61 dari 61 |
| Dugaan penyakit benar | 20 dari 20, dengan 0 dugaan tambahan yang salah |
| Cakupan rule | 40 dari 40 rule terpicu di setidaknya satu skenario |
| Waktu rata-rata | sekitar 0,3 detik per kasus |

### Ablasi strata

Skenario yang sama dijalankan ulang dengan sebagian strata dimatikan.

| Konfigurasi | Skenario lulus | Fakta harapan muncul | Dugaan benar |
|---|---|---|---|
| Lengkap (L1 sampai L5) | 33/33 | 110/110 | 20/20 |
| Tanpa abstraksi (L1) | 23/33 | 84/110 | 17/20 |
| Tanpa status (L3) | 26/33 | 75/110 | 20/20 |
| Tanpa alert (L5) | 24/33 | 92/110 | 20/20 |
| Hanya dugaan (L1 dan L2) | 13/33 | 38/110 | 20/20 |

Tanpa L1, tiga dugaan hilang karena gejala yang diturunkan dari ukuran lesi dan fase tanaman tidak terbentuk. Strata L3 sampai L5 tidak mengubah diagnosis, tetapi tanpa mereka status keparahan, anjuran, dan peringatan hilang.

Batas evaluasi ini: skenario disusun tim dari pustaka yang sama dengan rule, belum dari kasus lapangan, dan belum divalidasi pakar. Angkanya menunjukkan rule bekerja sesuai rancangan, bukan ketepatan diagnosis di lapangan.

## 9. Cara menjalankan, langkah demi langkah

### Jalan cepat: satu perintah

Setelah Langkah 1 sampai 4 di bawah selesai (sekali saja), semuanya cukup dinyalakan dengan:

```bash
python jalankan.py
```

Perintah ini:

1. menyalakan GraphDB lewat Docker, membuat repositori `padi`, dan memuat data (`engine/graphdb.py siapkan`);
2. menyalakan UI di http://127.0.0.1:8000 dan menunggunya siap;
3. menyalakan proksi hanya-baca GraphDB di http://127.0.0.1:7201;
4. membuka dua tunnel HTTPS trycloudflare (tanpa akun), satu untuk UI dan satu untuk GraphDB, lalu mencetak tautannya dan menyimpannya ke `TAUTAN.txt`.

Contoh keluarannya:

```
==================================================================
  Sistem pakar penyakit daun padi sudah berjalan
==================================================================
  UI lokal        : http://127.0.0.1:8000
  UI HTTPS        : https://contoh-acak-satu.trycloudflare.com
  GraphDB lokal   : http://127.0.0.1:7200  (bisa menulis)
  GraphDB HTTPS   : https://contoh-acak-dua.trycloudflare.com  (hanya-baca)
  Endpoint SPARQL : https://contoh-acak-dua.trycloudflare.com/repositories/padi
==================================================================
```

Tekan Ctrl+C untuk mematikan UI, proksi, dan tunnel. Kontainer GraphDB dibiarkan hidup; matikan dengan `python engine/graphdb.py matikan`. Log tiap proses ada di folder `log/`.

| Pilihan | Guna |
|---|---|
| `--tanpa-tunnel` | hanya lokal, tanpa tautan HTTPS |
| `--tanpa-graphdb` | UI saja; engine tetap jalan dengan berkas TTL |
| `--port 8080` | ganti port UI |

Catatan:

- **Kenapa GraphDB dibuka lewat proksi.** GraphDB Free berjalan tanpa kata sandi. Bila port 7200 dibuka langsung, siapa pun yang memegang tautan bisa menghapus repositori. Tunnel GraphDB karena itu diarahkan ke `engine/proksi_graphdb.py`, yang meneruskan Workbench, bacaan REST, dan kueri SELECT/ASK, lalu menolak PUT, DELETE, PATCH, SPARQL update, dan kueri `SERVICE`. GraphDB lokal di port 7200 tetap bisa menulis.
- **Menu yang bisa dan tidak bisa dipakai di tautan publik GraphDB.** Menu Explore (Graphs overview, Class hierarchy, Class relationships, Visual graph) dan SPARQL bisa dipakai. Menu Import, Setup (Repositories, Autocomplete, Namespaces, dan lainnya), serta tombol simpan memunculkan pesan "no permission", karena semuanya mengubah data atau konfigurasi. Autocomplete sudah dinyalakan otomatis oleh `graphdb.py siapkan`, jadi editor SPARQL tetap menyarankan nama istilah. Untuk mengubah konfigurasi, pakai http://127.0.0.1:7200 di komputer server.
- **Docker atau cloudflared belum ada.** Perintah ini tidak gagal. Bila Docker belum ada atau belum berjalan, langkah GraphDB dilewati dengan peringatan. Bila cloudflared belum ada, tunnel dilewati.
- **Tautan berganti.** Tautan trycloudflare berganti setiap kali perintah dijalankan ulang dan tidak dijamin selalu hidup. Siapa pun yang memegang tautan UI bisa memakai parser LLM dan menghabiskan saldo API, jadi matikan setelah selesai.
- **Tautan belum bisa dibuka.** Tautan baru biasanya bisa dibuka dalam satu menit. Bila jaringan kampus atau kantor memblokir DNS biasa, tautan mungkin tidak terbuka dari komputer itu tetapi tetap terbuka dari jaringan lain, misalnya data seluler ponsel.

### Langkah 1. Siapkan prasyarat

- Python 3.11 atau lebih baru
- Git
- Docker Desktop, untuk GraphDB (opsional bila hanya butuh UI). Windows: https://docs.docker.com/desktop/setup/install/windows-install/
- cloudflared, untuk tautan HTTPS (opsional bila hanya lokal). Windows: `winget install --id Cloudflare.cloudflared`; macOS: `brew install cloudflared`
- Kunci API OpenRouter atau Anthropic, untuk parser LLM yang bisa membaca foto (opsional)

### Langkah 2. Ambil kode

```bash
git clone https://github.com/adityanrrhmn/sistem-pakar-lanjut.git
```
```bash
cd sistem-pakar-lanjut
```

### Langkah 3. Buat lingkungan Python dan pasang dependency

Windows:

```bash
python -m venv .venv
```
```bash
.venv\Scripts\activate
```
```bash
pip install -r requirements.txt
```

macOS atau Linux: sama, tetapi aktifkan dengan `source .venv/bin/activate`.

### Langkah 4. Isi kunci API (opsional)

Salin `.env.example` menjadi `.env`, lalu isi salah satu:

```
OPENROUTER_API_KEY=sk-or-...
ANTHROPIC_API_KEY=sk-ant-...
```

`.env` tidak ikut Git. Tanpa kunci, aplikasi tetap jalan dengan parser kata kunci (hanya teks).

### Langkah 5. Bangun basis pengetahuan (bila CSV atau rule diubah)

`data/kb.ttl` dan `data/rules.ttl` sudah ada di repo. Bangun ulang hanya bila CSV atau berkas rule diubah:

```bash
python data/bangun_kb.py
```
```bash
python data/bangun_rules.py
```

### Langkah 6. Coba engine dari terminal

```bash
python engine/reasoner.py data/cases/contoh_hdb.ttl
```

Keluarannya berupa dugaan, status, rekomendasi, alert, dan pohon alasan untuk contoh kasus hawar daun bakteri.

### Langkah 7. Jalankan server

```bash
python app/server.py
```

Buka http://127.0.0.1:8000 di browser. Halaman lain ada di `/kasus`, `/kb`, `/sparql`, dan `/evaluasi`. Dokumentasi API interaktif ada di `/docs`. Halaman Rapor sistem dihitung sekali saat server menyala, sekitar setengah menit.

### Langkah 8. Jalankan tes

```bash
pytest
```

Hasil yang diharapkan: semua lulus. Tes GraphDB dan tes yang memanggil model sungguhan dilewati otomatis bila GraphDB mati atau `PADI_UJI_LLM` tidak diisi.

### Langkah 9 (opsional). Jalankan GraphDB

Engine tidak butuh GraphDB; GraphDB dipakai untuk menyimpan dan menanyai graf dari luar. Syaratnya Docker Desktop sedang berjalan.

```bash
python engine/graphdb.py siapkan
```

Perintah ini menyalakan kontainer GraphDB 10.8 (edisi Free), membuat repositori `padi` dengan ruleset OWL 2 RL, memuat tiga berkas TTL ke tiga named graph, lalu menguji lima kueri. Endpoint SPARQL: `http://127.0.0.1:7200/repositories/padi`. Perintah lain: `python engine/graphdb.py status` dan `python engine/graphdb.py matikan`. Bila GraphDB hidup, agen basis data otomatis membaca dari sana.

### Langkah 10 (opsional). Buka dari perangkat lain tanpa jalankan.py

`python jalankan.py` sudah membuka tunnel. Bila server dinyalakan sendiri dengan `python app/server.py`, jalankan di terminal kedua:

```bash
ngrok http 8000
```

Tautan https sementara muncul di baris Forwarding. Siapa pun yang memegang tautan bisa memakai aplikasi dan menghabiskan saldo API, jadi matikan ngrok setelah selesai. Alternatif tanpa akun:

```bash
cloudflared tunnel --config kosong.yml --url http://127.0.0.1:8000 --protocol http2
```

`kosong.yml` adalah berkas kosong mana pun; tanpa `--config`, aturan di `~/.cloudflared/config.yml` bisa membuat tautan menjawab 404.

### Perintah agen basis data

Tanpa LLM:

```bash
python app/agen_db.py skema
```
```bash
python app/agen_db.py cari "belah ketupat"
```
```bash
python app/agen_db.py periksa data/cases/contoh_hdb.ttl
```
```bash
python app/agen_db.py kueri queries/cq01_penyakit_per_golongan.rq
```

Dengan `ANTHROPIC_API_KEY`: `python app/agen_db.py tanya "..."` dan `python app/agen_db.py tinjau kasus.ttl`. Agen hanya membaca; kueri selain SELECT dan ASK ditolak.

## 10. API

| Endpoint | Guna |
|---|---|
| `GET /api/status` | keadaan basis data, mode parser, jumlah rule |
| `POST /api/sesi` | buat sesi konsultasi baru |
| `POST /api/sesi/{id}/pesan` | kirim teks dan/atau gambar; menjalankan satu giliran dan mengembalikan jejak delapan langkahnya |
| `GET /api/sesi/{id}` | seluruh sesi: semua giliran dan isi memori |
| `GET /api/sesi/{id}/gambar/{nama}` | gambar yang diunggah |
| `GET /api/kb` | rule, penyakit, sumber, dan ringkasan ukuran graf |
| `GET /api/kasus` | daftar skenario uji |
| `GET /api/kasus/{id}` | analisis lengkap satu skenario: cek harapan, tingkat tindakan, graf alasan, kartu, banding, mengapa-tidak, jejak, ABox |
| `GET /api/evaluasi` | metrik, cakupan rule, matriks dugaan, ablasi |
| `GET /api/sparql/contoh` | contoh kueri |
| `POST /api/sparql` | jalankan SELECT atau ASK, opsional dengan satu skenario dimuat |

Server hanya mendengarkan di `127.0.0.1`. Port bisa diganti lewat variabel `PORT`. Sesi dan gambar disimpan di `data/sesi/` (tidak ikut Git).

## 11. Struktur repo

| Folder | Isi |
|---|---|
| `01_Soal/` | teks soal project akhir |
| `02_Perencanaan/` | rencana pembagian tugas kelompok (Knowledge Engineer, Ontology & KG Engineer, Reasoning & Application Engineer) |
| `docs/` | ringkasan pengetahuan penyakit daun padi dan competency questions |
| `ontology/` | `padi.ttl`: TBox |
| `data/kb/` | CSV basis pengetahuan; `data/kb.ttl` dibangun dari sini |
| `data/rules.ttl` | 40 rule sebagai individu `padi:Rule` |
| `data/cases/` | contoh ABox kasus |
| `data/sumber/` | salinan lokal semua pustaka, data terstruktur, statistik Kementan, dan pengunduh dataset gambar |
| `rules/` | tabel rule, kosakata, dan padanan SPARQL per strata |
| `engine/` | pemeriksa ABox, reasoner, penghubung GraphDB |
| `app/` | agen basis data, alur konsultasi, penjelasan, server, antarmuka web |
| `queries/` | kueri SPARQL untuk 15 competency questions |
| `tests/` | tes dan 33 skenario uji |
| `rice-expert-system/` | purwarupa antarmuka Streamlit terpisah dengan data contoh (mode simulasi) |
| `jalankan.py` | peluncur satu perintah |

## 12. Pengujian

| Berkas | Yang diuji |
|---|---|
| `test_ontologi.py` | ontologi bisa dimuat dan konsisten |
| `test_rules_vs_kb.py` | setiap istilah di rule ada di basis pengetahuan |
| `test_engine.py` | reasoner, fixpoint, closure ringkas setara closure penuh, pohon alasan |
| `test_skenario.py` | 33 skenario uji, dan setiap rule terpicu di setidaknya satu skenario |
| `test_cq.py` | 15 competency question menghasilkan jawaban |
| `test_agen_db.py` | agen basis data, termasuk penolakan kueri yang mengubah data |
| `test_alur.py` | alur konsultasi delapan langkah |
| `test_graphdb.py` | GraphDB (dilewati bila kontainer mati) |
| `test_proksi.py` | proksi GraphDB meneruskan bacaan dan menahan setiap perubahan sebelum sampai ke GraphDB |

## 13. Batasan

- Rule belum divalidasi pakar. Status sumber tiap rule (bersumber, tafsiran, usulan) ditampilkan supaya jelas mana yang langsung dari pustaka.
- Skenario uji disusun tim, belum dari kasus lapangan.
- Validasi SHACL belum dibuat; pemeriksaan masukan dilakukan pemeriksa kosakata di `engine/cek_abox.py`.
- Diagnosis banding tidak memakai probabilitas, karena tidak ada data kasus lapangan untuk menaksirnya.
- Parser LLM butuh kunci API berbayar; tanpa kunci, foto tidak bisa dibaca.

## 14. Sumber

Kode sumber dan pemakaiannya bisa dilihat di halaman Herbarium pengetahuan, bagian Sumber pustaka. Daftar lengkapnya ada di Bagian 2 [docs/pengetahuan_penyakit_daun_padi.md](docs/pengetahuan_penyakit_daun_padi.md), dan salinan lokalnya di `data/sumber/`.

- IRRI Rice Knowledge Bank, lembar fakta penyakit (`[I-BL]`, `[I-BS]`, `[I-NBS]`, `[I-LS]`, `[I-HDB]`, `[I-BLS]`, `[I-RS]`, `[I-TG]`, `[I-GS]`, `[I-RSV]`)
- IRRI. Standard Evaluation System for Rice (`[SES]`)
- Yanoria dkk. 2025. Manual on Biotic Stress Resistance Evaluation. IRRI (`[M25]`)
- Aditya dkk. 2015. Ketahanan Lapangan Lima Genotipe Padi terhadap Penyakit Hawar Daun Bakteri. J Fitopatol Indones 11(5) (`[A15]`)
- Sudir dan Suparyono. 1996. Keparahan Penyakit Hawar Daun Jingga. J Perlindungan Tanaman Indonesia 2(1) (`[S96]`)
- Praptana dkk. 2009. Deteksi Keragaman Virus Tungro. J Perlindungan Tanaman Indonesia 15(1) (`[P09]`)
- Balai Besar PPMBTPH Kementan. Laporan Tahunan 2021 (`[B21]`)
