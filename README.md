# Sistem Pakar Lanjut: Project Akhir Kelompok

Repo kelompok untuk project akhir mata kuliah Sistem Pakar Lanjut. Sistem yang dibangun adalah sistem pakar berbasis knowledge graph (RDF/OWL), rules IF-THEN dari pakar, dan reasoning yang bisa menjelaskan alasan di balik setiap kesimpulannya.

## Status

Domain yang diusulkan adalah diagnosis hama dan penyakit padi beserta rekomendasi pengendaliannya, tapi belum diputuskan kelompok. Pekerjaan sejauh ini dipersempit ke penyakit daun padi.

Yang sudah ada: ringkasan pengetahuan, tabel rules v1 beserta padanan SPARQL-nya, TBox v0, basis pengetahuan, pemeriksa ABox, engine inferensi dengan pohon alasan, 33 skenario uji, dan kueri untuk semua 15 competency questions. Agen basis data, alur konsultasi per giliran, dan API-nya juga sudah ada. Yang belum ada: antarmuka web (menunggu desain di Figma), validasi pakar, SHACL, dan penjelasan WHY NOT. Parser LLM sudah ditulis tetapi belum pernah dijalankan terhadap model sungguhan.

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
| `app/` | `agen_db.py` (agen basis data), `alur.py` (alur konsultasi per giliran dengan jejak tiap langkah), `server.py` (API) |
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

| Endpoint | Guna |
|---|---|
| `GET /api/status` | keadaan basis data, mode parser, jumlah rule |
| `POST /api/sesi` | buat sesi baru |
| `POST /api/sesi/{id}/pesan` | kirim teks dan/atau gambar; menjalankan satu giliran dan mengembalikan jejak lengkapnya |
| `GET /api/sesi/{id}` | seluruh sesi: semua giliran dan isi memori |
| `GET /api/sesi/{id}/gambar/{nama}` | gambar yang diunggah |

- Bila rule rekomendasi terpicu, jawabannya berupa anjuran. Bila belum, sistem memilih rule yang paling dekat terpenuhi dan menanyakan satu syaratnya yang belum diketahui.
- Rule dan syaratnya diambil lewat SPARQL dari basis data (`data/rules.ttl`), jadi pertanyaan lanjutan berasal dari rule, bukan dari model.
- Ada dua parser. Dengan `ANTHROPIC_API_KEY` di `.env`, parser LLM membaca teks dan gambar dan memastikan tiap istilah ke agen DB. Tanpa kunci, parser kata kunci dipakai: hanya teks, mencocokkan kata dengan label dan sinonim di basis data.
- Sesi dan gambar unggahan disimpan di `data/sesi/` (tidak ikut Git). Server hanya mendengarkan di komputer ini.

Rencana pembagian tugas membagi pekerjaan ke tiga peran: Knowledge Engineer, Ontology & KG Engineer, dan Reasoning & Application Engineer. Dokumen itu juga memuat usulan arsitektur, format tabel rules, format skenario uji, struktur repo, dan jadwal empat minggu.

## Rencana stack

- Python dengan RDFLib dan owlrl
- SPARQL 1.1, rules ditulis sebagai `INSERT ... WHERE` dan dijalankan sampai fixpoint
- pySHACL untuk validasi input
- Protégé untuk menyusun ontologi
- Streamlit untuk antarmuka

## Yang dikumpulkan

- Laporan (PDF)
- Presentasi (PPT)
- Repo ini, dengan README berisi cara menjalankan sistem
