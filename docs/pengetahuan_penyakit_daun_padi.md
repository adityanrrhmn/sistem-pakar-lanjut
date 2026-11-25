# Pengetahuan Dasar: Penyakit Daun Padi

Bahan mentah untuk tabel rules. Isinya fakta dari sumber tertulis, belum berupa rule.
Tanggal akses semua sumber: 25 November 2026.

## 1. Cara membaca dokumen ini

- Setiap fakta diberi kode sumber dalam kurung siku, misalnya `[I-HDB]`. Daftar kodenya ada di Bagian 2.
- Angka dan deskripsi gejala diterjemahkan sedekat mungkin dari kalimat sumbernya. Tidak ada fakta yang diisi dari ingatan.
- "via" berarti kutipan tangan kedua: sumber yang saya baca mengutip sumber lain yang tidak saya buka. Contoh: `(Sudir & Kadir 2012 via [A15])`.
- Hal yang belum terverifikasi dikumpulkan di Bagian 9, terpisah dari fakta.

### Ruang lingkup

| Status | Isi | Alasan |
|---|---|---|
| Masuk | Penyakit jamur dan bakteri yang gejala utamanya di helai daun | Inti permintaan |
| Masuk | Penyakit virus yang gejalanya di daun (tungro, kerdil rumput, kerdil hampa) | Gejalanya di daun. Serangga vektor hanya dicatat sebagai atribut penyebab, bukan sebagai hama yang diamati |
| Batas | Hawar pelepah | Mulai di pelepah daun, lalu naik ke helai daun |
| Pembeda saja | Kahat N, K, Zn dan keracunan Fe | Bukan penyakit, tapi sumber menyebutnya sering tertukar dengan penyakit daun |
| Keluar | Blas leher, busuk pelepah, busuk batang, bakanae, gosong palsu, busuk bulir | Gejala utama di malai, pelepah atas, batang, atau bulir |
| Keluar | Hama, serangga, gulma | Sesuai permintaan |

Dua keputusan di atas perlu disetujui kelompok: virus tetap masuk, dan hawar pelepah berstatus batas.

## 2. Sumber

| Kode | Sumber | Dipakai untuk |
|---|---|---|
| `[I-…]` | IRRI Rice Knowledge Bank, lembar fakta penyakit. Satu halaman per penyakit, pola URL `http://www.knowledgebank.irri.org/training/fact-sheets/pest-management/diseases/item/<slug>` | Gejala, kondisi pemicu, pembeda, pengendalian |
| `[RD-…]` | IRRI Rice Doctor, lembar fakta hara. Pola URL `http://www.knowledgebank.irri.org/decision-tools/rice-doctor/rice-doctor-fact-sheets/item/<slug>` | Pembeda dengan kelainan hara |
| `[SES]` | IRRI. Standard Evaluation System for Rice. `http://www.knowledgebank.irri.org/images/docs/rice-standard-evaluation-system.pdf` | Skala keparahan. **Berkas ini cacat di beberapa tabel, lihat Bagian 6** |
| `[M25]` | Yanoria MJ, Atienza-Grande G, Jonson G, Almazan ML, Pacia J, Castilla N, Vera Cruz C, Schepler-Luu V. 2025. Manual on Biotic Stress Resistance Evaluation (First Edition). IRRI, Los Baños. Diunduh dari CGSpace | Skala hawar daun bakteri |
| `[A15]` | Aditya RH, Wahyuni WS, Mihardjo PA. 2015. Ketahanan Lapangan Lima Genotipe Padi terhadap Penyakit Hawar Daun Bakteri. J Fitopatol Indones 11(5):159–165. DOI 10.14692/jfi.11.5.159 | HDB di Indonesia: gejala, galur, varietas, ambang kerusakan |
| `[S96]` | Sudir, Suparyono. 1996. Keparahan Penyakit Hawar Daun Jingga pada Beberapa Galur dan Varietas Padi. J Perlindungan Tanaman Indonesia 2(1):5–11. DOI 10.22146/jpti.9359. Terbaca hlm. 5–7 dari 7 | Hawar daun jingga |
| `[P09]` | Praptana RH, Sumardiyono YB, Hartono S, Widiarta IN, Muhsin M. 2009. Deteksi Keragaman Virus Tungro dari Beberapa Daerah Endemis di Indonesia dengan Teknik PCR-RFLP. J Perlindungan Tanaman Indonesia 15(1):29–38 | Tungro di Indonesia |
| `[B21]` | Balai Besar PPMBTPH (Kementan). Laporan Tahunan 2021, bagian "Kajian Penggunaan Acuan Karakter Gejala untuk Deteksi Seed Borne pada Benih Padi" | Deskripsi gejala lapangan berbahasa Indonesia |
| `[GKH]` | Gardening Know How, "Rice Leaf Smut Info" (situs berkebun populer, bukan sumber ilmiah) | Leaf smut, keyakinan rendah |

Slug IRRI yang dibaca: `blast-leaf-collar` `[I-BL]`, `brown-spot` `[I-BS]`, `narrow-brown-spot` `[I-NBS]`, `leaf-scald` `[I-LS]`, `sheath-blight` `[I-ShB]`, `bacterial-blight` `[I-HDB]`, `bacterial-leaf-streak` `[I-BLS]`, `red-stripe` `[I-RS]`, `tungro` `[I-TG]`, `rice-grassy-stunt` `[I-GS]`, `rice-ragged-stunt` `[I-RSV]`. Rice Doctor: `nitrogen-deficiency`, `potassium-deficiency`, `zinc-deficiency`, `iron-toxicity`.

URL sumber lain:

- `[M25]` https://cgspace.cgiar.org/server/api/core/bitstreams/b1c8cee2-358d-4b2f-93ae-6e56bd2a898c/content
- `[A15]` https://journal.ipb.ac.id/index.php/jfiti/article/download/10568/8427
- `[S96]` https://journal.ugm.ac.id/jpti/article/view/9359 (PDF hasil pindai, tidak bisa dicari teksnya)
- `[P09]` https://journal.ugm.ac.id/jpti/article/download/11763/8695
- `[B21]` https://bbppmbtph.tanamanpangan.pertanian.go.id/storage/master/file/wUn6fGJp_9._Gejala_Seed_Borne_Padi.pdf
- `[GKH]` https://www.gardeningknowhow.com/edible/grains/rice/how-to-treat-leaf-smut-of-rice.htm

Catatan akses: situs IRRI hanya bisa dibuka lewat `http://`, bukan `https://`.

### Salinan lokal

Semua sumber di atas tersimpan di repo, jadi setiap kutipan bisa dicek tanpa internet. Katalog lengkapnya ada di [data/sumber/README.md](../data/sumber/README.md).

| Kode | Lokasi di repo |
|---|---|
| `[I-…]` | `data/sumber/literatur/irri_rkb/` (HTML asli dan teks) |
| `[RD-…]` | `data/sumber/literatur/irri_rice_doctor/` |
| `[SES]` | `data/sumber/literatur/irri_ses/` |
| `[M25]` | `data/sumber/literatur/irri_manual_2025/` |
| `[A15]`, `[S96]`, `[P09]` | `data/sumber/literatur/jurnal/` |
| `[B21]` | `data/sumber/literatur/kementan/` |

`[GKH]` tidak disimpan karena bukan sumber ilmiah.

Data terbuka tambahan di `data/sumber/`, belum dipakai di lembar pengetahuan di bawah:

- **Statistik Kementan**: luas serangan blas, hawar daun bakteri, dan tungro per provinsi, 2018–2025 (tanpa 2021), dalam bentuk CSV.
- **AGROVOC dan Wikidata**: IRI, sinonim, NCBI Taxonomy ID, dan kode EPPO untuk patogen dan penyakit.
- **RiceDO dan TreatO**: ontologi penyakit padi dan pengendaliannya dari Thailand, sebagai pembanding rancangan. Lisensinya tidak dinyatakan.
- **Empat dataset gambar** daun padi berlabel penyakit.

## 3. Daftar penyakit

| # | Nama Indonesia | Nama Inggris | Penyebab (sesuai sumber) | Golongan | Fase yang disebut sumber |
|---|---|---|---|---|---|
| 1 | Blas daun | Leaf blast | *Magnaporthe oryzae* `[I-BL]`; *Pyricularia oryzae* `[B21]` | Jamur | Semua fase, berkurang saat tanaman dewasa |
| 2 | Bercak coklat | Brown spot | *Cochliobolus miyabeanus* (*Bipolaris oryzae*) `[SES]` | Jamur | Semua fase, kritis dari anakan maksimum sampai pemasakan |
| 3 | Bercak coklat sempit | Narrow brown spot | *Sphaerulina oryzina* (sin. *Cercospora janseana*, *C. oryzae*) `[I-NBS]` | Jamur | Akhir, mulai keluar malai |
| 4 | Leaf scald | Leaf scald | *Microdochium oryzae* `[I-LS]` | Jamur | Akhir musim, daun dewasa |
| 5 | Hawar pelepah (batas) | Sheath blight | *Rhizoctonia solani* `[I-ShB]` | Jamur | Anakan sampai masak susu |
| 6 | Hawar daun bakteri (HDB), kresek | Bacterial blight | *Xanthomonas oryzae* pv. *oryzae* `[I-HDB]` | Bakteri | Semua fase |
| 7 | Bakteri daun bergaris | Bacterial leaf streak | *Xanthomonas oryzae* pv. *oryzicola* `[I-BLS]` | Bakteri | Anakan maksimum sampai inisiasi malai |
| 8 | Hawar daun jingga (HDJ) | Red stripe | Tidak disebut di `[I-RS]` maupun `[S96]` | Belum jelas | Reproduktif, mulai inisiasi malai |
| 9 | Tungro | Tungro | RTBV dan RTSV, ditularkan wereng hijau `[I-TG]` `[P09]` | Virus | Semua fase, paling sering vegetatif |
| 10 | Kerdil rumput | Grassy stunt | Rice grassy stunt virus, ditularkan wereng coklat `[I-GS]` | Virus | Semua fase, paling rentan saat anakan |
| 11 | Kerdil hampa | Ragged stunt | Rice ragged stunt virus, ditularkan wereng coklat `[I-RSV]` | Virus | Sejak bibit |
| 12 | Leaf smut | Leaf smut | *Entyloma oryzae* `[SES]` `[GKH]` | Jamur | Tidak disebut |

Nama Indonesia untuk leaf scald dan leaf smut tidak ada di sumber yang terbaca. `[B21]` memakai istilah "bakteri daun bergaris" dan "BRS (Bakteri Red Stripe)".

## 4. Lembar pengetahuan per penyakit

### 4.1 Blas daun

**Gejala di daun** `[I-BL]`
- Awal: bercak putih sampai hijau keabu-abuan dengan tepi hijau tua.
- Lanjut: bercak elips atau berbentuk gelendong, pusat keputihan sampai abu-abu, tepi merah sampai kecoklatan atau nekrotik.
- Sebagian berbentuk belah ketupat: lebar di tengah, runcing di kedua ujung.
- Bercak membesar dan menyatu sampai mematikan seluruh daun.
- `[B21]`: bercak "bulat, belah ketupat, melebar, dan meruncing di kedua ujungnya", bagian tengah menjadi abu-abu.

**Kondisi pemicu** `[I-BL]`
- Kelembapan tanah rendah.
- Hujan gerimis yang sering dan lama.
- Suhu siang sejuk.
- Padi gogo: selisih suhu siang dan malam yang besar sehingga daun berembun.
- Pupuk berlebih meningkatkan intensitas blas.

**Fase**: semua fase; blas daun berkurang saat tanaman dewasa `[I-BL]`. Mulai menyerang pada fase vegetatif umur 15–45 HST `[B21]`.

**Kerugian**: dapat membunuh bibit atau tanaman sampai fase anakan `[I-BL]`. Kehilangan hasil bisa 50% bila serangan datang awal `[B21]`.

**Pembeda**: sering tertukar dengan bercak coklat. Bercak blas memanjang dan runcing di kedua ujung; bercak coklat lebih bulat, coklat, dan berhalo kuning `[I-BL]`.

**Pengendalian** `[I-BL]`
- Varietas tahan (pilihan utama).
- Tanam lebih awal setelah awal musim hujan.
- Pupuk N dipecah menjadi dua aplikasi atau lebih.
- Genangi sawah sesering mungkin.
- Pupuk silikon (misalnya kalsium silikat) pada tanah kahat Si. Jerami sebagai sumber Si harus bebas blas.
- Fungisida sistemik golongan triazol dan strobilurin, dipakai secara bijak. Aplikasi saat keluar malai bisa efektif.

### 4.2 Bercak coklat

**Gejala di daun** `[I-BS]`
- Bibit: lesi kecil, bulat, kuning kecoklatan atau coklat.
- Mulai fase anakan: awalnya kecil, bulat, coklat tua sampai coklat keunguan.
- Berkembang penuh: bulat sampai oval, pusat coklat muda sampai abu-abu, tepi coklat kemerahan.
- Varietas rentan: panjang 5–14 mm, daun bisa layu. Varietas tahan: coklat, seukuran kepala jarum.
- `[SES]`: kebanyakan bercak berhalo kuning muda di tepi luar.

**Kondisi pemicu** `[I-BS]`
- Kelembapan relatif 86–100%, suhu 16–36°C.
- Daun basah selama 8–24 jam agar infeksi terjadi.
- Umum di tanah yang tidak tergenang dan kahat hara, atau tanah yang menumpuk zat beracun.
- Sumber: benih terinfeksi (jamur bertahan lebih dari empat tahun di benih), padi liar, sisa tanaman, gulma. Menyebar lewat udara.

**Fase**: semua fase, paling kritis dari anakan maksimum sampai pemasakan `[I-BS]`.

**Kerugian** `[I-BS]`: rata-rata 5% di padi sawah Asia Selatan dan Tenggara; sampai 45% bila parah; benih terinfeksi berat menyebabkan kematian bibit 10–58%.

**Pembeda**: pada varietas tertentu tertukar dengan blas. Pastikan bercak bulat, kecoklatan, pusat abu-abu, tepi kemerahan `[I-BS]`.

**Pengendalian** `[I-BS]`
- Perbaiki kesuburan tanah: pantau hara, pupuk sesuai kebutuhan, kalsium silikat sebelum tanam pada tanah rendah Si.
- Varietas tahan.
- Perlakuan benih dengan fungisida (iprodion, propikonazol, azoksistrobin, trifloksistrobin, karbendazim).
- Perlakuan benih air panas 53–54°C selama 10–12 menit, didahului rendam air dingin 8 jam.

### 4.3 Bercak coklat sempit

**Gejala di daun**
- Lesi coklat muda sampai tua, linear, sejajar tulang daun, panjang 2–10 mm, lebar 1–1,5 mm `[I-NBS]`. `[B21]` menyebut lebar 1 mm.
- Varietas sangat rentan: lesi membesar dan menyatu menjadi daerah nekrotik linear berwarna coklat `[I-NBS]`.
- Di pelepah: pola jala coklat dan kuning ("net blotch") `[I-NBS]`.

**Kondisi pemicu**: tanah kahat kalium; suhu 25–28°C `[I-NBS]`. Suhu panas diselingi hujan mempercepat pertumbuhan jamur `[B21]`.

**Fase**: akhir pertumbuhan, mulai keluar malai. Paling rentan sejak inisiasi malai, makin parah menjelang matang `[I-NBS]`.

**Kerugian**: umumnya tidak berarti secara ekonomi `[I-NBS]`. `[B21]` menyebut kerugian 10%. Kedua sumber berbeda.

**Pembeda**: lesi linear membedakannya dari penyakit daun lain; bisa tertukar dengan white leaf streak `[I-NBS]` dan bakteri daun bergaris `[I-BLS]`.

**Pengendalian** `[I-NBS]`: varietas tahan; lahan bersih; buang gulma dan padi liar; hara seimbang dengan kalium cukup; propikonazol saat bunting sampai keluar malai bila berisiko.

### 4.4 Leaf scald

**Gejala di daun** `[I-LS]`
- Lesi berzona: pita coklat muda dan coklat tua berselang-seling, mulai dari ujung atau tepi daun.
- Lesi lonjong berhalo coklat muda pada daun dewasa.
- Ujung dan tepi daun tembus cahaya.
- Ukuran satu lesi 1–5 cm × 0,5–1 cm, atau hampir menutup seluruh daun.
- Daerah terserang mengering sehingga daun tampak seperti tersiram air panas.
- Ujung daun terinfeksi bisa terbelah dekat tulang tengah, terutama saat angin kencang.
- Di beberapa negara pola zona jarang muncul, hanya tampak kering.

**Kondisi pemicu** `[I-LS]`: cuaca basah, pupuk N tinggi, jarak tanam rapat; lebih cepat pada daun yang terluka; sumber infeksi benih dan tunggul.

**Fase**: akhir musim pada daun dewasa `[I-LS]`.

**Pembeda dan uji**: tertukar dengan hawar daun. Rendam potongan daun dalam air jernih 5–10 menit; bila tidak ada lendir bakteri keluar, itu leaf scald `[I-LS]`.

**Pengendalian** `[I-LS]`: varietas tahan; hindari pupuk berlebih, N dipecah; perlakuan benih (benomil, karbendazim, quintozene, tiofanat-metil); semprot di lapangan (benomil, fentin asetat, edifenfos, validamisin; juga kaptafol, mankozeb, tembaga oksiklorida); buang gulma, benamkan tunggul, buang ratun terinfeksi.

### 4.5 Hawar pelepah (batas)

**Gejala** `[I-ShB]`
- Lesi oval atau elips, hijau keabu-abuan, panjang 1–3 cm, di pelepah daun, awalnya tepat di atas permukaan tanah atau air.
- Lesi bertambah dan naik ke pelepah atas, ke helai daun, lalu ke anakan dan rumpun tetangga.
- Di helai daun: lesi tidak beraturan, sering berpusat putih keabu-abuan dengan tepi coklat saat menua.
- `[B21]` memberi deskripsi yang sama: bercak pertama di pelepah bawah, kelabu kehijauan, oval atau elips 1–3 cm, pusat putih keabu-abuan, tepi coklat.

**Kondisi pemicu** `[I-ShB]`: suhu 28–32°C; pupuk N tinggi; kelembapan tajuk 85–100%; musim hujan; populasi rapat dan tajuk lebat.

**Fase**: anakan sampai masak susu `[I-ShB]`.

**Kerugian** `[I-ShB]`: 6% di Asia tropis; 25% bila daun bendera terinfeksi.

**Pembeda**: mirip busuk batang dan serangan penggerek batang. Periksa lesi tidak beraturan di pelepah dan adanya sklerotia `[I-ShB]`.

**Pengendalian** `[I-ShB]`: belum ada varietas tahan; pupuk sewajarnya; kerapatan tanam sewajarnya; kendalikan gulma terutama di pematang; keringkan sawah lebih awal; perlakuan benih dengan fungisida; jarak tanam lebih lebar.

### 4.6 Hawar daun bakteri dan kresek

**Gejala kresek (bibit)** `[I-HDB]`
- Daun hijau keabu-abuan dan menggulung.
- Lalu menguning sampai sewarna jerami dan layu; seluruh bibit mengering dan mati.

**Gejala hawar (tanaman lebih tua)** `[I-HDB]`
- Lesi berupa garis kebasahan sampai kuning-jingga di helai daun, ujung daun, atau bagian daun yang luka.
- Tepi lesi bergelombang; lesi berkembang ke arah pangkal daun.
- Lesi muda: lendir bakteri seperti tetes embun susu, terlihat pagi hari; mengering menjadi butiran kecil kekuningan di bawah daun.
- Lesi tua: kuning sampai putih keabu-abuan dengan bintik hitam (jamur saprofit).
- Bila parah, lesi meluas ke pelepah.

**Deskripsi dari sumber Indonesia**
- Fase vegetatif: daun kekuningan lalu abu-abu atau kering, mulai dari tepi atau ujung daun `[A15]`.
- Fase generatif: daun menjadi abu-abu di tepi, pada satu atau kedua sisi, sering sepanjang tulang daun `[A15]`.
- Kresek adalah gejala HDB pada fase vegetatif dan yang paling merusak; tahap akhirnya tanaman membusuk, dikenal sebagai lodoh (Wahyudi et al. 2011 via `[A15]`).
- Mulai dari tepi daun, keabu-abuan, lama-lama kedua tepi mengering; pada varietas rentan mirip terbakar; bila infeksi saat berbunga, gabah tidak terisi penuh atau hampa `[B21]`.

**Kondisi pemicu**
- Suhu 25–34°C, kelembapan relatif di atas 70% `[I-HDB]`.
- Angin kencang dan hujan lebat terus-menerus `[I-HDB]`. Percikan air hujan adalah medium penularan yang efektif (Sudir & Kadir 2012 via `[A15]`).
- Pupuk N tinggi pada varietas rentan `[I-HDB]`.
- Gulma dan tunggul tanaman terinfeksi `[I-HDB]`.
- Kerapatan tanaman dan anakan menaikkan kelembapan dan memudahkan penularan `[A15]`.
- Bakteri bertahan di tanah sampai 3 bulan (Joko & Wibisono 2007 via `[A15]`).

**Uji lapangan** `[I-HDB]`
- Potong lesi muda melintang, masukkan ke gelas bening berisi air jernih, tunggu beberapa menit, terawang ke cahaya: cairan kental atau keruh keluar dari ujung potongan.
- Kresek lawan penggerek batang: pencet pangkal bibit; kresek mengeluarkan lendir kekuningan. Tanaman kresek tidak mudah dicabut, berbeda dari tanaman terserang penggerek.

**Kerugian**: sampai 70% pada varietas rentan; makin awal serangan makin besar; infeksi saat bunting tidak menurunkan hasil tetapi menurunkan mutu gabah `[I-HDB]`.

**Galur dan varietas di Indonesia** (semuanya via `[A15]`)
- Sudah ditemukan 12 galur; Indonesia didominasi galur IV dan VIII (Wahyudi et al. 2011).
- Tahan galur III: Cisantana, Ketonggo, Sintanur, Wera. Agak tahan galur III dan IV: Situbagendit (BPTP 2011).
- Hasil lapangan `[A15]` di Jember: Situbagendit dan Luk-ulo turun menjadi rentan pada fase generatif. Ketahanan label tidak selalu bertahan di lapangan.

**Pengendalian** `[I-HDB]`: varietas tahan (paling efisien dan murah); hara seimbang terutama N; drainase baik di sawah dan persemaian; lahan bersih (buang gulma inang, benamkan tunggul, jerami, ratun); keringkan lahan saat bera.

### 4.7 Bakteri daun bergaris

**Gejala** `[I-BLS]`
- Awal: lesi kecil, kebasahan, linear, di antara tulang daun.
- Garis awalnya hijau tua, lalu coklat muda sampai abu-abu kekuningan.
- Lesi tembus cahaya bila diterawang.
- Lembap: tetes lendir bakteri kuning di permukaan daun.
- Sangat parah: seluruh daun coklat dan mati.

**Kondisi pemicu** `[I-BLS]`: suhu tinggi dan kelembapan tinggi; terbawa benih dan tunggul terinfeksi.

**Fase**: anakan maksimum sampai inisiasi malai. Tanaman dewasa mudah pulih `[I-BLS]`.

**Kerugian** `[I-BLS]`: 8–17% pada musim hujan, 1–3% pada musim kemarau.

**Pembeda dan uji** `[I-BLS]`
- Lawan bercak coklat sempit: lesi bergaris lebih tipis; bercak coklat sempit tidak tembus cahaya dan tidak berlendir.
- Uji: potong bagian ujung garis yang sedang berkembang, masukkan ke air; air keruh setelah lima menit.
- Lawan HDB: gejala awal keduanya tampak sama. Perlu uji laboratorium.

**Pengendalian** `[I-BLS]`: varietas tahan; benih direndam air panas; lahan bersih; hara seimbang terutama N; drainase baik; keringkan lahan saat bera; fungisida berbahan tembaga saat keluar malai bila parah.

### 4.8 Hawar daun jingga atau red stripe

Catatan identitas: `[S96]` menyebut hawar daun jingga (HDJ, orange leaf blight) dan daftar pustakanya memakai nama bacterial red stripe (BRS). `[I-RS]` menulis bahwa red stripe "bisa tertukar dengan orange leaf blight", seolah dua penyakit. Apakah keduanya penyakit yang sama perlu dipastikan ke pakar.

**Gejala** `[I-RS]`
- Awal: lesi seukuran jarum, hijau kekuningan sampai jingga muda.
- Lanjut: bercak jingga dengan garis yang memanjang ke arah ujung daun.
- Lesi menjadi nekrotik dan menyatu sehingga daun tampak terhawar.
- Bisa muncul di pelepah, tetapi jarang.
- `[S96]`: infeksi mulai dari satu titik atau bercak berwarna jingga, berkembang ke arah ujung daun, menghasilkan hawar, akhirnya daun mengering (Suparyono et al. 1989 via `[S96]`).

**Kondisi pemicu**
- Suhu tinggi, kelembapan tinggi, daun basah lama, N tinggi `[I-RS]`.
- Sangat dipengaruhi pemupukan, jarak tanam, dan pengairan `[S96]`.
- Berkembang baik pada musim kemarau 1993 di Sukamandi dan Pusakanegara `[S96]`.

**Fase**: reproduktif, mulai inisiasi malai `[I-RS]`.

**Sebaran**: umum di Indonesia, Malaysia, Filipina, Thailand, Vietnam `[I-RS]`. Pertama ditemukan di Subang pada MK 1987 (Suparyono 1989 via `[S96]`).

**Kerugian**: belum ada angka yang andal `[I-RS]`.

**Pembeda**: pada tahap parah hampir tidak bisa dibedakan dari HDB. Ciri penentu: bercak jingga dengan garis yang maju ke ujung daun `[I-RS]`.

**Varietas** `[S96]`: IR64 rentan; Batur dan C22 tahan (Suparyono & Sudir 1989b via `[S96]`).

**Pengendalian**
- `[I-RS]`: varietas tahan; N sesuai kebutuhan; jarak tanam lebih lebar; pengeringan berselang saat inisiasi malai; perlakuan benih dengan fungisida benzimidazol (benomil, karbendazim, tiofanat-metil).
- `[S96]`: varietas tahan, tidak tanam terlalu rapat, pupuk lengkap berimbang, pengaturan pengairan (Suparyono et al. 1989).

### 4.9 Tungro

**Gejala**
- Daun berubah kuning atau kuning-jingga, mulai dari ujung daun lalu turun ke bawah `[I-TG]`.
- Bisa tampak belang atau bergaris, berbintik warna karat, dan nekrosis di antara tulang daun `[I-TG]`.
- Tanaman kerdil, anakan berkurang, pembungaan terlambat, malai kecil dan tidak keluar sempurna `[I-TG]`.
- `[P09]`: daun kuning-jingga dan terpelintir, tanaman kerdil, anakan kurang.
- Pada varietas agak tahan, perubahan warna tidak ada atau ringan dan bisa hilang saat tanaman dewasa `[I-TG]`.

**Penyebab dan penularan**
- Dua virus: RTBV dan RTSV, hanya ditularkan wereng hijau secara semipersisten `[P09]`. Vektor paling efisien *Nephotettix virescens* (Siwi & Suzuki 1991 via `[P09]`).
- RTBV berperan memunculkan gejala, RTSV berperan dalam penularan (Dahal et al. 1990 via `[P09]`). Infeksi ganda lebih parah daripada infeksi salah satu virus `[P09]`.
- Sumber virus: tunggul, tunas dari tunggul, padi liar, sawah tetangga, persemaian di daerah endemis `[I-TG]`.

**Fase**: semua fase, paling sering fase vegetatif, paling rentan saat anakan `[I-TG]`. Gejala mulai terlihat 21–30 HST (Raga et al. 2004 via `[P09]`).

**Kerugian**: sampai 100% bila varietas rentan terinfeksi pada umur muda `[I-TG]`.

**Pembeda** `[I-TG]`: tertukar dengan kahat N, kahat Zn, cekaman air, serangan hama, kerdil rumput, dan orange leaf. Kepastian lewat uji serologi (ELISA, RIPA, aglutinasi lateks).

**Pengendalian**
- Tanaman terinfeksi tidak bisa disembuhkan; pencegahan lebih efektif `[I-TG]`.
- Insektisida untuk wereng hijau sering tidak efektif `[I-TG]`.
- Varietas tahan tungro atau tahan wereng hijau; tanam serempak; atur waktu tanam; benamkan tunggul segera setelah panen `[I-TG]`.
- Tanam terlambat dibanding rata-rata wilayah membuat sawah rentan `[I-TG]`.
- Komponen utama pengendalian terpadu di Indonesia: waktu tanam tepat, varietas tahan, pergiliran varietas tahan `[P09]`.
- Ketahanan varietas spesifik lokasi (via `[P09]`): Tukad Unda untuk NTB dan Sulawesi Selatan; Tukad Balian untuk Bali dan Sulawesi Selatan; Tukad Petanu untuk Bali, Jawa Barat, dan NTB.

### 4.10 Kerdil rumput

**Gejala** `[I-GS]`
- Tanaman sangat kerdil, anakan berlebihan, tumbuh sangat tegak, tampak seperti rumput atau roset.
- Daun hijau kekuningan, lebih pendek dan sempit dari normal.
- Daun tetap kuning walau sudah diberi N cukup.
- Banyak bintik kecil warna karat yang menyatu menjadi bercak; daun tampak belang.
- Tidak menghasilkan malai.

**Penularan** `[I-GS]`: wereng (nimfa dan dewasa) perlu makan minimal 30 menit pada tanaman sakit. Gejala muncul 10–12 hari setelah infeksi. Sumber virus: tunggul dan padi liar.

**Fase**: semua fase, paling rentan saat anakan `[I-GS]`.

**Pembeda** `[I-GS]`: tertukar dengan kerdil kuning dan rice dwarf. Ciri penentu: penampilan seperti rumput atau roset dan bintik karat yang jelas di daun.

**Pengendalian** `[I-GS]`: kendalikan vektor (varietas tahan wereng coklat, tanam serempak, insektisida); benamkan tunggul setelah panen.

### 4.11 Kerdil hampa

**Gejala di daun** `[I-RSV]`
- Sangat kerdil pada fase awal.
- Daun hijau lebih tua dari normal.
- Tepi daun bergerigi tidak rata (compang-camping).
- Daun kuning sampai kuning kecoklatan dan terpilin spiral di pangkal helai.
- Tulang daun membengkak, kuning pucat atau putih sampai coklat tua, di helai dan pelepah.
- Puru di sisi bawah helai daun dan sisi luar pelepah.
- Daun bendera terpilin, cacat, memendek saat bunting.
- Malai keluar tidak sempurna, gabah hampa.

**Penularan** `[I-RSV]`: wereng coklat mendapat virus dalam 24 jam makan, lalu infektif seumur hidup. Tidak menurun lewat telur. Bila terinfeksi saat bibit, gejala muncul dua minggu kemudian, mereda, lalu muncul lagi di daun atas sejak keluar malai.

**Kerugian** `[I-RSV]`: bisa mengenai 75% tanaman; kehilangan hasil sampai 80%.

**Pembeda** `[I-RSV]`: daun compang-camping dan terpilin tertukar dengan kerusakan whorl maggot dan nematoda. Ciri penentu: pembengkakan tulang daun, daun hijau tua, sangat kerdil.

**Pengendalian** `[I-RSV]`: tidak bisa disembuhkan; varietas tahan wereng coklat; tanam serempak; benamkan tunggul.

### 4.12 Leaf smut (keyakinan rendah)

Sumber yang terbaca tipis. Jangan dijadikan rule sebelum ada sumber ilmiah.

- Bintik hitam kecil di daun, agak menonjol dan bersudut, seperti ditaburi lada; paling rapat di daun tertua; ujung daun yang terinfeksi berat bisa mati `[GKH]`.
- N tinggi menaikkan kejadian; umumnya ringan dan jarang merugikan `[GKH]`.
- `[SES]` menyebut skala bercak daun bisa dipakai untuk leaf smut (*Entyloma oryzae*). Nama terkini *Eballistra oryzae* (basis data NARO Jepang).

## 5. Tabel pembeda

### 5.1 Ciri kunci per penyakit

| Penyakit | Bentuk | Warna | Mulai dari | Tanda khas |
|---|---|---|---|---|
| Blas daun | Elips, gelendong, belah ketupat, runcing di kedua ujung | Pusat keputihan sampai abu-abu, tepi merah kecoklatan | Tidak disebut | Runcing di kedua ujung |
| Bercak coklat | Bulat sampai oval, 5–14 mm | Pusat coklat muda sampai abu-abu, tepi coklat kemerahan, halo kuning | Tidak disebut | Bulat, berhalo |
| Bercak coklat sempit | Garis pendek 2–10 mm × 1–1,5 mm | Coklat muda sampai tua | Tidak disebut | Sejajar tulang daun, tidak tembus cahaya, tanpa lendir |
| Leaf scald | Lesi besar berzona, 1–5 cm × 0,5–1 cm | Pita coklat muda dan coklat tua berselang | Ujung atau tepi daun | Pola zona, tanpa lendir |
| Hawar pelepah | Oval atau elips 1–3 cm, tidak beraturan di daun | Hijau keabu-abuan, lalu pusat putih abu-abu, tepi coklat | Pelepah dekat permukaan air | Naik dari bawah, ada sklerotia |
| HDB | Garis memanjang, tepi bergelombang | Kebasahan sampai kuning-jingga, lalu putih keabu-abuan | Ujung atau tepi daun, ke arah pangkal | Lendir bakteri, air keruh pada uji potong |
| Bakteri daun bergaris | Garis tipis di antara tulang daun | Hijau tua, lalu coklat muda sampai abu-abu kekuningan | Di antara tulang daun | Tembus cahaya, tetes lendir kuning |
| Hawar daun jingga | Bintik lalu garis | Jingga | Satu titik, garis maju ke ujung daun | Bercak jingga bergaris ke atas |
| Tungro | Perubahan warna seluruh daun | Kuning sampai kuning-jingga | Ujung daun, turun ke bawah | Kerdil, anakan berkurang |
| Kerdil rumput | Daun pendek dan sempit | Hijau kekuningan, bintik karat | Seluruh rumpun | Anakan berlebihan, seperti rumput |
| Kerdil hampa | Tepi bergerigi, terpilin | Hijau tua | Seluruh rumpun | Tulang daun bengkak, puru |

### 5.2 Pasangan yang sering tertukar

| Pasangan | Cara membedakan | Sumber |
|---|---|---|
| Blas daun dan bercak coklat | Blas memanjang dan runcing; bercak coklat bulat, berhalo kuning | `[I-BL]` `[I-BS]` |
| Bakteri daun bergaris dan bercak coklat sempit | Bergaris bakteri lebih tipis, tembus cahaya, berlendir | `[I-BLS]` |
| Bakteri daun bergaris dan HDB | Tidak bisa dibedakan pada tahap awal; perlu uji laboratorium | `[I-BLS]` |
| Leaf scald dan HDB | Uji rendam 5–10 menit: tanpa lendir berarti leaf scald | `[I-LS]` |
| Hawar daun jingga dan HDB | Hampir sama pada tahap parah; cari bercak jingga bergaris ke ujung daun | `[I-RS]` |
| Kresek dan penggerek batang | Pencet pangkal bibit: kresek berlendir kuning dan tidak mudah dicabut | `[I-HDB]` |
| Tungro dan kahat N atau Zn | Uji serologi; lihat juga Bagian 7 | `[I-TG]` |
| Tungro dan kerdil rumput | Kerdil rumput beranakan berlebihan; tungro anakannya berkurang | `[I-TG]` `[I-GS]` |
| Kerdil rumput dan kahat N | Daun tetap kuning walau N sudah cukup | `[I-GS]` |

### 5.3 Uji lendir bakteri

Satu uji lapangan yang sama memisahkan penyakit bakteri dari jamur: potong lesi, masukkan ke air jernih, tunggu sekitar lima menit.

| Hasil | Arah diagnosis |
|---|---|
| Air keruh atau lendir keluar | HDB atau bakteri daun bergaris `[I-HDB]` `[I-BLS]` |
| Tidak ada lendir | Leaf scald atau bercak coklat sempit `[I-LS]` `[I-BLS]` |

### 5.4 Faktor pemicu lintas penyakit

| Faktor | Penyakit yang disebut sumber |
|---|---|
| Pupuk N tinggi atau berlebih | Blas, HDB, leaf scald, hawar pelepah, hawar daun jingga |
| Kahat kalium | Bercak coklat sempit |
| Tanah kahat hara, tidak tergenang | Bercak coklat |
| Jarak tanam rapat, tajuk lebat | Leaf scald, hawar pelepah, hawar daun jingga, HDB |
| Hujan lebat dan angin | HDB |
| Musim hujan | Hawar pelepah, bakteri daun bergaris |
| Daun basah lama, embun | Bercak coklat (8–24 jam), blas, hawar daun jingga |
| Tunggul, ratun, gulma tidak dibersihkan | HDB, bakteri daun bergaris, leaf scald, bercak coklat, tungro, kerdil rumput, kerdil hampa |
| Tanam tidak serempak atau sepanjang tahun | Tungro, kerdil rumput, kerdil hampa |
| Benih terinfeksi | Bercak coklat, leaf scald, bakteri daun bergaris |

## 6. Skala keparahan dan ambang

### 6.1 Peringatan tentang berkas `[SES]`

Berkas PDF SES di situs IRRI cacat di beberapa tempat. Yang saya temukan:

| Bagian | Cacat | Akibat |
|---|---|---|
| Bacterial blight | Ada di daftar isi (hlm. 13), tetapi bagiannya tidak ada di teks | Skala HDB diambil dari `[M25]` dan `[A15]` |
| Bacterial leaf streak | Tabel skalanya berisi teks "typical blast lesions" | Tidak dipakai |
| Narrow brown leaf spot | Tabel skala berisi teks blas; kolom gejala berisi teks bakteri | Tidak dipakai |
| Leaf blast | Kolom gejala berisi deskripsi hawar daun bakteri (menyebut kresek) | Hanya tabel skalanya yang dipakai |
| Brown spot | Satu baris hilang: sembilan nilai untuk sepuluh kode | Disalin apa adanya dengan tanda |
| Growth stages | Label bergeser satu baris | Pemetaan di 6.2 hasil penafsiran |

### 6.2 Kode fase tumbuh `[SES]`

Pemetaan ini saya tafsirkan dari tata letak yang bergeser. Pengecekan silang: gosong palsu dinilai pada fase 9 dan gejalanya memang pada gabah matang.

| Kode | Fase | Kode | Fase | Kode | Fase |
|---|---|---|---|---|---|
| 1 | Perkecambahan | 4 | Pemanjangan batang | 7 | Masak susu |
| 2 | Bibit | 5 | Bunting | 8 | Masak adonan |
| 3 | Anakan | 6 | Keluar malai | 9 | Gabah matang |

### 6.3 Hawar daun bakteri

Skala lapangan, luas daun sakit `[M25]` (diadaptasi dari SES 2013). `[A15]` memakai batas yang sama.

| Skor | Luas daun sakit | Reaksi `[M25]` | Kategori `[A15]` |
|---|---|---|---|
| 0 | Tidak ada gejala | | |
| 1 | 1–5% | R | Tahan |
| 3 | 6–12% | MR | Agak tahan |
| 5 | 13–25% | MS | Agak rentan |
| 7 | 26–50% | S | Rentan |
| 9 | 51–100% | S | Sangat rentan |

- Waktu penilaian lapangan: anakan sampai keluar malai, biasanya 45–60 hari setelah pindah tanam `[M25]`.
- Sampel: 5–7 rumpun acak, 5 daun sakit per rumpun `[M25]`.
- Gambar 9 di `[M25]` menulis skor 5 sebagai "13–15%". Itu salah ketik; Tabel 5 di dokumen yang sama menulis 13–25.
- Rumus `[A15]`: insidensi IP = (n/N) × 100%; keparahan KP = [Σ(nᵢ × vᵢ) / (V × N)] × 100%, dengan V skor tertinggi.
- Kategori berdasarkan insidensi (PCARRD 1985 via `[A15]`): tahan 0–35%, agak tahan 36–70%, rentan di atas 70%.

**Ambang kerusakan HDB**: KP 20% pada dua minggu sebelum panen. Setiap kenaikan KP 10% di atas itu diikuti kenaikan kehilangan hasil 5–7% (Sudir & Kadir 2012 via `[A15]`). Ini satu-satunya ambang berangka yang saya temukan, dan sumbernya tangan kedua.

### 6.4 Blas daun `[SES]`

Skala ini untuk persemaian uji. Untuk lapangan, SES menganjurkan taksiran persen luas daun terserang ditambah tipe lesi dominan.

| Skor | Keterangan |
|---|---|
| 0 | Tidak ada lesi |
| 1 | Bintik coklat seukuran ujung jarum, tanpa pusat bersporulasi |
| 2 | Bercak kecil agak bulat, abu-abu nekrotik, diameter 1–2 mm, tepi coklat jelas |
| 3 | Tipe lesi seperti skor 2, tetapi banyak di daun atas |
| 4 | Lesi khas rentan 3 mm atau lebih, kurang dari 4% luas daun |
| 5 | Lesi khas, 4–10% luas daun |
| 6 | Lesi khas, 11–25% luas daun |
| 7 | Lesi khas, 26–50% luas daun |
| 8 | Lesi khas, 51–75% luas daun, banyak daun mati |
| 9 | Lebih dari 75% luas daun |

Kode tipe lesi dominan: 1 bintik coklat; 3 bercak bulat 1–2 mm bersporulasi dengan tepi coklat atau halo kuning; 5 lesi sempit atau agak elips, lebar 1–2 mm, panjang lebih dari 3 mm, tepi coklat; 7 lesi gelendong lebar bertepi kuning, coklat, atau ungu; 9 lesi kecil keputihan, keabu-abuan, atau kebiruan yang cepat menyatu tanpa tepi jelas.

### 6.5 Skala lain yang utuh di `[SES]`

| Penyakit | Dasar | 1 | 3 | 5 | 7 | 9 |
|---|---|---|---|---|---|---|
| Leaf scald (fase 5–8) | Luas daun | <1%, di ujung | 1–5%, di ujung | 6–25%, ujung dan sebagian tepi | 26–50% | 51–100% |
| Hawar pelepah | Tinggi lesi relatif terhadap tinggi tanaman | Terbatas di 20% bagian bawah | 20–30% | 31–45% | 46–65% | >65% |
| Tungro (fase 3–5) | Pengurangan tinggi dan warna daun | Tanpa gejala | 1–10%, warna tidak jelas | 11–30%, warna tidak jelas | 31–50%, kuning-jingga jelas | >50%, kuning-jingga jelas |
| Kerdil rumput tipe 1 | Pengurangan tinggi dan daun | Tanpa gejala | 0%, daun hijau pucat agak sempit | 1–10%, anakan kecil banyak | 11–30%, ada bintik karat | >30%, bintik karat banyak |

Bercak coklat, disalin apa adanya dari `[SES]` (satu baris hilang, jangan dipakai sebelum dicek ke edisi cetak): tanpa serangan; <1%; 1–3%; 4–5%; 11–15%; 16–25%; 26–50%; 51–75%; 76–100%.

### 6.6 Hawar daun jingga `[S96]`

Skor per rumpun, diamati kira-kira dua minggu sebelum panen:

| Skor | 0 | 1 | 3 | 5 | 7 | 9 |
|---|---|---|---|---|---|---|
| Keparahan | Sehat | 1–10% | 11–25% | 26–50% | 51–75% | 76–100% |

Penggolongan reaksi dari rata-rata keparahan (tabel terpisah, bukan pasangan skor di atas):

| Reaksi | Tahan | Agak tahan | Agak rentan | Rentan | Sangat rentan |
|---|---|---|---|---|---|
| Rata-rata keparahan | 0–10% | >10–20% | >20–40% | >40–60% | >60–100% |

## 7. Kelainan hara yang mirip penyakit daun

| Kelainan | Gejala di daun | Pembeda dari penyakit | Sumber |
|---|---|---|---|
| Kahat N | Daun tua atau seluruh tanaman hijau kekuningan; klorosis di ujung; daun sempit, pendek, tegak; seluruh petak bisa tampak kuning | Daun muda lebih hijau; anakan berkurang | `[RD-N]` |
| Kahat K | Tepi daun coklat kekuningan atau bintik nekrotik coklat tua, mulai di ujung daun tua; bintik coklat karat | Tanaman hijau tua; pola berbercak di petak, mengenai rumpun tertentu | `[RD-K]` |
| Kahat Zn | Bintik coklat berdebu di daun atas; tulang tengah klorotik dekat pangkal daun muda | Muncul 2–4 minggu setelah tanam pindah; disebut mirip tungro dan kerdil rumput | `[RD-Zn]` |
| Keracunan Fe | Bintik coklat kecil di daun bawah mulai dari ujung; daun jingga kecoklatan (bronzing) | Akar jarang, kasar, berlapis coklat tua sampai hitam; lahan tergenang terus | `[RD-Fe]` |

## 8. Catatan pengendalian untuk tahap rules

- Sumber IRRI menempatkan varietas tahan sebagai pilihan pertama untuk hampir semua penyakit di sini. Pengecualian: hawar pelepah belum punya varietas tahan `[I-ShB]`.
- Untuk penyakit virus, sumber menyatakan tanaman terinfeksi tidak bisa disembuhkan `[I-TG]` `[I-RSV]`. Semua tindakan bersifat pencegahan.
- Bahan aktif yang disebut IRRI adalah daftar internasional. Status izinnya di Indonesia belum saya cek. Beberapa di antaranya bahan lama (benomil, kaptafol, edifenfos, fentin asetat, quintozene). Cek ke daftar pestisida terdaftar Kementan sebelum dijadikan rekomendasi.
- Tidak ada sumber di sini yang menyebut bakterisida atau antibiotik untuk HDB. Satu-satunya bahan kimia untuk penyakit bakteri adalah tembaga untuk bakteri daun bergaris `[I-BLS]`.

## 9. Yang belum terverifikasi

### 9.1 Sumber yang tidak bisa dibuka

| Sumber | Kendala | Isi yang diharapkan |
|---|---|---|
| Sudir, Nuryanto, Kadir. 2012. Epidemiologi, Patotipe, dan Strategi Pengendalian Penyakit Hawar Daun Bakteri pada Tanaman Padi. IPTEK Tanaman Pangan 7(2):72–87 | `repository.pertanian.go.id` tidak bisa dijangkau | Ambang kerusakan HDB (sumber aslinya), patotipe III, IV, VIII, anjuran pemupukan |
| "Penyakit Blas *Pyricularia grisea* pada Tanaman Padi dan Strategi Pengendaliannya" (repositori Kementan, handle 123456789/6759) | Sama | Anjuran blas nasional, ras, varietas |
| Brosur blas BPTP Kalimantan Tengah (kikp-pertanian.id) | Server tidak merespons | Waktu semprot dan bahan aktif |
| Dua makalah pengendalian tungro terpadu (Neliti) | Ditolak 403 | Ambang tindakan tungro, waktu tanam |

Halaman repositori Kementan ini perlu dibuka manual lewat browser, atau diminta ke pakar.

### 9.2 Petunjuk dari cuplikan hasil pencarian

Semua baris berikut hanya terlihat di cuplikan mesin pencari. Dokumennya tidak saya buka. Jangan dijadikan rule sebelum dicek.

| Klaim | Asal cuplikan |
|---|---|
| Fungisida blas disemprot dua kali: anakan maksimum dan awal berbunga | Brosur BPTP Kalteng |
| Isoprotiolan sebagai perlakuan benih blas; trisiklazol untuk semprot | Brosur BPTP |
| Ambang keparahan blas 15–20% untuk aplikasi fungisida | BPTP Gorontalo |
| Dugaan resistensi blas terhadap isoprotiolan di Cikembar, Jawa Barat | Khairani et al. |
| Inpari 32 tahan HDB; Inpari 36 Lanrang tahan tungro | Prosiding BB Padi |
| HDJ berkembang baik di atas 30°C dan kelembapan di atas 90% | Ringkasan AGRIS, Suparyono dkk. |
| Penyebab red stripe diduga jamur *Gonatophragmium* | Plantix |
| Waktu tanam anjuran tungro: MT1 pertengahan sampai akhir Desember, MT2 akhir Mei sampai awal Juni (data 2006) | Loka Penelitian Penyakit Tungro |

### 9.3 Pertanyaan untuk pakar

1. Apakah hawar daun jingga dan red stripe penyakit yang sama, dan apa penyebabnya?
2. Berapa ambang tindakan untuk blas daun dan tungro di Indonesia? Dari sumber tertulis hanya HDB yang punya angka.
3. Varietas tahan mana yang masih berlaku sekarang untuk blas, HDB (patotipe III, IV, VIII), dan tungro? Data varietas di dokumen ini berasal dari pustaka 2003–2015.
4. Apakah leaf scald dan leaf smut cukup penting di Indonesia untuk masuk sistem? Keduanya tidak muncul di sumber Indonesia yang terbaca.
5. Bahan aktif mana yang masih terdaftar dan dianjurkan?
6. Apakah bercak coklat sempit merugikan (10% menurut `[B21]`) atau tidak berarti (menurut `[I-NBS]`)?

### 9.4 Ketidakkonsistenan di sumber

- `[I-RSV]` (kerdil hampa) dua kali menulis "rice grassy stunt" di tempat yang seharusnya ragged stunt. Dibaca sebagai salah ketik.
- `[I-TG]` menulis wereng dapat menularkan virus "dalam 5–7 hari"; kalimatnya rancu. `[P09]` menyebut penularan semipersisten.
- Nama patogen blas berbeda antar sumber: *Magnaporthe oryzae* `[I-BL]`, *Magnaporthe grisea* `[SES]`, *Pyricularia oryzae* `[B21]`. Ketiganya merujuk jamur yang sama.
- `[I-BS]` tidak menyebut nama patogen bercak coklat; nama diambil dari `[SES]`.
