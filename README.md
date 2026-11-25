# Sistem Pakar Lanjut: Project Akhir Kelompok

Repo kelompok untuk project akhir mata kuliah Sistem Pakar Lanjut. Sistem yang dibangun adalah sistem pakar berbasis knowledge graph (RDF/OWL), rules IF-THEN dari pakar, dan reasoning yang bisa menjelaskan alasan di balik setiap kesimpulannya.

## Status

Masih tahap perencanaan. Domain yang diusulkan adalah diagnosis hama dan penyakit padi beserta rekomendasi pengendaliannya, tapi belum diputuskan kelompok. Kode belum ada. Cara menjalankan sistem akan ditulis di sini begitu engine-nya jalan.

## Isi saat ini

| Folder | Isi |
|---|---|
| `01_Soal/` | teks soal project akhir |
| `02_Perencanaan/` | rencana pembagian tugas kelompok (docx dan pdf) beserta gambarnya |
| `docs/` | ringkasan pengetahuan penyakit daun padi, bahan untuk tabel rules |
| `rules/` | tabel rules v1 (40 rules, L1 sampai L5) dan kosakatanya; belum divalidasi pakar |
| `data/sumber/` | sumber mentah: literatur, data terstruktur, statistik Kementan, dataset gambar (lihat README di dalamnya) |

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
