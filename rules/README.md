# Tabel rules v1: penyakit daun padi

40 rules di [tabel_rules.csv](tabel_rules.csv), diturunkan dari [docs/pengetahuan_penyakit_daun_padi.md](../docs/pengetahuan_penyakit_daun_padi.md). Istilah yang dipakai rules didefinisikan di [kosakata.csv](kosakata.csv). Belum divalidasi pakar.

## Sebaran

| Strata | Jumlah | Isi |
|---|---|---|
| L1 Abstraksi | 6 | Rata-rata luas daun sakit, pengenalan garis coklat sempit dari ukuran lesi, kresek, indikasi bakteri dari uji lendir, kondisi lingkungan yang mendukung HDB dan bercak coklat |
| L2 Dugaan penyakit | 11 | Satu rule per jalur diagnosis untuk 10 penyakit (HDB punya dua jalur: hawar dan kresek) |
| L3 Status | 6 | Skor dan keparahan HDB, ambang kerusakan HDB dan tambahan kehilangan hasil, reaksi varietas, risiko berkembang cepat, serangan berat |
| L4 Rekomendasi | 11 | Varietas tahan, pupuk N, sanitasi, drainase, tindakan khusus per penyakit, tiga anjuran kimia bersyarat |
| L5 Alert | 6 | Perlu uji laboratorium, konfirmasi serologi, uji lendir, ketahanan varietas diduga patah, cek izin bahan aktif, risiko kematian tanaman |

## Kolom

| Kolom | Isi |
|---|---|
| `id`, `strata` | Format `R-L<strata>-<nomor>` sesuai rencana tugas |
| `lingkup` | `inti` (jamur dan bakteri), `virus`, atau `semua` (rule generik yang berlaku untuk keduanya) |
| `jika`, `maka` | Kondisi dan kesimpulan dalam istilah ontologi, siap diterjemahkan ke SPARQL |
| `penjelasan` | Bunyi rule dalam kalimat biasa. Kolom inilah yang ditunjukkan ke pakar |
| `sumber` | Kode sumber dan lokasinya. Arti kodenya ada di Bagian 2 dokumen pengetahuan |
| `status_sumber` | Lihat tabel di bawah |
| `mekanisme_sparql` | Teknik SPARQL atau OWL yang dibutuhkan, untuk Peran 3 |
| `catatan` | Tafsiran, ketergantungan antar-rule, dan hal yang perlu ditanyakan |
| `contoh_kasus` | Satu kasus yang memicu rule, sebagian dengan kasus batas |
| `catatan_pakar` | Kosong; diisi saat validasi (setuju, ragu, perlu revisi) |

### Status sumber

| Nilai | Jumlah | Arti |
|---|---|---|
| `bersumber` | 34 | Kondisi dan kesimpulan ada di sumber yang terbaca |
| `bersumber (tangan kedua)` | 1 | Angkanya dikutip sumber yang terbaca dari sumber lain yang belum terbaca (R-L3-03) |
| `tafsiran` | 3 | Faktanya bersumber, tetapi perumusan rule-nya tafsiran kami (R-L1-01, R-L3-05, R-L5-04) |
| `usulan` | 2 | Tidak ada sumbernya; menunggu keputusan pakar (R-L3-06, R-L5-05) |

## Cara membaca `jika` dan `maka`

- `?o` adalah satu `Pengamatan`. Variabel lain: `?s` rumpun sampel, `?l` lesi, `?p` penyakit, `?v` varietas, `?t` tindakan, `?a` alert.
- Titik koma memisahkan pola dan berarti DAN.
- `ATAU` di dalam kurung berarti salah satu cabang cukup (UNION).
- `TIDAK ADA { … }` berarti pola itu tidak boleh ada (NOT EXISTS).
- `FILTER(…)` membandingkan angka atau memeriksa keanggotaan daftar.
- `?p a PenyakitVirus` memeriksa kelas, jadi bergantung pada hierarki di ontologi.
- Semua nama lain adalah istilah di `kosakata.csv`, dengan prefix `padi:` saat ditulis di Turtle atau SPARQL.

## Yang dibutuhkan dari ontologi dan basis pengetahuan

- Hierarki `PenyakitBakteri`, `PenyakitVirus`, dan `TindakanKimia` (dipakai R-L4-08, R-L5-03, R-L5-05).
- Fakta `Varietas tahanTerhadap Penyakit` (dipakai R-L4-01 dan R-L5-04). Tanpa fakta ini R-L4-01 selalu terpicu.
- Kolom `asal_fakta` di kosakata membedakan istilah yang diisi pengguna, yang dihasilkan rule, dan yang harus ada di basis pengetahuan.

## Rules dalam SPARQL

Setiap rule di tabel punya padanan di `L1_abstraksi.ru` sampai `L5_alert.ru`, satu `INSERT ... WHERE` per rule, diawali baris `# @rule <ID>`. Tes memastikan daftar ID di tabel dan di berkas `.ru` sama persis.

- Berkasnya SPARQL Update yang sah, jadi bisa juga dijalankan langsung di GraphDB.
- Engine (`engine/reasoner.py`) tidak menjalankannya sebagai UPDATE. Badan rule dijalankan sebagai SELECT, lalu kepala diisi untuk tiap solusi. Dengan cara itu setiap fakta baru tercatat bersama rule pembuatnya, premisnya, dan nomor putarannya, yang kemudian dipakai untuk pohon alasan.
- Urutan rule di dalam berkas dipertahankan. `L3_status.ru` bergantung padanya: skor tiap rumpun harus ada sebelum keparahan dihitung.
- Metadata rule (nama, penjelasan, sumber) dibaca engine langsung dari `tabel_rules.csv`, jadi tidak ada berkas metadata terpisah.

Kalau sebuah rule diubah, ubah di tabel dan di berkas `.ru`, lalu jalankan `pytest`. Skenario di `tests/skenario/` mencakup semua 40 rule, termasuk kasus batas.

## Batasan v1

- **Penyakit virus ikut masuk** (5 rules berlingkup `virus`). Kalau kelompok memutuskan virus di luar lingkup, hapus rules itu dan keluarkan Tungro, KerdilRumput, KerdilHampa dari R-L4-03.
- **Hawar pelepah dan leaf smut tidak punya rule.** Hawar pelepah bukan penyakit helai daun; leaf smut belum punya sumber ilmiah.
- **Hanya HDB yang punya ambang berangka.** Blas dan tungro belum, karena sumber Kementan-nya tidak terbaca. Ini pertanyaan pertama untuk pakar.
- **Dua masukan bersifat kualitatif**: `pemupukanN` dan `statusKaliumTanah`. Sumber tidak memberi angka batasnya.
- R-L3-03 belum memasukkan syarat waktu "dua minggu sebelum panen" ke kondisinya.
- Anjuran waktu tanam untuk tungro belum dijadikan rule karena jadwalnya spesifik lokasi.

## Memeriksa setelah mengubah

    python periksa_rules.py

Skrip itu memastikan semua istilah di `jika` dan `maka` terdaftar di kosakata, tidak ada ID ganda, dan kurung seimbang.
