/* Antarmuka konsultasi: lembar giliran di kiri, jejak bukti delapan langkah di kanan.
   Tanpa pustaka dan tanpa build step. Semua teks dari server dipasang sebagai teks, bukan HTML. */
"use strict";

const KUNCI_SESI = "padi-sesi";
const BATAS_GAMBAR = 4;
const BATAS_UKURAN = 5 * 1024 * 1024;
const TIPE_GAMBAR = ["image/png", "image/jpeg", "image/webp", "image/gif"];
const KEPALA = { "ngrok-skip-browser-warning": "1" };
// Di atas sisi ini model tidak membaca lebih rinci, jadi mengunggahnya hanya memperlambat.
const SISI_TERPANJANG = 1568;
const PERLU_DIKECILKAN = 600 * 1024;
// Kode yang berarti permintaan tidak sampai ke server (tunnel atau jaringan putus), bukan ditolak server.
const KODE_PUTUS = new Set([502, 503, 504, 520, 521, 522, 523, 524, 530]);
const PERCOBAAN = 3;
const JEDA_ULANG = [3000, 8000];
const BATAS_TUNGGU = 150000;
const NAMA_LANGKAH = {
  masukan: "Masukan", parser: "Parser", agen_db: "Agen DB", kueri: "Kueri",
  inferensi: "Inferensi", keputusan: "Keputusan", jawaban: "Jawaban", memori: "Memori",
};
const CONTOH = [
  "Daunnya menghawar mulai dari tepi lalu mengering",
  "Ada bercak belah ketupat di daun, tengahnya abu-abu keputihan. Sekarang fase anakan.",
  "Daun menguning oranye dari ujung, tanaman kerdil, anakan berkurang",
];

const keadaan = {
  sesi: null,
  giliran: [],
  terpilih: null,
  sibuk: false,
  lampiran: [],
  menyiapkan: 0,
  status: null,
  label: new Map(),
};

const $ = (id) => document.getElementById(id);
const angka = new Intl.NumberFormat("id-ID", { maximumFractionDigits: 1 });
const layarLebar = window.matchMedia("(min-width: 64rem)");
const layarSentuh = window.matchMedia("(pointer: coarse)");

/* ------------------------------------------------------------------ pembantu */

function el(tag, atribut, ...anak) {
  const simpul = document.createElement(tag);
  for (const [kunci, nilai] of Object.entries(atribut || {})) {
    if (nilai === null || nilai === undefined || nilai === false) continue;
    if (kunci === "class") simpul.className = nilai;
    else if (kunci === "data") Object.assign(simpul.dataset, nilai);
    else if (kunci.startsWith("on")) simpul.addEventListener(kunci.slice(2), nilai);
    else simpul.setAttribute(kunci, nilai === true ? "" : nilai);
  }
  for (const a of anak.flat(Infinity)) {
    if (a === null || a === undefined || a === false || a === "") continue;
    simpul.append(a instanceof Node ? a : document.createTextNode(String(a)));
  }
  return simpul;
}

const GAMBAR_IKON = {
  kanan: "M4 10h11M11 5.5 15.5 10 11 14.5",
  kiri: "M12.5 5 7.5 10l5 5",
  maju: "M7.5 5l5 5-5 5",
  silang: "M5 5l10 10M15 5 5 15",
};

function ikon(nama) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 20 20");
  svg.setAttribute("aria-hidden", "true");
  const jalur = document.createElementNS("http://www.w3.org/2000/svg", "path");
  jalur.setAttribute("d", GAMBAR_IKON[nama]);
  svg.append(jalur);
  return svg;
}

/* Kotak centang formulir: ada (centang biru), tidak (silang merah), kosong (belum diketahui). */
function centang(jenis, keterangan) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 16 16");
  svg.setAttribute("class", `centang centang-${jenis}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", keterangan);
  const kotak = document.createElementNS("http://www.w3.org/2000/svg", "rect");
  for (const [k, v] of Object.entries({ x: 1.5, y: 1.5, width: 13, height: 13, rx: 1.5 })) kotak.setAttribute(k, v);
  svg.append(kotak);
  const bentuk = { ada: "M4.2 8.4l2.6 2.6 5-6", tidak: "M4.8 4.8l6.4 6.4M11.2 4.8l-6.4 6.4" }[jenis];
  if (bentuk) {
    const jalur = document.createElementNS("http://www.w3.org/2000/svg", "path");
    jalur.setAttribute("d", bentuk);
    svg.append(jalur);
  }
  return svg;
}

function durasi(md) {
  if (md === null || md === undefined) return "";
  return md >= 1000 ? `${angka.format(md / 1000)} dtk` : `${angka.format(md)} md`;
}

function hurufBesarAwal(teks) {
  return teks ? teks.charAt(0).toUpperCase() + teks.slice(1) : teks;
}

/* "padi:HawarDariUjungAtauTepi" menjadi "hawar dari ujung atau tepi" bila labelnya tidak diketahui. */
function labelIstilah(istilah) {
  if (keadaan.label.has(istilah)) return keadaan.label.get(istilah);
  return String(istilah).replace(/^[a-z]+:/, "").replace(/([a-z0-9])([A-Z])/g, "$1 $2").toLowerCase();
}

function rule(id) { return el("span", { class: "rule" }, id); }
function istilah(nama) { return el("span", { class: "istilah" }, nama); }
function cap(teks, jenis) { return el("span", { class: `cap ${jenis ? "cap-" + jenis : ""}` }, teks); }

async function panggil(alamat, pilihan) {
  let jawab;
  try {
    const batas = typeof AbortSignal !== "undefined" && AbortSignal.timeout ? { signal: AbortSignal.timeout(BATAS_TUNGGU) } : {};
    jawab = await fetch(alamat, { ...batas, ...pilihan, headers: { ...KEPALA, ...(pilihan && pilihan.headers) } });
  } catch (asal) {
    const galat = new Error("Server tidak bisa dihubungi. Periksa sambungan internet perangkat ini dan apakah tautannya masih hidup.");
    galat.putus = true;
    galat.rinci = `${asal && asal.name}: ${asal && asal.message}`;
    throw galat;
  }
  let isi = null;
  try { isi = await jawab.json(); } catch (_) { /* bukan JSON */ }
  if (!jawab.ok) {
    const rinci = isi && isi.detail;
    const putus = KODE_PUTUS.has(jawab.status);
    const galat = new Error(typeof rinci === "string" ? rinci
      : putus ? `Tautan tidak tersambung ke komputer server (kode ${jawab.status}). Biasanya karena internet di komputer server putus.`
        : `Server menjawab galat ${jawab.status}.`);
    galat.kode = jawab.status;
    galat.putus = putus;
    throw galat;
  }
  return isi;
}

/* ------------------------------------------------------- penyorot Turtle/SPARQL */

const POLA_KODE = new RegExp([
  "(<[^>\\s]*>)",                                   // 1 IRI utuh, supaya # di dalamnya bukan komentar
  "(#[^\\n]*)",                                     // 2 komentar
  "(\"(?:[^\"\\\\\\n]|\\\\.)*\"|'(?:[^'\\\\\\n]|\\\\.)*')", // 3 teks
  "(\\?[A-Za-z_]\\w*)",                             // 4 variabel
  "(@prefix|\\b(?:PREFIX|SELECT|DISTINCT|WHERE|VALUES|FILTER|OPTIONAL|UNION|BIND|AS|ORDER BY|GROUP BY|DESC|ASC|COUNT|GROUP_CONCAT|EXISTS|NOT|IN|LIMIT)\\b)", // 5 kata kunci
  "(\\b[A-Za-z][\\w-]*:[A-Za-z_][\\w.-]*[\\w-]|\\b[A-Za-z][\\w-]*:(?=\\s))", // 6 nama berprefix
].join("|"), "g");

function kode(teks) {
  const pre = el("pre", { class: "kode", tabindex: "0" });
  const sumber = String(teks ?? "").replace(/\s+$/, "");
  let akhir = 0;
  for (const cocok of sumber.matchAll(POLA_KODE)) {
    if (cocok.index > akhir) pre.append(sumber.slice(akhir, cocok.index));
    const kelas = cocok[2] ? "k-ket" : cocok[3] ? "k-teks" : cocok[4] ? "k-var" : cocok[5] ? "k-kunci" : cocok[6] ? "k-nama" : null;
    pre.append(kelas ? el("span", { class: kelas }, cocok[0]) : cocok[0]);
    akhir = cocok.index + cocok[0].length;
  }
  if (akhir < sumber.length) pre.append(sumber.slice(akhir));
  return pre;
}

function mentah(judul, objek) {
  return el("details", { class: "mentah" }, el("summary", null, judul),
    el("pre", { class: "kode", tabindex: "0" }, JSON.stringify(objek, null, 2)));
}

function tabel(kolom, baris, pilihan = {}) {
  const kepala = el("tr", null, kolom.map((k) => el("th", { scope: "col" }, k.judul)));
  const badan = baris.map((b) => el("tr", null, kolom.map((k) => {
    const isi = k.isi ? k.isi(b) : b[k.kunci];
    return el("td", { class: k.kelas }, isi === undefined || isi === null || isi === "" ? el("span", { class: "sepi" }, "–") : isi);
  })));
  return el("div", { class: "tabel-bungkus", tabindex: "0", role: "region", "aria-label": pilihan.nama || "Tabel" },
    el("table", { class: "tabel" }, el("thead", null, kepala), el("tbody", null, badan)));
}

function sub(judul, ...isi) {
  return el("div", { class: "sub" }, judul ? el("h4", null, judul) : null, isi);
}

/* ------------------------------------------------------------- data per giliran */

function langkah(giliran, kunci) {
  const l = (giliran.langkah || []).find((x) => x.kunci === kunci);
  return l ? l.data || {} : {};
}

function kumpulkanLabel(giliran) {
  const catat = (b) => { if (b && b.istilah && b.label) keadaan.label.set(b.istilah, b.label); };
  for (const p of langkah(giliran, "agen_db").pertukaran || []) {
    if (Array.isArray(p.jawaban)) p.jawaban.forEach(catat);
  }
  for (const r of langkah(giliran, "keputusan").penilaian_rule || []) {
    for (const s of r.syarat || []) if (s.butir && s.label) keadaan.label.set(s.butir, s.label);
  }
}

function gejalaTercatat(giliran) {
  return (langkah(giliran, "memori").fakta || [])
    .filter((f) => f.properti === "padi:mencatatGejala")
    .map((f) => labelIstilah(f.nilai));
}

/* ----------------------------------------------------------------- lembar: bait */

function garisTitik(kiri, kanan, kelas) {
  return el("div", { class: `titik ${kelas || ""}` }, el("span", null, kiri), el("i", { "aria-hidden": "true" }), el("span", null, kanan));
}

function daftarTanda(butir) {
  const hasil = [];
  butir.forEach((b, i) => { if (i) hasil.push(", "); hasil.push(el("mark", null, b)); });
  return hasil;
}

function isiBalasan(giliran, baru) {
  const jawaban = giliran.jawaban || {};
  const gejala = gejalaTercatat(giliran);
  const kelasTitik = baru ? "titik-baru" : "";
  // Ingatan sesi: gejala ditandai, keterangan lain (fase, hasil uji, angka) menyusul sebagai teks.
  const lain = (jawaban.tercatat || []).filter((t) => t.jenis !== "gejala").map((t) => t.label);
  const kiri = gejala.length ? ["Tercatat: ", daftarTanda(gejala), lain.length ? `, ${lain.join(", ")}` : null]
    : lain.length ? `Tercatat: ${lain.join(", ")}` : "Belum ada yang tercatat";
  const bagian = [];

  if (jawaban.jenis === "rekomendasi") {
    const inferensi = langkah(giliran, "inferensi");
    const ringkasan = inferensi.ringkasan || {};
    bagian.push(garisTitik(kiri, cap("determinasi", "penuh"), kelasTitik));
    bagian.push(el("h2", { class: "determinasi" }, (jawaban.dugaan || []).map((d) => d.label).join(" dan ") || "Dugaan"));
    const patogen = (ringkasan.patogen || []).map((p) => p.label).join(", ");
    if (patogen) bagian.push(el("p", { class: "patogen" }, patogen));

    const dasar = (inferensi.rule_terpicu || []).filter((r) => r.strata === "L2");
    if (dasar.length) {
      bagian.push(el("h3", null, "Dasar dugaan"));
      bagian.push(el("ul", { class: "dasar" }, dasar.map((r) => el("li", null, rule(r.id), el("span", null, r.nama),
        r.status_sumber && r.status_sumber !== "bersumber" ? cap(r.status_sumber, "stabilo") : null))));
    }
    const keparahan = [];
    if (ringkasan.keparahan_hdb !== null && ringkasan.keparahan_hdb !== undefined) {
      keparahan.push(`Keparahan hawar daun bakteri ${angka.format(ringkasan.keparahan_hdb)}%.`);
    }
    if ((ringkasan.status || []).length) {
      const [min, maks] = ringkasan.tambahan_kehilangan_hasil || [];
      keparahan.push(`Status: ${ringkasan.status[0].label}` + (min !== null && min !== undefined
        ? `; perkiraan tambahan kehilangan hasil ${min} sampai ${maks}%.` : "."));
    }
    if (keparahan.length) bagian.push(el("p", { class: "baca", style: "margin-top:0.75rem" }, keparahan.join(" ")));

    const rinci = new Map();
    for (const q of langkah(giliran, "kueri").kueri || []) {
      if (q.nama === "keterangan_tindakan") for (const b of q.baris) rinci.set(b.tindakan, b);
    }
    if ((jawaban.rekomendasi || []).length) {
      bagian.push(el("h3", null, "Anjuran"));
      bagian.push(el("ul", { class: "anjuran" }, jawaban.rekomendasi.map((r) => {
        const k = rinci.get(`padi:${r.istilah}`) || {};
        return el("li", null,
          el("span", { class: "nama" }, r.label, k.kimia === "true" ? [" ", cap("kimia")] : null),
          k.keterangan ? el("span", { class: "ket" }, k.keterangan) : null,
          k.sumber ? el("span", { class: "asal" }, `Sumber: ${k.sumber}`) : null);
      })));
    }
    if ((jawaban.alert || []).length) {
      bagian.push(el("h3", null, "Perhatian"));
      bagian.push(el("ul", { class: "perhatian" }, jawaban.alert.map((a) => el("li", null, a.keterangan || a.label))));
    }
  } else {
    const tanya = jawaban.pertanyaan || {};
    const kanan = tanya.untuk_rule ? ["periksa ", rule(tanya.untuk_rule)]
      : tanya.asal === "parser" ? "memastikan gejala"
      : tanya.jenis === "selesai" ? "tidak ada rule terpenuhi" : tanya.jenis === "pembuka" ? "perlu cerita gejala" : "bertanya lagi";
    bagian.push(garisTitik(kiri, kanan, kelasTitik));
    const pecah = /^(.*?\?)\s*\((.*)\)\s*$/s.exec(tanya.teks || "");
    if (tanya.jenis === "gejala" && pecah) {
      bagian.push(el("p", { class: "tanya" }, pecah[1]));
      bagian.push(el("p", { class: "tanya-ket" }, pecah[2]));
    } else if (tanya.jenis === "gejala" || tanya.jenis === "fase") {
      bagian.push(el("p", { class: "tanya" }, tanya.teks));
    } else {
      bagian.push(el("p", { class: "baca" }, tanya.teks || jawaban.teks || ""));
    }
  }
  return bagian;
}

const JAWAB_CEPAT = {
  gejala: [["Ya, terlihat", "ya"], ["Tidak terlihat", "tidak"]],
  uji_lendir: [["Air menjadi keruh", "hasil uji lendir: air menjadi keruh"], ["Air tetap jernih", "hasil uji lendir: air tetap jernih"]],
  fase: [["Bibit", "fase bibit"], ["Anakan", "fase anakan"], ["Bunting", "fase bunting"], ["Keluar malai", "fase keluar malai"]],
};

function buatBait(giliran, { baru = false } = {}) {
  const masukan = giliran.masukan || {};
  const terakhir = giliran.nomor === keadaan.giliran.length;
  const tanya = (giliran.jawaban || {}).pertanyaan;
  const cepat = terakhir && giliran.jawaban && giliran.jawaban.jenis === "pertanyaan" && tanya ? JAWAB_CEPAT[tanya.jenis] : null;

  return el("article", { class: "bait", id: `bait-${giliran.nomor}`, data: { nomor: giliran.nomor },
    "aria-current": giliran.nomor === keadaan.terpilih ? "true" : null, "aria-label": `Giliran ${giliran.nomor}` },
    el("div", { class: "bait-nomor" }, el("span", null, giliran.nomor)),
    el("div", { class: "bait-badan" },
      el("div", { class: "amatan" },
        el("p", { class: "amatan-label" }, "Pengamatan pengguna"),
        masukan.teks ? el("p", { class: "amatan-teks" }, masukan.teks) : el("p", { class: "amatan-teks sepi" }, "(hanya gambar)"),
        (masukan.gambar || []).length ? el("div", { class: "amatan-gambar" }, masukan.gambar.map((g, i) =>
          el("img", { src: g.url, alt: `Foto lampiran ${i + 1} pada giliran ${giliran.nomor}`, loading: "lazy" }))) : null),
      el("div", { class: "balasan" }, isiBalasan(giliran, baru),
        cepat ? el("div", { class: "jawab-cepat", style: "margin-top:0.875rem" }, cepat.map(([tulisan, kirimkan]) =>
          el("button", { type: "button", class: "tombol", onclick: () => kirim(kirimkan, []) }, tulisan))) : null),
      el("footer", { class: "bait-kaki" },
        el("span", null, `parser ${giliran.mode_parser}`),
        el("span", null, durasi(giliran.durasi_ms)),
        el("button", { type: "button", class: "taut", onclick: () => pilihGiliran(giliran.nomor, true) },
          "Jejak 8 langkah", ikon("kanan")))));
}

function buatPembuka() {
  const s = keadaan.status;
  const jumlahRule = s ? s.rules : 40;
  return el("div", { class: "pembuka" },
    el("h2", null, "Ceritakan apa yang terlihat pada daun."),
    el("p", null, "Tulis gejalanya dengan kata sehari-hari, atau lampirkan foto daun. Sistem menduga penyakitnya dan memberi ",
      "anjuran pengendalian, atau bertanya lagi bila keterangannya belum cukup."),
    el("h3", null, "Coba salah satu pengamatan ini"),
    el("div", { class: "contoh" }, CONTOH.map((teks, i) =>
      el("button", { type: "button", onclick: () => kirim(teks, []) },
        el("span", { class: "huruf-bait", "aria-hidden": "true" }, `${"abc"[i]}.`), el("span", null, teks),
        el("span", { class: "arah" }, "kirim")))),
    el("ul", { class: "cakupan" },
      el("li", null, `Cakupan: 10 penyakit daun padi, 26 gejala, ${jumlahRule} rule.`),
      el("li", null, "Rule disusun dari sumber tertulis dan belum divalidasi pakar."),
      el("li", null, "Model bahasa hanya mengubah masukan menjadi fakta pengamatan. Dugaan dan anjuran dihasilkan rule, ",
        "dan tiap giliran bisa ditelusuri delapan langkahnya.")));
}

function gambarLembar() {
  const wadah = $("giliran");
  wadah.replaceChildren(keadaan.giliran.length ? el("div", null, keadaan.giliran.map((g) => buatBait(g))) : buatPembuka());
}

function gulungKeBawah() {
  const g = $("gulung");
  requestAnimationFrame(() => { g.scrollTop = g.scrollHeight; });
}

/* ------------------------------------------------------------------ jejak bukti */

function isiMasukan(d) {
  return [
    sub("Teks", d.teks ? el("p", { class: "kutipan" }, d.teks) : el("p", { class: "sepi" }, "Tidak ada teks.")),
    sub("Gambar", (d.gambar || []).length
      ? el("div", { class: "amatan-gambar" }, d.gambar.map((g, i) => el("a", { href: g.url, target: "_blank", rel: "noopener" },
        el("img", { src: g.url, alt: `Gambar ${i + 1}: ${g.nama}`, loading: "lazy" }))))
      : el("p", { class: "sepi" }, "Tidak ada gambar.")),
  ];
}

function isiParser(d) {
  const pakai = d.pemakaian;
  const hasil = [el("dl", { class: "kv" },
    el("dt", null, "Mode"), el("dd", null,
      d.mode === "LLM" ? cap("LLM", "biru") : d.mode === "jawaban langsung" ? cap("jawaban langsung") : cap("kata kunci", "stabilo"),
      d.mode === "jawaban langsung" ? " ya atau tidak atas pertanyaan sistem, dicatat tanpa model bahasa"
        : d.mode !== "LLM" ? " cadangan tanpa model bahasa, hanya membaca teks" : null),
    d.ingatan_dikirim ? [el("dt", null, "Ingatan"), el("dd", null,
      `${d.ingatan_dikirim.pesan_sebelumnya} pesan sebelumnya, ${d.ingatan_dikirim.foto_sebelumnya} foto lama, dan `,
      `${d.ingatan_dikirim.fakta_tersimpan} fakta tersimpan ikut dikirim ke model`)] : null,
    d.model ? [el("dt", null, "Model"), el("dd", null, el("span", { class: "istilah" }, d.model), d.penyedia ? ` lewat ${d.penyedia}` : null)] : null,
    pakai ? [el("dt", null, "Pemakaian"), el("dd", null,
      `${pakai.permintaan} permintaan, ${angka.format(pakai.token_masuk)} token masuk, ${angka.format(pakai.token_keluar)} token keluar`)] : null)];
  if (d.galat_llm) hasil.push(el("p", { class: "catatan catatan-merah" }, `Parser LLM gagal: ${d.galat_llm} Giliran ini memakai mode kata kunci.`));
  if (d.mode === "LLM") {
    hasil.push(el("p", { class: "catatan" }, "Model hanya mencatat apa yang terlihat atau dikatakan. Ia tidak mendiagnosis, dan setiap istilah ",
      "yang dipakainya dipastikan dulu ke agen DB (langkah 3)."));
  }
  if ((d.usulan || []).length) {
    hasil.push(sub("Istilah yang diusulkan dari teks", tabel([
      { judul: "Istilah", isi: (b) => istilah(b.istilah) },
      { judul: "Dari frasa", kunci: "dari_frasa" },
      { judul: "Skor", kunci: "skor", kelas: "angka rapat" },
    ], d.usulan, { nama: "Istilah usulan" })));
  }
  hasil.push(sub("ABox usulan (Turtle)", kode(d.abox_usulan)));
  if ((d.gejala_tidak_ada || []).length) {
    hasil.push(sub("Gejala yang dinyatakan tidak ada", el("div", { class: "pt-jawab" },
      d.gejala_tidak_ada.map((g) => el("div", { class: "butir" }, centang("tidak", "tidak ada"), istilah(g))))));
  }
  if ((d.perlu_dipastikan || []).length) {
    hasil.push(sub("Gejala yang belum pasti, akan dipastikan ke pengguna", el("div", { class: "pt-jawab" },
      d.perlu_dipastikan.map((g) => el("div", { class: "butir" }, centang("belum", "belum diketahui"), istilah(g))))));
  }
  if ((d.catatan || []).length) hasil.push(sub("Catatan parser", d.catatan.map((c) => el("p", { class: "catatan" }, c))));
  return hasil;
}

function ringkasJawaban(p) {
  const j = p.jawaban;
  if (p.aksi === "tanya_istilah" && Array.isArray(j)) {
    return j.map((b) => el("div", { class: "butir" }, centang(b.ada ? "ada" : "tidak", b.ada ? "ada" : "tidak ada"),
      el("span", null, istilah(b.istilah), " ",
        el("small", null, b.ada ? [b.jenis, b.label ? ` · ${b.label}` : ""].join("")
          : "tidak ada di basis data" + ((b.saran || []).length ? `; saran: ${b.saran.join(", ")}` : "")))));
  }
  if (p.aksi === "cari_istilah" && Array.isArray(j)) {
    if (!j.length) return [el("p", { class: "sepi" }, "Tidak ada istilah yang mendekati.")];
    return j.map((b) => el("div", { class: "butir" }, el("span", null, istilah(b.istilah), " ",
      el("small", null, [b.jenis, b.label].filter(Boolean).join(" · ")))));
  }
  if (p.aksi === "skema_masukan" && j) {
    return [el("p", null, `${(j.kelas_kasus || []).length} kelas kasus dan ${(j.properti_masukan || []).length} properti masukan dikembalikan.`)];
  }
  if (p.aksi === "daftar_individu" && Array.isArray(j)) {
    return [el("p", null, `${j.length} individu dikembalikan.`)];
  }
  if (p.aksi === "periksa_abox" && j) {
    const masalah = [...(j.tidak_dikenal || []).map((t) => `Istilah tidak dikenal: ${t.istilah} (${t.triple})`),
      ...(j.pelanggaran || []).map((t) => t.pesan)];
    return [el("div", { class: "butir" }, j.valid ? cap("diterima", "biru") : cap("ditolak", "merah"),
      el("span", null, `${j.jumlah_triple} triple diperiksa`)),
      ...masalah.map((m) => el("div", { class: "butir" }, centang("tidak", "masalah"), el("span", null, m))),
      ...(j.peringatan || []).map((t) => el("p", { class: "peringatan" }, el("b", null, "Peringatan. "), typeof t === "string" ? t : t.pesan || JSON.stringify(t)))];
  }
  return [];
}

function ringkasPermintaan(p) {
  const q = p.permintaan || {};
  if (q.istilah) return ["istilah: ", q.istilah.map((i, n) => [n ? ", " : "", istilah(i)])];
  if (q.frasa !== undefined) return `frasa: “${q.frasa}”`;
  if (q.kelas) return ["kelas: ", istilah(q.kelas)];
  if (q.turtle) return `ABox, ${q.turtle.trim().split("\n").length} baris Turtle`;
  return "tanpa argumen";
}

function isiAgenDb(d) {
  const tukar = d.pertukaran || [];
  return [
    el("dl", { class: "kv" },
      el("dt", null, "Sumber agen"), el("dd", null, d.sumber_agen === "graphdb" ? "GraphDB" : "berkas TTL"),
      el("dt", null, "ABox giliran ini"), el("dd", null, d.abox_diterima ? cap("diterima", "biru") : cap("ditolak", "merah"))),
    sub(["Pertukaran ", el("small", null, `${tukar.length} kali`)], el("ol", { class: "pertukaran" }, tukar.map((p) =>
      el("li", null,
        el("div", { class: "pt-kepala" }, el("span", { class: "no" }, p.urutan),
          el("span", { class: "arah" }, `${p.dari} bertanya ke agen DB`), el("span", { class: "aksi kode-baris" }, p.aksi),
          el("span", { class: "langkah-durasi" }, durasi(p.durasi_ms))),
        el("div", { class: "pt-tanya" }, ringkasPermintaan(p)),
        el("div", { class: "pt-jawab" }, ringkasJawaban(p)),
        mentah("Permintaan dan jawaban lengkap", { permintaan: p.permintaan, jawaban: p.jawaban }))))),
    sub("Fakta baru yang masuk memori", (d.fakta_baru || []).length ? tabelFakta(d.fakta_baru, false)
      : el("p", { class: "sepi" }, "Tidak ada fakta baru pada giliran ini.")),
  ];
}

function tabelFakta(fakta, denganGiliran) {
  const kolom = [
    { judul: "Subjek", isi: (b) => istilah(b.subjek), kelas: "rapat" },
    { judul: "Properti", isi: (b) => istilah(b.properti) },
    { judul: "Nilai", isi: (b) => istilah(b.nilai) },
  ];
  if (denganGiliran) kolom.push({ judul: "Giliran", kunci: "giliran", kelas: "angka rapat" });
  return tabel(kolom, fakta, { nama: "Fakta" });
}

function isiKueri(d) {
  const daftar = d.kueri || [];
  if (!daftar.length) return [el("p", { class: "sepi" }, "Tidak ada kueri: belum ada butir yang diketahui untuk ditanyakan ke basis data.")];
  return daftar.map((q) => el("div", { class: "kueri" },
    el("div", { class: "kueri-kepala" }, el("b", null, q.nama),
      el("span", { class: "langkah-durasi" }, `${q.jumlah_baris} baris · ${durasi(q.durasi_ms)} · sumber ${q.sumber === "graphdb" ? "GraphDB" : "berkas TTL"}`)),
    el("p", { class: "kueri-tujuan" }, q.tujuan),
    q.galat ? el("p", { class: "catatan catatan-merah" }, q.galat) : null,
    kode(q.sparql),
    q.baris.length ? tabel(q.kolom.map((k) => ({ judul: k, isi: (b) => /^[a-z]+:\S+$/.test(b[k] || "") ? istilah(b[k]) : b[k], kelas: /penjelasan|keterangan|sumber|gejala_cocok/.test(k) ? "lebar" : "" })), q.baris, { nama: `Keluaran ${q.nama}` })
      : el("p", { class: "sepi" }, "Kueri tidak mengembalikan baris.")));
}

/* Teks pohon dari engine: "- fakta  [asal]" per simpul, "karena RULE (nama); sumber: ..." di bawahnya. */
function uraiPohon(teks) {
  const akar = { anak: [] };
  const tumpukan = [{ lekuk: -1, simpul: akar }];
  for (const baris of String(teks).split("\n")) {
    const lekuk = baris.length - baris.trimStart().length;
    const isi = baris.trim();
    if (!isi) continue;
    if (isi.startsWith("- ")) {
      const cocok = /^(.*?)\s{2}\[(.+)\]$/.exec(isi.slice(2));
      const simpul = { fakta: cocok ? cocok[1] : isi.slice(2), asal: cocok ? cocok[2] : null, sebab: [], anak: [] };
      while (tumpukan[tumpukan.length - 1].lekuk >= lekuk) tumpukan.pop();
      tumpukan[tumpukan.length - 1].simpul.anak.push(simpul);
      tumpukan.push({ lekuk, simpul });
    } else if (isi.startsWith("karena ")) {
      const cocok = /^karena (\S+) \((.*)\); sumber: (.*)$/.exec(isi);
      const pemilik = [...tumpukan].reverse().find((t) => t.lekuk < lekuk && t.simpul !== akar);
      if (pemilik) pemilik.simpul.sebab.push(cocok ? { rule: cocok[1], nama: cocok[2], sumber: cocok[3] } : { teks: isi });
    }
  }
  return akar.anak;
}

function gambarSimpul(s) {
  const dariKasus = s.asal === "fakta kasus";
  return el("li", null,
    el("div", { class: "simpul" }, dariKasus ? el("mark", null, s.fakta) : s.fakta,
      s.asal ? el("span", { class: "asal" }, s.asal) : null),
    s.sebab.map((b) => el("div", { class: "sebab" }, b.teks ? b.teks
      : ["karena ", rule(b.rule), el("span", null, b.nama), el("span", { class: "sumber" }, `sumber: ${b.sumber}`)])),
    s.anak.length ? el("ul", null, s.anak.map(gambarSimpul)) : null);
}

function isiInferensi(d) {
  const terpicu = d.rule_terpicu || [];
  const pohon = (d.pohon_alasan || []).flatMap(uraiPohon);
  const p = d.penjelasan;
  return [
    p && window.Telusur ? sub("Tingkat tindakan", Telusur.panelTingkat(p.tingkat, (p.ringkasan || {}).alert)) : null,
    p && window.Telusur ? sub("Diagnosis banding", Telusur.diferensial(p.diferensial)) : null,
    p && window.Telusur ? sub("Penjelasan", Telusur.penjelasan(p)) : null,
    sub(["Rule yang terpicu ", el("small", null, `${terpicu.length}`)], terpicu.length ? tabel([
      { judul: "Rule", isi: (b) => rule(b.id), kelas: "rapat" },
      { judul: "Strata", kunci: "strata", kelas: "rapat" },
      { judul: "Nama", kunci: "nama" },
      { judul: "Sumber", kunci: "sumber", kelas: "lebar" },
      { judul: "Status sumber", isi: (b) => b.status_sumber === "bersumber" ? b.status_sumber : cap(b.status_sumber, "stabilo"), kelas: "rapat" },
    ], terpicu, { nama: "Rule terpicu" }) : el("p", { class: "sepi" }, "Belum ada rule yang terpicu dari fakta yang ada.")),
    pohon.length ? sub("Pohon alasan", el("p", { class: "sepi" }, "Yang distabilo adalah fakta dari pengguna; sisanya diturunkan rule."),
      el("ul", { class: "pohon" }, pohon.map(gambarSimpul))) : null,
    (d.fakta_turunan || []).length ? sub(["Fakta turunan ", el("small", null, `${d.fakta_turunan.length}`)], tabel([
      { judul: "Fakta", kunci: "fakta" },
      { judul: "Dari rule", isi: (b) => String(b.rule).split(", ").map((r, i) => [i ? " " : "", rule(r)]), kelas: "rapat" },
    ], d.fakta_turunan, { nama: "Fakta turunan" })) : null,
    mentah("Ringkasan hasil engine", d.ringkasan),
  ];
}

const CAP_STATUS = { terpicu: "penuh", parsial: "", gugur: "coret", batal: "merah" };
const NAMA_JENIS = { semua: "Wajib semua", salah_satu: "Salah satu cukup", menolak: "Membatalkan bila ada" };

function isiKeputusan(d) {
  const tanya = d.pertanyaan;
  const nilai = d.penilaian_rule || [];
  return [
    el("dl", { class: "kv" },
      el("dt", null, "Keputusan"), el("dd", null, d.jenis === "rekomendasi" ? cap("cukup untuk anjuran", "biru") : cap("bertanya lagi", "stabilo")),
      el("dt", null, "Alasan"), el("dd", null, d.alasan),
      tanya ? [el("dt", null, "Pertanyaan"), el("dd", null, tanya.teks)] : null,
      tanya && tanya.istilah ? [el("dt", null, "Butir ditanyakan"), el("dd", null, istilah(tanya.istilah))] : null),
    sub(["Penilaian rule terkait ", el("small", null, `${nilai.length}`)], nilai.length ? el("ul", { class: "nilai" }, nilai.map((r) => {
      const kelompok = ["semua", "salah_satu", "menolak"].map((j) => [j, (r.syarat || []).filter((s) => s.jenis === j)]).filter(([, s]) => s.length);
      return el("li", null,
        el("div", { class: "nilai-kepala" }, rule(r.id), el("span", { class: "nama" }, r.nama), cap(r.status, CAP_STATUS[r.status]),
          r.status === "parsial" ? el("span", { class: "skor" }, `skor ${angka.format(r.skor)}`) : null),
        el("div", { class: "syarat" }, kelompok.map(([jenis, daftar]) => [
          el("div", { class: "syarat-jenis" }, NAMA_JENIS[jenis]),
          daftar.map((s) => el("div", { class: "butir" },
            centang(s.keadaan === "ada" ? "ada" : s.keadaan === "tidak ada" ? "tidak" : "kosong", s.keadaan),
            el("span", null, s.label || labelIstilah(s.butir), " ", el("small", null, s.keadaan)))),
        ])),
        r.sebab ? el("p", { class: "sepi" }, r.sebab) : null,
        el("p", { class: "sepi" }, `Sumber: ${r.sumber}`));
    })) : el("p", { class: "sepi" }, "Belum ada rule yang syaratnya menyebut hal yang sudah diketahui.")),
  ];
}

function isiJawaban(d) {
  return [
    el("dl", { class: "kv" }, el("dt", null, "Jenis"), el("dd", null, d.jenis === "rekomendasi" ? cap("anjuran", "biru") : cap("pertanyaan", "stabilo"))),
    sub("Teks yang dikirim ke pengguna", el("p", { class: "kutipan" }, d.teks)),
    el("p", { class: "catatan" }, "Teks ini disusun dari hasil rule dan keluaran kueri, bukan ditulis model bahasa."),
  ];
}

function isiMemori(d) {
  const fakta = (d.fakta || []).filter((f) => f.properti !== "a");
  const simpul = d.kesimpulan || {};
  return [
    sub(["Fakta kasus ", el("small", null, `${fakta.length}`)], fakta.length ? tabelFakta(fakta, true) : el("p", { class: "sepi" }, "Belum ada fakta.")),
    sub("Gejala yang dinyatakan tidak ada", (d.gejala_tidak_ada || []).length
      ? el("div", { class: "pt-jawab" }, d.gejala_tidak_ada.map((g) => el("div", { class: "butir" }, centang("tidak", "tidak ada"),
        el("span", null, istilah(g.istilah), " ", el("small", null, `giliran ${g.giliran}`)))))
      : el("p", { class: "sepi" }, "Tidak ada.")),
    sub("Sudah ditanyakan", (d.sudah_ditanyakan || []).length
      ? el("p", null, d.sudah_ditanyakan.map((i, n) => [n ? ", " : "", istilah(i)])) : el("p", { class: "sepi" }, "Belum ada.")),
    sub("Calon gejala dari parser yang belum dipastikan", (d.calon_gejala || []).length
      ? el("p", null, d.calon_gejala.map((i, n) => [n ? ", " : "", istilah(i)])) : el("p", { class: "sepi" }, "Tidak ada.")),
    sub("Kesimpulan sementara", el("dl", { class: "kv" },
      el("dt", null, "Dugaan"), el("dd", null, (simpul.dugaan || []).join(", ") || el("span", { class: "sepi" }, "belum ada")),
      el("dt", null, "Anjuran"), el("dd", null, (simpul.rekomendasi || []).join(", ") || el("span", { class: "sepi" }, "belum ada")),
      el("dt", null, "Perhatian"), el("dd", null, (simpul.alert || []).join(", ") || el("span", { class: "sepi" }, "tidak ada")))),
    el("details", { class: "mentah" }, el("summary", null, "Memori sebagai Turtle"), kode(d.turtle)),
    mentah(`Catatan percakapan (${(d.percakapan || []).length} pesan) dan kueri (${(d.kueri || []).length})`, { percakapan: d.percakapan, kueri: d.kueri }),
  ];
}

const ISI_LANGKAH = {
  masukan: isiMasukan, parser: isiParser, agen_db: isiAgenDb, kueri: isiKueri,
  inferensi: isiInferensi, keputusan: isiKeputusan, jawaban: isiJawaban, memori: isiMemori,
};

let pengamat = null;

function gambarJejak() {
  const kepala = $("jejak-kepala");
  const isi = $("jejak-isi");
  const giliran = keadaan.giliran.find((g) => g.nomor === keadaan.terpilih);
  if (pengamat) pengamat.disconnect();
  $("lencana-jejak").textContent = giliran ? `giliran ${giliran.nomor}` : "";

  if (!giliran) {
    kepala.replaceChildren(el("div", { class: "jejak-atas" }, el("h2", null, "Jejak bukti")));
    isi.replaceChildren(el("div", { class: "jejak-kosong" },
      el("h3", null, "Belum ada giliran untuk ditelusuri."),
      el("p", null, "Setelah pengamatan pertama dikirim, delapan langkah yang dilewatinya tampil di sini beserta buktinya:"),
      el("ol", null, ["masukan pengguna", "ABox yang disusun parser", "tanya jawab parser dengan agen basis data", "kueri SPARQL dan keluarannya",
        "rule yang terpicu dan pohon alasannya", "keputusan: anjuran atau pertanyaan berikutnya", "jawaban ke pengguna", "isi memori sesi"]
        .map((t) => el("li", null, t)))));
    return;
  }

  const jumlah = keadaan.giliran.length;
  kepala.replaceChildren(
    el("div", { class: "jejak-atas" },
      el("h2", null, "Jejak bukti"),
      el("button", { type: "button", class: "tombol-ikon", "aria-label": "Giliran sebelumnya", disabled: giliran.nomor <= 1,
        onclick: () => pilihGiliran(giliran.nomor - 1) }, ikon("kiri")),
      el("span", { class: "posisi" }, `Giliran ${giliran.nomor} dari ${jumlah}`),
      el("button", { type: "button", class: "tombol-ikon", "aria-label": "Giliran berikutnya", disabled: giliran.nomor >= jumlah,
        onclick: () => pilihGiliran(giliran.nomor + 1) }, ikon("maju"))),
    el("nav", { class: "indeks", "aria-label": "Delapan langkah" }, giliran.langkah.map((l, i) =>
      el("button", { type: "button", data: { tuju: l.kunci }, onclick: () => {
        const tuju = $(`l-${l.kunci}`);
        if (tuju) tuju.scrollIntoView({ behavior: "smooth", block: "start" });
      } }, el("b", null, i + 1), NAMA_LANGKAH[l.kunci] || l.judul))));

  isi.replaceChildren(...giliran.langkah.map((l, i) => {
    let badan;
    try { badan = (ISI_LANGKAH[l.kunci] || ((d) => [mentah("Data", d)]))(l.data || {}); }
    catch (galat) { badan = [el("p", { class: "catatan catatan-merah" }, `Langkah ini tidak bisa ditampilkan: ${galat.message}`), mentah("Data mentah", l.data)]; }
    return el("section", { class: "langkah", id: `l-${l.kunci}`, "aria-labelledby": `j-${l.kunci}` },
      el("header", { class: "langkah-kepala" },
        el("span", { class: "langkah-no", "aria-hidden": "true" }, i + 1),
        el("h3", { id: `j-${l.kunci}` }, l.judul),
        el("span", { class: "langkah-durasi" }, durasi(l.durasi_ms)),
        el("p", { class: "langkah-ringkas" }, l.ringkas)),
      el("div", { class: "langkah-badan" }, badan));
  }));
  $("jejak-gulung").scrollTop = 0;

  const tombol = new Map([...kepala.querySelectorAll(".indeks button")].map((b) => [b.dataset.tuju, b]));
  const tandai = (kunci) => tombol.forEach((b, k) => {
    if (k === kunci) { b.setAttribute("aria-current", "true"); b.scrollIntoView({ block: "nearest", inline: "nearest" }); }
    else b.removeAttribute("aria-current");
  });
  tandai(giliran.langkah[0].kunci);
  if ("IntersectionObserver" in window) {
    pengamat = new IntersectionObserver((masuk) => {
      const terlihat = masuk.filter((m) => m.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
      if (terlihat) tandai(terlihat.target.id.slice(2));
    }, { root: $("jejak-gulung"), rootMargin: "0px 0px -70% 0px" });
    isi.querySelectorAll(".langkah").forEach((s) => pengamat.observe(s));
  }
}

function tampil(mana) {
  document.querySelector(".meja").dataset.tampil = mana;
  $("ke-lembar").setAttribute("aria-pressed", String(mana === "lembar"));
  $("ke-jejak").setAttribute("aria-pressed", String(mana === "jejak"));
}

function pilihGiliran(nomor, bukaJejak) {
  keadaan.terpilih = nomor;
  document.querySelectorAll(".bait").forEach((b) => {
    if (Number(b.dataset.nomor) === nomor) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
  });
  gambarJejak();
  if (bukaJejak && !layarLebar.matches) tampil("jejak");
}

/* ---------------------------------------------------------------------- status */

async function muatStatus() {
  try {
    const s = await panggil("/api/status");
    keadaan.status = s;
    const db = $("st-db");
    const pakaiGraphdb = s.basis_data.sumber === "graphdb";
    db.textContent = pakaiGraphdb ? `GraphDB · ${s.basis_data.repositori}` : "berkas TTL (GraphDB mati)";
    if (pakaiGraphdb) delete db.dataset.keadaan; else db.dataset.keadaan = "cadangan";
    const p = $("st-parser");
    p.textContent = s.parser.llm_tersedia
      ? `LLM · ${String(s.parser.model).split("/").pop()}${s.parser.penyedia === "openrouter" ? " lewat OpenRouter" : ""}`
      : "kata kunci (cadangan, tanpa LLM)";
    if (s.parser.llm_tersedia) delete p.dataset.keadaan; else p.dataset.keadaan = "cadangan";
    $("st-rule").textContent = `${s.rules}, belum divalidasi pakar`;
    if (!keadaan.giliran.length && !keadaan.sibuk) gambarLembar();
    aturKaki();
  } catch (galat) {
    $("st-db").textContent = "tidak terhubung";
    $("st-parser").textContent = "tidak terhubung";
    $("st-db").dataset.keadaan = "cadangan";
  }
}

/* ------------------------------------------------------------------ kolom tulis */

function aturKaki(teks, jenis) {
  const kaki = $("kaki");
  if (teks) { kaki.textContent = teks; kaki.dataset.jenis = jenis || ""; return; }
  kaki.dataset.jenis = "";
  const tanpaLlm = keadaan.status && !keadaan.status.parser.llm_tersedia;
  if (keadaan.lampiran.length && tanpaLlm) kaki.textContent = "Mode kata kunci tidak membaca gambar. Tulis juga gejalanya dengan kata-kata.";
  else kaki.textContent = layarSentuh.matches ? "Paling banyak 4 foto. Foto besar dikecilkan sebelum diunggah." : "Enter untuk mengirim, Shift+Enter untuk baris baru. Paling banyak 4 foto; foto besar dikecilkan sebelum diunggah.";
}

function gambarLampiran() {
  const wadah = $("lampiran");
  wadah.querySelectorAll("img").forEach((g) => URL.revokeObjectURL(g.src));
  wadah.hidden = !keadaan.lampiran.length;
  wadah.replaceChildren(...keadaan.lampiran.map((berkas, i) => el("figure", null,
    el("img", { src: URL.createObjectURL(berkas), alt: `Lampiran ${i + 1}: ${berkas.name}` }),
    el("button", { type: "button", "aria-label": `Buang lampiran ${berkas.name}`, onclick: () => {
      keadaan.lampiran.splice(i, 1); gambarLampiran(); aturKaki();
    } }, ikon("silang")))));
}

// Galat di peramban dikirim ke log server, supaya bisa didiagnosis tanpa memegang perangkatnya.
function catat(peristiwa, rincian) {
  try {
    fetch("/api/catatan-klien", {
      method: "POST", keepalive: true, headers: { ...KEPALA, "Content-Type": "application/json" },
      body: JSON.stringify({ peristiwa, rincian: String(rincian).slice(0, 380), agen: navigator.userAgent.slice(0, 190) }),
    }).catch(() => {});
  } catch (_) { /* pencatatan tidak boleh mengganggu alur */ }
}

// Di Android, berkas dari pemilih bisa berubah atau dicabut izin bacanya sebelum diunggah; unggahannya lalu
// gagal tanpa pernah sampai ke server. Isinya disalin ke memori begitu dipilih.
async function salin(berkas) {
  const isi = await (berkas.arrayBuffer ? berkas.arrayBuffer() : new Response(berkas).arrayBuffer());
  if (!isi.byteLength) throw new Error("berkas kosong");
  return new File([isi], berkas.name || "foto", { type: berkas.type });
}

// Foto kamera ponsel sering 3 sampai 10 MB. Dikecilkan di perangkat supaya unggahan cepat dan tahan sambungan lemah.
async function kecilkan(berkas) {
  if (berkas.type === "image/gif" || typeof createImageBitmap !== "function") return berkas;
  let bitmap;
  try { bitmap = await createImageBitmap(berkas, { imageOrientation: "from-image" }); } catch (_) { return berkas; }
  const skala = Math.min(1, SISI_TERPANJANG / Math.max(bitmap.width, bitmap.height));
  if (skala === 1 && berkas.size <= PERLU_DIKECILKAN) { bitmap.close(); return berkas; }
  const kanvas = document.createElement("canvas");
  kanvas.width = Math.max(1, Math.round(bitmap.width * skala));
  kanvas.height = Math.max(1, Math.round(bitmap.height * skala));
  const konteks = kanvas.getContext("2d");
  konteks.fillStyle = "#fff";
  konteks.fillRect(0, 0, kanvas.width, kanvas.height);
  konteks.drawImage(bitmap, 0, 0, kanvas.width, kanvas.height);
  bitmap.close();
  const gumpal = await new Promise((selesai) => kanvas.toBlob(selesai, "image/jpeg", 0.85));
  if (!gumpal || gumpal.size >= berkas.size) return berkas;
  return new File([gumpal], `${berkas.name.replace(/[.][^.]*$/, "")}.jpg`, { type: "image/jpeg" });
}

async function tambahLampiran(berkasBaru) {
  let pesan = "";
  let dikecilkan = 0;
  keadaan.menyiapkan += 1;
  aturKaki("Menyiapkan foto…");
  try {
    for (const asli of berkasBaru) {
      if (!TIPE_GAMBAR.includes(asli.type)) { pesan = `${asli.name} dilewati: hanya PNG, JPEG, WebP, atau GIF.`; continue; }
      if (keadaan.lampiran.length >= BATAS_GAMBAR) { pesan = "Paling banyak 4 foto per giliran; sisanya dilewati."; break; }
      let salinan;
      try { salinan = await salin(asli); }
      catch (galat) {
        pesan = `${asli.name || "Foto"} tidak bisa dibaca peramban ini. Pilih ulang fotonya; bila tetap gagal, buka tautan ini langsung di Chrome.`;
        catat("baca-foto-gagal", `${galat.name}: ${galat.message}; tipe=${asli.type}; ukuran=${asli.size}`);
        continue;
      }
      const berkas = await kecilkan(salinan);
      if (berkas.size > BATAS_UKURAN) { pesan = `${asli.name} dilewati: lebih dari 5 MB dan tidak bisa dikecilkan di perangkat ini.`; continue; }
      if (keadaan.lampiran.length >= BATAS_GAMBAR) { pesan = "Paling banyak 4 foto per giliran; sisanya dilewati."; break; }
      if (berkas !== salinan) dikecilkan += 1;
      keadaan.lampiran.push(berkas);
    }
  } finally {
    keadaan.menyiapkan -= 1;
  }
  gambarLampiran();
  if (pesan) aturKaki(pesan, "galat");
  else if (dikecilkan) aturKaki(`${dikecilkan} foto dikecilkan ke sisi terpanjang ${SISI_TERPANJANG} px sebelum diunggah.`);
  else aturKaki();
}

function aturSibuk(sibuk) {
  keadaan.sibuk = sibuk;
  $("kirim").disabled = sibuk;
  $("teks").disabled = sibuk;
  $("baru").disabled = sibuk;
  $("berkas").disabled = sibuk;
  $("berkas").closest("label").setAttribute("aria-disabled", String(sibuk));
  document.querySelectorAll(".jawab-cepat button, .contoh button").forEach((b) => { b.disabled = sibuk; });
}

function tinggiTeks() {
  const t = $("teks");
  t.style.height = "auto";
  t.style.height = `${Math.min(t.scrollHeight + 2, 160)}px`;
}

async function pastikanSesi() {
  if (keadaan.sesi) return keadaan.sesi;
  const sesi = await panggil("/api/sesi", { method: "POST" });
  keadaan.sesi = sesi.id;
  try { localStorage.setItem(KUNCI_SESI, sesi.id); } catch (_) { /* penyimpanan diblokir */ }
  return sesi.id;
}

async function kirim(teks, lampiran) {
  teks = (teks || "").trim();
  if (keadaan.sibuk || (!teks && !lampiran.length)) return;
  aturSibuk(true);
  tampil("lembar");

  const nomor = keadaan.giliran.length + 1;
  const wadah = $("giliran");
  if (!keadaan.giliran.length) wadah.replaceChildren(el("div", null));
  wadah.querySelectorAll(".jawab-cepat").forEach((j) => j.remove());
  const pratinjau = lampiran.map((b) => URL.createObjectURL(b));
  const hitung = el("span", null, "0 dtk");
  const keteranganBiasa = keadaan.status && keadaan.status.parser.llm_tersedia
    ? "Parser LLM bertanya ke agen basis data beberapa kali; biasanya 15 sampai 40 detik."
    : "Parser kata kunci; biasanya beberapa detik.";
  const keterangan = el("p", { class: "sepi" }, keteranganBiasa);
  const tunggu = el("article", { class: "bait", "aria-busy": "true", "aria-label": `Giliran ${nomor}, sedang diproses` },
    el("div", { class: "bait-nomor" }, el("span", null, nomor)),
    el("div", { class: "bait-badan" },
      el("div", { class: "amatan" }, el("p", { class: "amatan-label" }, "Pengamatan pengguna"),
        teks ? el("p", { class: "amatan-teks" }, teks) : el("p", { class: "amatan-teks sepi" }, "(hanya gambar)"),
        pratinjau.length ? el("div", { class: "amatan-gambar" }, pratinjau.map((u) => el("img", { src: u, alt: "Foto lampiran" }))) : null),
      el("div", { class: "menunggu", role: "status" },
        garisTitik("Menjalankan delapan langkah", hitung, "titik-jalan"),
        keterangan)));
  wadah.firstElementChild.append(tunggu);
  gulungKeBawah();
  const mulai = Date.now();
  const detak = setInterval(() => { hitung.textContent = `${Math.round((Date.now() - mulai) / 1000)} dtk`; }, 1000);

  // Kunci yang sama dikirim pada tiap percobaan, jadi server tidak menjalankan giliran ini dua kali.
  const kunci = window.crypto && crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
  const sekali = async () => {
    const id = await pastikanSesi();
    const isi = new FormData();
    isi.append("teks", teks);
    isi.append("kunci", kunci);
    lampiran.forEach((b) => isi.append("gambar", b, b.name));
    return panggil(`/api/sesi/${encodeURIComponent(id)}/pesan`, { method: "POST", body: isi });
  };
  const kirimkan = async () => {
    for (let coba = 1; ; coba += 1) {
      try { return await sekali(); }
      catch (galat) {
        if (galat.putus) {
          catat("kirim-gagal", `percobaan ${coba}; kode=${galat.kode || "-"}; ${galat.rinci || ""}; foto=${lampiran.map((b) => `${b.type}/${b.size}`).join(",") || "-"}`);
        }
        if (!galat.putus || coba >= PERCOBAAN) throw galat;
        const jeda = JEDA_ULANG[coba - 1];
        keterangan.textContent = `Sambungan terputus. Mencoba lagi dalam ${jeda / 1000} detik (percobaan ${coba + 1} dari ${PERCOBAAN}).`;
        await new Promise((selesai) => setTimeout(selesai, jeda));
        keterangan.textContent = `Mengirim ulang (percobaan ${coba + 1} dari ${PERCOBAAN}). ${keteranganBiasa}`;
      }
    }
  };

  try {
    let giliran;
    try { giliran = await kirimkan(); }
    catch (galat) {
      // Server dimulai ulang: sesi lama hilang dari memorinya. Mulai sesi baru sekali, lalu ulangi.
      if (galat.kode !== 404 || keadaan.giliran.length) throw galat;
      keadaan.sesi = null;
      giliran = await kirimkan();
    }
    kumpulkanLabel(giliran);
    keadaan.giliran.push(giliran);
    keadaan.terpilih = giliran.nomor;
    tunggu.replaceWith(buatBait(giliran, { baru: true }));
    pratinjau.forEach((u) => URL.revokeObjectURL(u));
    document.querySelectorAll(".bait").forEach((b) => { if (Number(b.dataset.nomor) !== giliran.nomor) b.removeAttribute("aria-current"); });
    gambarJejak();
    const bait = $(`bait-${giliran.nomor}`);
    requestAnimationFrame(() => bait.scrollIntoView({ behavior: "smooth", block: "start" }));
  } catch (galat) {
    const hilang = galat.kode === 404;
    let pesanGagal = `${galat.message}${galat.putus ? ` Sudah dicoba ${PERCOBAAN} kali.` : ""}`;
    if (galat.putus && !galat.kode) {
      // Bila permintaan kecil masih sampai, yang gagal adalah unggahannya, bukan tautannya.
      const terhubung = await panggil("/api/status").then(() => true, () => false);
      if (terhubung) {
        pesanGagal = lampiran.length
          ? `Server terhubung, tetapi kiriman dengan foto ini tidak sampai setelah ${PERCOBAAN} kali dicoba. Coba kirim teksnya dulu tanpa foto, atau pilih ulang fotonya.`
          : `Server terhubung, tetapi kiriman ini tidak sampai setelah ${PERCOBAAN} kali dicoba. Coba kirim lagi.`;
      }
    }
    tunggu.removeAttribute("aria-busy");
    tunggu.querySelector(".menunggu").replaceWith(el("div", { class: "galat", role: "alert" },
      hilang ? "Sesi ini sudah tidak ada di server (server dimulai ulang). Mulai konsultasi baru untuk melanjutkan." : `Giliran ini gagal: ${pesanGagal}`,
      el("button", { type: "button", class: "taut", onclick: () => {
        tunggu.remove();
        pratinjau.forEach((u) => URL.revokeObjectURL(u));
        if (!keadaan.giliran.length) gambarLembar();
        const t = $("teks"); t.value = teks; keadaan.lampiran = lampiran.slice(); gambarLampiran(); tinggiTeks(); t.focus();
      } }, "Tulis ulang")));
  } finally {
    clearInterval(detak);
    aturSibuk(false);
    aturKaki();
    if (!layarSentuh.matches) $("teks").focus();
  }
}

function kirimDariKolom() {
  const t = $("teks");
  const teks = t.value;
  const lampiran = keadaan.lampiran.slice();
  if (keadaan.menyiapkan) { aturKaki("Foto masih disiapkan. Tunggu sebentar, lalu kirim lagi.", "galat"); return; }
  if (!teks.trim() && !lampiran.length) { aturKaki("Tulis gejalanya atau lampirkan foto daun lebih dulu.", "galat"); t.focus(); return; }
  t.value = "";
  keadaan.lampiran = [];
  gambarLampiran();
  tinggiTeks();
  kirim(teks, lampiran);
}

function konsultasiBaru() {
  if (keadaan.sibuk) return;
  keadaan.sesi = null;
  keadaan.giliran = [];
  keadaan.terpilih = null;
  keadaan.label.clear();
  try { localStorage.removeItem(KUNCI_SESI); } catch (_) { /* abaikan */ }
  gambarLembar();
  gambarJejak();
  tampil("lembar");
  $("gulung").scrollTop = 0;
  if (!layarSentuh.matches) $("teks").focus();
}

async function pulihkanSesi() {
  let id = null;
  try { id = localStorage.getItem(KUNCI_SESI); } catch (_) { /* abaikan */ }
  if (!id) return;
  try {
    const sesi = await panggil(`/api/sesi/${encodeURIComponent(id)}`);
    if (keadaan.sibuk || keadaan.giliran.length) return;
    keadaan.sesi = sesi.id;
    keadaan.giliran = sesi.giliran || [];
    keadaan.giliran.forEach(kumpulkanLabel);
    keadaan.terpilih = keadaan.giliran.length ? keadaan.giliran[keadaan.giliran.length - 1].nomor : null;
    gambarLembar();
    gambarJejak();
    gulungKeBawah();
  } catch (_) {
    try { localStorage.removeItem(KUNCI_SESI); } catch (__) { /* abaikan */ }
  }
}

/* ----------------------------------------------------------------------- mulai */

$("tulis").addEventListener("submit", (kejadian) => { kejadian.preventDefault(); kirimDariKolom(); });
$("teks").addEventListener("input", () => { tinggiTeks(); if ($("kaki").dataset.jenis === "galat") aturKaki(); });
$("teks").addEventListener("keydown", (kejadian) => {
  if (kejadian.key === "Enter" && !kejadian.shiftKey && !kejadian.isComposing && !layarSentuh.matches) {
    kejadian.preventDefault();
    kirimDariKolom();
  }
});
$("teks").addEventListener("paste", (kejadian) => {
  const berkas = [...(kejadian.clipboardData ? kejadian.clipboardData.files : [])];
  if (berkas.length) { kejadian.preventDefault(); tambahLampiran(berkas); }
});
$("berkas").addEventListener("change", (kejadian) => {
  const pemilih = kejadian.target;
  tambahLampiran([...pemilih.files]).finally(() => { pemilih.value = ""; });
});
$("baru").addEventListener("click", konsultasiBaru);
$("ke-lembar").addEventListener("click", () => tampil("lembar"));
$("ke-jejak").addEventListener("click", () => tampil("jejak"));

gambarLembar();
gambarJejak();
aturKaki();
muatStatus();
pulihkanSesi();
