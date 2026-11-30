# Design

Catatan keputusan visual antarmuka di `app/web/`. Ditulis dari hasil yang sudah dibangun (29 November 2026). Belum ditinjau pengguna.

## Gagasan

Buku kunci determinasi lapang yang dicetak satu tinta lalu dicoret di lapangan. Setiap giliran adalah satu bait bernomor. Kesimpulan selalu diikat garis titik-titik ke tujuannya: rule yang sedang diperiksa, atau cap determinasi. Yang ditolak: tiruan chatbot dengan gelembung, avatar, dan bilah riwayat.

## Warna

Semua warna ada di `:root` pada `app/web/gaya.css`, dalam OKLCH.

| Token | Peran |
|---|---|
| `--kertas`, `--kertas-2`, `--kertas-3` | kertas putih; lapis kedua untuk panel jejak; lapis ketiga untuk kepala tabel dan hover |
| `--tinta`, `--tinta-2`, `--tinta-3` | teks utama, teks sekunder, keterangan |
| `--biru` | bolpoin: tombol utama, tautan, pilihan aktif, centang "ada", cap "diterima" |
| `--stabilo` | hanya untuk fakta yang berasal dari pengguna dan keadaan cadangan (GraphDB mati, mode kata kunci, sumber rule bukan "bersumber") |
| `--merah` | yang ditolak, galat, dan bagian Perhatian |

Hijau sengaja tidak dipakai. Keadaan dibedakan lewat bentuk lebih dulu (kotak centang, cap penuh, cap garis, cap coret), baru warna.

## Huruf

- Libre Franklin untuk label, tombol, tabel, dan teks antarmuka.
- STIX Two Text untuk teks determinasi: pertanyaan sistem, nama penyakit, nama patogen (miring), anjuran, kutipan masukan, dan pohon alasan.
- Mono sistem hanya untuk Turtle, SPARQL, istilah `padi:`, dan ID rule.
- Skala tetap dalam rem (`--t-1` sampai `--t-7`), tanpa ukuran cair.

## Susunan

- Pita atas tipis: judul, status basis data, parser, jumlah rule, tombol konsultasi baru.
- Dari 64rem ke atas: dua kolom yang bergulir sendiri-sendiri. Kiri lembar konsultasi dengan kolom tulis di dasar; kanan jejak bukti giliran terpilih dengan indeks delapan langkah.
- Di bawah 64rem: satu kolom dengan pengalih "Konsultasi" dan "Jejak bukti".
- Lebar teks bacaan dibatasi sekitar 60 sampai 65 karakter. Tabel dan blok kode bergulir mendatar di dalam bingkainya, halaman tidak.

## Komponen

- Bait (`.bait`): nomor giliran, pengamatan pengguna, balasan, kaki dengan mode parser, durasi, dan tautan ke jejak.
- Garis titik (`.titik`): pernyataan di kiri, titik-titik, tujuan di kanan. Saat menunggu titik-titiknya berjalan; saat jawaban tiba garisnya ditarik sekali lalu capnya mendarat. Ini satu-satunya gerak yang dirancang.
- Cap (`.cap`): penuh untuk terpicu dan determinasi, biru untuk diterima, garis untuk parsial, coret untuk gugur, merah untuk ditolak dan batal, stabilo untuk keadaan cadangan.
- Kotak centang (`.centang`): ada, tidak ada, belum diketahui. Dipakai untuk syarat rule dan jawaban agen DB.
- Pohon alasan (`.pohon`): simpul bersarang dengan garis penghubung; fakta dari pengguna distabilo.
- Blok kode (`.kode`), tabel (`.tabel`), dan rincian mentah (`details.mentah`) untuk bukti apa adanya.

## Aturan

- Setiap kesimpulan di layar menunjuk rule dan sumbernya. Status sumber selain "bersumber" selalu diberi cap.
- Antarmuka tidak pernah memberi kesan model bahasa yang menyimpulkan. Langkah parser dan jawaban menyatakannya dengan kalimat.
- Semua teks dari server dipasang sebagai teks, bukan HTML.
- Target sentuh paling kecil 2,5rem. Fokus keyboard selalu terlihat. Gerak dimatikan bila pengguna meminta gerak dikurangi.
