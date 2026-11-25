# Competency questions

Lima belas pertanyaan yang harus bisa dijawab knowledge graph. Semuanya sudah terjawab, dengan kueri di `queries/` yang diuji otomatis (`tests/test_cq.py`) terhadap graf hasil engine.

## Sudah terjawab

| No | Pertanyaan | Istilah yang dipakai | Kueri |
|---|---|---|---|
| CQ01 | Penyakit apa saja yang termasuk penyakit jamur, bakteri, atau virus? | `PenyakitJamur`, `PenyakitBakteri`, `PenyakitVirus` | `cq01_penyakit_per_golongan.rq` |
| CQ02 | Patogen apa yang menyebabkan tiap penyakit, dan apa nama ilmiahnya? | `disebabkanOleh`, `namaIlmiah` | `cq02_patogen_penyebab.rq` |
| CQ03 | Penyakit apa saja yang disebabkan patogen golongan bakteri? | `golonganPatogen`, `menyebabkan` | `cq03_penyakit_per_golongan_patogen.rq` |
| CQ04 | Apa padanan AGROVOC atau Wikidata untuk tiap penyakit dan patogen? | `skos:exactMatch`, `skos:closeMatch` | `cq04_padanan_luar.rq` |
| CQ05 | Gejala apa saja yang dikenal sistem, dan termasuk kelas gejala apa? | `GejalaDaun`, `GejalaTanaman`, `TandaPatogen` | `cq05_gejala_per_kelas.rq` |
| CQ06 | Properti apa yang boleh diisi dari kasus pengguna, untuk kelas apa, dan nilainya harus berupa apa? | `asalFakta`, `rdfs:domain`, `rdfs:range` | `cq06_properti_masukan.rq` |
| CQ07 | Pada tiap pengamatan, penyakit apa yang diduga dan patogen apa yang diduga menginfeksi? | `didugaTerserang`, `didugaTerinfeksi` | `cq07_dugaan_dan_patogen.rq` |
| CQ08 | Gejala apa yang ditimbulkan tiap penyakit? | `menimbulkanGejala` | `cq08_gejala_per_penyakit.rq` |
| CQ09 | Pasangan penyakit mana yang menimbulkan gejala yang sama, sehingga perlu dibedakan? | `gejalaDari` | `cq09_penyakit_bergejala_sama.rq` |
| CQ10 | Tindakan apa yang mengendalikan tiap penyakit, dan mana yang tindakan kimia? | `mengendalikan`, `TindakanKimia` | `cq10_tindakan_per_penyakit.rq` |
| CQ11 | Faktor lingkungan atau budi daya apa yang memicu tiap penyakit? | `dipicuOleh`, `FaktorPemicu` | `cq11_faktor_pemicu.rq` |
| CQ12 | Varietas apa yang tercatat tahan terhadap tiap penyakit, dan dengan catatan apa? | `tahanTerhadap` | `cq12_varietas_tahan.rq` |

Catatan:

- CQ03, CQ07, dan CQ09 butuh closure OWL RL. CQ03 dan CQ09 memakai properti kebalikan (`menyebabkan`, `gejalaDari`); CQ07 memakai property chain `didugaTerserang` lalu `disebabkanOleh`.
- CQ07 memakai dugaan hasil rule L2; patogennya diturunkan closure OWL lewat property chain.
- CQ06 adalah pertanyaan yang dijawab agen DB sebelum ABox dari LLM diterima.
- CQ09 menemukan pasangan yang memang disebut sumber sering tertukar: blas dengan bercak coklat, hawar daun bakteri dengan leaf scald, dan tungro dengan kerdil rumput.
- CQ12 hanya punya data untuk hawar daun bakteri dan tungro, dari pustaka 2003–2015. Daftar varietas terbaru perlu ditanyakan ke pakar.

## Terjawab setelah engine berjalan

Tiga pertanyaan ini memakai fakta yang dihasilkan rules, jadi hanya bisa dijawab pada graf hasil inferensi.

| No | Pertanyaan | Properti hasil rule | Kueri |
|---|---|---|---|
| CQ13 | Pengamatan mana yang mencapai ambang kerusakan, berapa keparahannya, dan berapa perkiraan tambahan kehilangan hasilnya? | `status`, `keparahanHDB`, `tambahanKehilanganHasilMin`, `tambahanKehilanganHasilMax` | `cq13_ambang_kerusakan.rq` |
| CQ14 | Tindakan apa yang direkomendasikan untuk tiap pengamatan, dan mana yang tindakan kimia? | `punyaRekomendasi` | `cq14_rekomendasi.rq` |
| CQ15 | Alert apa yang muncul untuk tiap pengamatan? | `punyaAlert`, `jenisAlert` | `cq15_alert.rq` |
