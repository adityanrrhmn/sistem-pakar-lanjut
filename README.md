# Sistem Pakar Lanjut: Project Akhir Kelompok

Repo kelompok untuk project akhir mata kuliah Sistem Pakar Lanjut. Sistem yang dibangun adalah sistem pakar berbasis knowledge graph (RDF/OWL), rules IF-THEN dari pakar, dan reasoning yang bisa menjelaskan alasan di balik setiap kesimpulannya.

## Status

Domain yang diusulkan adalah diagnosis hama dan penyakit padi beserta rekomendasi pengendaliannya, tapi belum diputuskan kelompok. Pekerjaan sejauh ini dipersempit ke penyakit daun padi.

Yang sudah ada: ringkasan pengetahuan, tabel rules v1 beserta padanan SPARQL-nya, TBox v0, basis pengetahuan, pemeriksa ABox, engine inferensi dengan pohon alasan, 33 skenario uji, dan kueri untuk semua 15 competency questions. Agen basis data, alur konsultasi per giliran, API-nya, dan antarmuka web juga sudah ada. Parser LLM berjalan lewat OpenRouter dan sudah diuji terhadap model sungguhan dengan teks dan gambar. Yang belum ada: validasi pakar, SHACL, dan penjelasan WHY NOT.

## Isi saat ini

| Folder | Isi |
|---|---|
| `01_Soal/` | teks soal project akhir |
| `02_Perencanaan/` | rencana pembagian tugas kelompok (docx dan pdf) beserta gambarnya |
| `docs/` | ringkasan pengetahuan penyakit daun padi dan competency questions |
| `rules/` | tabel rules v1 (40 rules, L1 sampai L5), kosakatanya, dan padanan SPARQL per strata (`L1..L5_*.ru`); belum divalidasi pakar |
| `ontology/` | `padi.ttl`: TBox v0 (kelas, properti, himpunan nilai tertutup) |
| `data/kb/` | CSV penyakit, patogen, gejala, tindakan, faktor pemicu, varietas, dan relasinya; `data/kb.ttl` dibangun dari sini |
| `data/rules.ttl` | 40 rule sebagai individu `padi:Rule` yang bisa ditanyakan lewat SPARQL; dibangun `data/bangun_rules.py` |
| `data/cases/` | contoh ABox kasus |
| `engine/` | `cek_abox.py` (pemeriksa ABox, alat untuk agen DB), `reasoner.py` (closure OWL RL, rules sampai fixpoint, pohon alasan), `graphdb.py` (penghubung ke GraphDB) |
| `app/` | `agen_db.py` (agen basis data), `alur.py` (alur konsultasi per giliran dengan jejak tiap langkah), `server.py` (API dan penyaji antarmuka), `web/` (antarmuka: HTML, CSS, dan JavaScript polos) |
| `queries/` | kueri SPARQL untuk 15 competency questions |
| `tests/` | tes ontologi, pemeriksa ABox, engine, kueri, agen basis data, GraphDB, dan 33 skenario uji di `tests/skenario/` |
| `data/sumber/` | sumber mentah: literatur, data terstruktur, statistik Kementan, dataset gambar (lihat README di dalamnya) |

## Menjalankan yang sudah ada

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

    python data/bangun_kb.py                             # bangun data/kb.ttl dari CSV
    python data/bangun_rules.py                          # bangun data/rules.ttl dari tabel rules dan rules/L*.ru
    python engine/cek_abox.py data/cases/contoh_hdb.ttl  # periksa satu ABox kasus
    python engine/cek_abox.py --katalog                  # kosakata yang boleh dipakai LLM
    python engine/reasoner.py data/cases/contoh_hdb.ttl  # inferensi dan pohon alasan
    pytest                                               # semua tes, sekitar dua menit

## GraphDB

Engine di atas berjalan dengan RDFLib dan tidak butuh GraphDB. GraphDB dipakai sebagai tempat menyimpan dan menanyai knowledge graph dari luar, misalnya oleh agen DB.

GraphDB berjalan sebagai kontainer Docker yang didefinisikan di `docker-compose.yml`. Datanya tinggal di `graphdb/home/` di dalam folder proyek (tidak ikut Git). Syaratnya hanya Docker Desktop sedang berjalan.

    python engine/graphdb.py siapkan    # nyalakan, buat repositori, muat data, uji
    python engine/graphdb.py status
    python engine/graphdb.py matikan

- `siapkan` membuat repositori `padi` dengan ruleset OWL 2 RL, memuat `ontology/padi.ttl`, `data/kb.ttl`, dan `data/rules.ttl` ke tiga named graph, lalu menguji lima kueri (dua fakta eksplisit, tiga hasil inferensi). Aman diulang setiap kali TTL berubah.
- Endpoint SPARQL: `http://127.0.0.1:7200/repositories/padi`. Workbench: `http://127.0.0.1:7200`.
- Port 7200 hanya dibuka untuk komputer ini.
- Pemeriksa ABox membaca kosakata dari berkas TTL. Dengan `PADI_KOSAKATA=graphdb` ia membacanya dari GraphDB; tes memastikan keduanya identik.
- Tes GraphDB di `tests/test_graphdb.py` dilewati otomatis bila kontainer tidak berjalan.
- Image yang dipakai GraphDB 10.8, yang berjalan sebagai edisi Free tanpa berkas lisensi. GraphDB 11 mewajibkan lisensi.

## Agen basis data

`app/agen_db.py` adalah komponen yang ditanya "kelas atau properti ini ada atau tidak". Ia membaca skema dari GraphDB bila kontainernya hidup, kalau tidak dari berkas TTL.

Bagian yang tidak butuh LLM:

    python app/agen_db.py skema                              # semua kelas dan properti
    python app/agen_db.py rincian padi:mencatatGejala        # satu istilah
    python app/agen_db.py cari "belah ketupat"               # istilah terdekat
    python app/agen_db.py individu padi:FasePertumbuhan      # individu sebuah kelas
    python app/agen_db.py periksa data/cases/contoh_hdb.ttl  # periksa ABox kasus
    python app/agen_db.py kueri queries/cq01_penyakit_per_golongan.rq

Bagian percakapan memakai Claude (`claude-opus-5-5`) dan butuh kunci API. Salin `.env.example` menjadi `.env` lalu isi `ANTHROPIC_API_KEY`:

    python app/agen_db.py tanya "Properti apa yang boleh diisi untuk Pengamatan?"
    python app/agen_db.py tinjau kasus.ttl

- `tinjau` adalah langkah serah terima dari parser LLM: ABox diperiksa secara deterministik, lalu model menjelaskan temuannya dan mengusulkan perbaikan. Usulan itu diperiksa ulang secara deterministik sebelum dikembalikan.
- Model tidak pernah memutuskan ada-tidaknya istilah. Keputusan itu selalu datang dari pemeriksa.
- Agen hanya membaca: kueri selain SELECT dan ASK ditolak.
- Agen yang sama tersedia sebagai subagen Claude Code di `.claude/agents/agen-db.md`, yang memakai perintah tanpa-LLM di atas.

## Alur konsultasi dan API

`app/alur.py` menjalankan satu giliran dalam delapan langkah dan menyimpan bukti tiap langkah: masukan, parser, komunikasi dengan agen DB, kueri SPARQL beserta keluarannya, inferensi, keputusan, jawaban, dan memori sesi.

    python app/server.py        # http://127.0.0.1:8000, dokumentasi interaktif di /docs

Buka `http://127.0.0.1:8000` di browser. Kiri adalah lembar konsultasi: tulis gejala atau lampirkan foto daun. Kanan adalah jejak bukti giliran yang dipilih, delapan langkah beserta buktinya. Di ponsel keduanya menjadi dua tampilan yang bisa dialihkan.

Untuk membukanya dari perangkat lain, jalankan ngrok di terminal kedua selagi server hidup:

    ngrok http 8000             # tautan https sementara muncul di baris Forwarding

- Tautan berubah setiap kali ngrok dijalankan ulang. Siapa pun yang memegang tautan bisa memakai aplikasi dan menghabiskan saldo OpenRouter, jadi bagikan seperlunya dan matikan ngrok setelah selesai.
- Akun ngrok gratis menolak agen yang terlalu lama (`ERR_NGROK_121`). Perbarui dengan `ngrok update` dari terminal administrator.

Alternatif tanpa akun adalah trycloudflare:

    cloudflared tunnel --config kosong.yml --url http://127.0.0.1:8000 --protocol http2

- `kosong.yml` adalah berkas kosong mana pun. Tanpa `--config`, cloudflared membaca `~/.cloudflared/config.yml` bila ada, dan aturan ingress di dalamnya membuat tautan menjawab 404.
- `--protocol http2` dipakai karena sambungan QUIC bawaannya bisa putus-putus di sebagian jaringan.
- Tautan bergantung pada internet komputer server. Bila internetnya putus sebentar, tautan menjawab galat 530 lalu pulih sendiri; antarmuka mengirim ulang giliran itu sampai tiga kali. Bila putusnya lama, tunnel perlu dijalankan ulang dan alamatnya berganti.

| Endpoint | Guna |
|---|---|
| `GET /` | antarmuka web (berkasnya di `app/web/`, disajikan di `/web/`) |
| `GET /api/status` | keadaan basis data, mode parser, jumlah rule |
| `POST /api/sesi` | buat sesi baru |
| `POST /api/sesi/{id}/pesan` | kirim teks dan/atau gambar; menjalankan satu giliran dan mengembalikan jejak lengkapnya |
| `GET /api/sesi/{id}` | seluruh sesi: semua giliran dan isi memori |
| `GET /api/sesi/{id}/gambar/{nama}` | gambar yang diunggah |

- Bila rule rekomendasi terpicu, jawabannya berupa anjuran. Bila belum, sistem menanyakan satu hal per giliran, dan pertanyaan pembuka hanya diajukan sekali.
- Urutan pertanyaan: lebih dulu gejala yang menurut parser mungkin ada tetapi belum pasti (paling banyak tiga per giliran), lalu satu syarat yang belum diketahui dari rule yang paling dekat terpenuhi. Rule dan syaratnya diambil lewat SPARQL dari basis data (`data/rules.ttl`).
- Teks pertanyaan selalu disusun dari label di basis data, bukan ditulis model. Gejala yang ditandai parser baru menjadi fakta setelah pengguna membenarkannya.
- Jawaban ya atau tidak atas pertanyaan sistem dicatat langsung tanpa memanggil model, jadi giliran itu selesai sekitar satu detik.
- Parser LLM menerima ingatan sesi pada tiap giliran: seluruh percakapan sebelumnya, fakta yang sudah tersimpan, dan dua foto terakhir dari giliran sebelumnya. Jumlahnya tercatat di langkah parser.
- Catatan parser hanya tampil di jejak bukti (langkah parser), tidak di jawaban ke pengguna.
- Parser LLM membaca teks dan gambar dan memastikan tiap istilah ke agen DB. Dengan `OPENROUTER_API_KEY` di `.env` ia memanggil model lewat OpenRouter (bawaan `anthropic/claude-sonnet-5.5`, bisa diganti dengan `OPENROUTER_MODEL`). Bila hanya ada `ANTHROPIC_API_KEY`, ia memakai API Anthropic. Tanpa kunci, parser kata kunci dipakai: hanya teks, mencocokkan kata dengan label dan sinonim di basis data.
- Model bahasa hanya menyusun fakta pengamatan. Dugaan, anjuran, dan teks jawaban disusun dari hasil rule dan keluaran kueri.
- Satu giliran dengan parser LLM memakan sekitar 10 sampai 40 detik dan 7 sampai 20 ribu token masukan.
- Antarmuka mengecilkan foto ke sisi terpanjang 1568 piksel sebelum mengunggahnya, jadi foto kamera ponsel yang besar tetap bisa dikirim.
- Tiap kiriman membawa `kunci`. Kiriman ulang dengan kunci yang sama mengembalikan giliran yang sudah ada dan tidak menjalankannya lagi.
- Sesi dan gambar unggahan disimpan di `data/sesi/` (tidak ikut Git). Server hanya mendengarkan di komputer ini; ngrok menyambung ke alamat itu.

Rencana pembagian tugas membagi pekerjaan ke tiga peran: Knowledge Engineer, Ontology & KG Engineer, dan Reasoning & Application Engineer. Dokumen itu juga memuat usulan arsitektur, format tabel rules, format skenario uji, struktur repo, dan jadwal empat minggu.

## Rencana stack

- Python dengan RDFLib dan owlrl
- SPARQL 1.1, rules ditulis sebagai `INSERT ... WHERE` dan dijalankan sampai fixpoint
- pySHACL untuk validasi input
- Protégé untuk menyusun ontologi
- FastAPI dengan HTML, CSS, dan JavaScript polos untuk antarmuka; OpenRouter untuk parser LLM

## Yang dikumpulkan

- Laporan (PDF)
- Presentasi (PPT)
- Repo ini, dengan README berisi cara menjalankan sistem
