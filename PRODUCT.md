# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

FastAPI dengan HTML, CSS, dan JavaScript polos tanpa build step (dipilih pengguna, 26 November 2026). Streamlit dari rencana awal tidak dipakai.

## Users

Penonton utama adalah dosen penguji mata kuliah Sistem Pakar Lanjut, yang melihatnya saat presentasi project akhir. Tujuan mereka: memastikan sistem benar-benar memakai knowledge graph, rules dari sumber tertulis, dan reasoning yang bisa menjelaskan alasannya.

Anggota kelompok memakainya untuk mendemonstrasikan dan memeriksa alur. Petani atau penyuluh bukan penonton utama tahap ini.

## Product Purpose

Proof of concept sistem pakar penyakit daun padi. Pengguna mengirim teks, gambar daun, atau keduanya; sistem menduga penyakit dan memberi anjuran pengendalian, atau bertanya lagi bila keterangannya belum cukup.

Berhasil berarti penguji bisa melihat sendiri, per giliran, dari mana setiap kesimpulan berasal.

## Positioning

Kesimpulan tidak berasal dari model bahasa. Model hanya mengubah masukan menjadi fakta pengamatan; dugaan dan anjuran dihasilkan rule yang masing-masing menunjuk ke sumber tertulis, dan setiap langkahnya bisa diperiksa.

## Operating Context

Satu konsultasi terdiri atas beberapa giliran. Tiap giliran melewati delapan langkah, dan antarmuka harus menunjukkan bukti tiap langkah:

1. masukan pengguna (teks, gambar);
2. parser menyusun fakta;
3. komunikasi dengan agen basis data: istilah mana yang ada, mana yang ditolak;
4. kueri SPARQL ke basis data beserta keluarannya;
5. inferensi: rule yang terpicu dan pohon alasannya;
6. keputusan: cukup untuk anjuran, atau pertanyaan apa berikutnya dan mengapa;
7. jawaban ke pengguna;
8. memori sesi setelah giliran itu.

Basis datanya GraphDB yang berjalan di Docker pada komputer yang sama. Semua komponen berjalan lokal di dalam folder proyek.

## Capabilities and Constraints

- API-nya sudah ada di `app/server.py`; satu giliran dikembalikan lengkap dengan kedelapan langkahnya.
- Dua mode parser: LLM (Claude, bisa membaca gambar, butuh kunci API) dan kata kunci (cadangan, hanya teks). Antarmuka harus menunjukkan mode yang sedang aktif.
- Bahasa antarmuka: Indonesia. Istilah basis data ditulis dengan prefix `padi:`.
- Cakupan pengetahuan: 10 penyakit daun padi, 40 rule, 26 gejala. Rules belum divalidasi pakar.
- Desain antarmuka dibuat di Figma lebih dulu, lalu diimplementasikan (keputusan pengguna, 26 November 2026). Antarmuka belum dibangun.

Belum diputuskan: apakah antarmuka perlu tampilan untuk layar kecil, dan apakah riwayat sesi lama perlu bisa dibuka kembali.

## Brand Commitments

Pengguna meminta antarmuka yang elegan, profesional, dan komprehensif. Belum ada nama produk, logo, atau identitas visual yang mengikat.

## Evidence on Hand

- Contoh kasus: `data/cases/contoh_hdb.ttl` dan 33 skenario di `tests/skenario/`.
- Sumber pengetahuan dengan kode kutipannya: `docs/pengetahuan_penyakit_daun_padi.md`.
- Dataset foto daun berlabel penyakit di `data/sumber/dataset_gambar/` (dari India dan Bangladesh), bisa dipakai sebagai gambar demo.

Tidak ada: hasil validasi pakar, data pengguna nyata, dan angka akurasi. Jangan dikarang.

## Product Principles

- Bukti lebih dulu: setiap kesimpulan di layar harus bisa ditelusuri ke rule, sumber, dan fakta masukannya.
- Model bahasa tidak pernah menjadi sumber kesimpulan, dan antarmuka tidak boleh memberi kesan sebaliknya.
- Yang belum pasti ditampilkan apa adanya: rule berstatus usulan, sumber tangan kedua, dan mode cadangan tanpa LLM.
- Satu giliran harus bisa dipahami tanpa membaca giliran lain.
