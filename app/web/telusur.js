/* Komponen bersama halaman penjelasan, bergaya buku kunci determinasi lapang:
   menu Jelajahi, jendela sembulan, kendali segmen, cincin ukur, lampu tindakan, kartu banding,
   graf alasan berjalur strata dengan putar ulang penalaran, dan linimasa rule.
   Semua di bawah window.Telusur. Semua teks dari server dipasang sebagai teks, bukan HTML. */
(function () {
  "use strict";

  const angka = new Intl.NumberFormat("id-ID", { maximumFractionDigits: 2 });
  const persen = new Intl.NumberFormat("id-ID", { style: "percent", maximumFractionDigits: 1 });
  const geraknyaDikurangi = window.matchMedia("(prefers-reduced-motion: reduce)");

  /* ------------------------------------------------------------- pembantu */

  function el(tag, atribut, ...anak) {
    const simpul = document.createElement(tag);
    for (const [kunci, nilai] of Object.entries(atribut || {})) {
      if (nilai === null || nilai === undefined || nilai === false) continue;
      if (kunci === "class") simpul.className = nilai;
      else if (kunci === "data") Object.assign(simpul.dataset, nilai);
      else if (kunci === "style") simpul.style.cssText = nilai;
      else if (kunci.startsWith("on")) simpul.addEventListener(kunci.slice(2), nilai);
      else simpul.setAttribute(kunci, nilai === true ? "" : nilai);
    }
    for (const a of anak.flat(Infinity)) {
      if (a === null || a === undefined || a === false || a === "") continue;
      simpul.append(a instanceof Node ? a : document.createTextNode(String(a)));
    }
    return simpul;
  }

  function svg(tag, atribut, ...anak) {
    const s = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(atribut || {})) s.setAttribute(k, v);
    for (const a of anak) if (a) s.append(a);
    return s;
  }

  const IKON = {
    konsultasi: "M5 15.5c6 0 10.5-3.6 11.5-10-6.2 0-10.6 3.2-11.5 10Zm0 0 6-6",
    kasus: "M7 3.5h6M6.5 5h-1A1.5 1.5 0 0 0 4 6.5v9A1.5 1.5 0 0 0 5.5 17h9a1.5 1.5 0 0 0 1.5-1.5v-9A1.5 1.5 0 0 0 14.5 5h-1M7.5 10l1.8 1.8L13 8.2",
    kb: "M4 4.5A1.5 1.5 0 0 1 5.5 3H16v12H5.5A1.5 1.5 0 0 0 4 16.5v-12Zm0 12A1.5 1.5 0 0 0 5.5 18H16M7.5 7h5M7.5 10h3.5",
    sparql: "M7 6 3.5 10 7 14M13 6l3.5 4L13 14M11.2 4.5 8.8 15.5",
    evaluasi: "M4 16V9M8.5 16V4.5M13 16v-5M17 16H3",
    tutup: "M5 5l10 10M15 5 5 15",
    kiri: "M12.5 5 7.5 10l5 5",
    kanan: "M7.5 5l5 5-5 5",
    putar: "M7 5v10l8-5-8-5Z",
    jeda: "M7 5v10M13 5v10",
    dadu: "M5.5 3.5h9a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2ZM7.5 7.5h.01M12.5 12.5h.01M10 10h.01",
    cari: "M9 15a6 6 0 1 0 0-12 6 6 0 0 0 0 12Zm4.5-1.5L17 17",
    bawah: "M5 7.5l5 5 5-5",
    perluas: "M4 8V4h4M16 12v4h-4M4 4l5 5M16 16l-5-5",
  };

  function ikon(nama) {
    return svg("svg", { viewBox: "0 0 20 20", "aria-hidden": "true", class: "ikon" }, svg("path", { d: IKON[nama] }));
  }

  const rule = (id) => el("span", { class: "rule" }, id);
  const istilah = (n) => el("span", { class: "istilah" }, n);
  const cap = (teks, jenis) => el("span", { class: `cap ${jenis ? "cap-" + jenis : ""}` }, teks);
  const sepi = (teks) => el("p", { class: "sepi" }, teks);
  const besar = (t) => (t ? t.charAt(0).toUpperCase() + t.slice(1) : t);

  async function ambil(alamat, pilihan) {
    const jawab = await fetch(alamat, pilihan);
    let isi = null;
    try { isi = await jawab.json(); } catch (_) { /* bukan JSON */ }
    if (!jawab.ok) throw new Error((isi && typeof isi.detail === "string" && isi.detail) || `Server menjawab galat ${jawab.status}.`);
    return isi;
  }

  const POLA_KODE = new RegExp([
    "(<[^>\\s]*>)", "(#[^\\n]*)", "(\"(?:[^\"\\\\\\n]|\\\\.)*\"|'(?:[^'\\\\\\n]|\\\\.)*')", "(\\?[A-Za-z_]\\w*)",
    "(@prefix|\\b(?:PREFIX|SELECT|ASK|DISTINCT|WHERE|VALUES|FILTER|OPTIONAL|UNION|BIND|AS|ORDER BY|GROUP BY|HAVING|DESC|ASC|COUNT|GROUP_CONCAT|CONCAT|EXISTS|NOT|IN|LIMIT|IF|AVG|SUM)\\b)",
    "(\\b[A-Za-z][\\w-]*:[A-Za-z_][\\w.-]*[\\w-]|\\b[A-Za-z][\\w-]*:(?=\\s))",
  ].join("|"), "g");

  function kode(teks) {
    const pre = el("pre", { class: "kode", tabindex: "0" });
    const sumber = String(teks ?? "").replace(/\s+$/, "");
    let akhir = 0;
    for (const c of sumber.matchAll(POLA_KODE)) {
      if (c.index > akhir) pre.append(sumber.slice(akhir, c.index));
      const kelas = c[2] ? "k-ket" : c[3] ? "k-teks" : c[4] ? "k-var" : c[5] ? "k-kunci" : c[6] ? "k-nama" : null;
      pre.append(kelas ? el("span", { class: kelas }, c[0]) : c[0]);
      akhir = c.index + c[0].length;
    }
    if (akhir < sumber.length) pre.append(sumber.slice(akhir));
    return pre;
  }

  function tabel(kolom, baris, pilihan = {}) {
    const kepala = el("tr", null, kolom.map((k) => el("th", { scope: "col", class: k.kelas }, k.judul)));
    const badan = baris.map((b) => el("tr", null, kolom.map((k) => {
      const isi = k.isi ? k.isi(b) : b[k.kunci];
      return el("td", { class: k.kelas }, isi === undefined || isi === null || isi === "" ? el("span", { class: "sepi" }, "–") : isi);
    })));
    return el("div", { class: "tabel-bungkus tabel-tinggi", tabindex: "0", role: "region", "aria-label": pilihan.nama || "Tabel" },
      el("table", { class: "tabel" }, el("thead", null, kepala), el("tbody", null, badan)));
  }

  /* Angka yang naik dari nol saat pertama terlihat. */
  function hitungNaik(nilai, format = (v) => new Intl.NumberFormat("id-ID").format(Math.round(v))) {
    const s = el("span", { class: "hitung" }, format(geraknyaDikurangi.matches ? nilai : 0));
    if (geraknyaDikurangi.matches) return s;
    const mulai = () => {
      const t0 = performance.now();
      const langkah = (t) => {
        const k = Math.min(1, (t - t0) / 900);
        s.textContent = format(nilai * (1 - Math.pow(1 - k, 3)));
        if (k < 1) requestAnimationFrame(langkah);
      };
      requestAnimationFrame(langkah);
    };
    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver((e) => { if (e[0].isIntersecting) { io.disconnect(); mulai(); } });
      requestAnimationFrame(() => io.observe(s));
    } else mulai();
    return s;
  }

  /* Cincin ukur 0..1. */
  function cincin(nilai, pilihan = {}) {
    const v = Math.max(0, Math.min(1, Number(nilai) || 0));
    const r = 16; const keliling = 2 * Math.PI * r;
    const isi = svg("circle", { cx: 20, cy: 20, r, class: "cincin-isi", "stroke-dasharray": keliling,
      "stroke-dashoffset": geraknyaDikurangi.matches ? keliling * (1 - v) : keliling });
    const wadah = el("span", { class: `cincin ${pilihan.besar ? "cincin-besar" : ""} ${pilihan.jenis ? "cincin-" + pilihan.jenis : ""}`,
      role: "img", "aria-label": pilihan.label || persen.format(v) },
    svg("svg", { viewBox: "0 0 40 40", "aria-hidden": "true" }, svg("circle", { cx: 20, cy: 20, r, class: "cincin-jalur" }), isi),
    el("span", { class: "cincin-teks" }, pilihan.teks ?? persen.format(v)));
    if (!geraknyaDikurangi.matches) requestAnimationFrame(() => requestAnimationFrame(() => isi.setAttribute("stroke-dashoffset", keliling * (1 - v))));
    return wadah;
  }

  function bagian(judul, ...isi) {
    return el("section", { class: "bagian" }, judul ? el("h2", null, judul) : null, ...isi);
  }

  /* -------------------------------------------------------- jendela sembulan */

  function sembulan(judul, isi, pilihan = {}) {
    const dialog = el("dialog", { class: `sembulan ${pilihan.lebar ? "sembulan-lebar" : ""}`, "aria-label": typeof judul === "string" ? judul : null },
      el("div", { class: "sembulan-kepala" },
        el("div", { class: "sembulan-judul" }, pilihan.label ? el("span", { class: "sembulan-label" }, pilihan.label) : null, el("h2", null, judul)),
        el("button", { class: "tombol-ikon sembulan-tutup", type: "button", "aria-label": "Tutup", onclick: () => dialog.close() }, ikon("tutup"))),
      el("div", { class: "sembulan-isi" }, isi));
    dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });
    dialog.addEventListener("close", () => dialog.remove());
    document.body.append(dialog);
    dialog.showModal();
    return dialog;
  }

  /* ------------------------------------------------------------- menu Jelajahi */

  const HALAMAN = [
    { alamat: "/", judul: "Konsultasi", ikon: "konsultasi", ket: "Ceritakan gejala atau kirim foto daun; sistem bertanya satu per satu." },
    { alamat: "/kasus", judul: "Meja periksa kasus", ikon: "kasus", ket: "Putar ulang penalaran pada 33 skenario uji, langkah demi langkah." },
    { alamat: "/kb", judul: "Herbarium pengetahuan", ikon: "kb", ket: "Rule, penyakit, dan sumber pustaka di balik setiap kesimpulan." },
    { alamat: "/sparql", judul: "Bengkel kueri", ikon: "sparql", ket: "Tanyai knowledge graph langsung dengan SPARQL." },
    { alamat: "/evaluasi", judul: "Rapor sistem", ikon: "evaluasi", ket: "Ketepatan, cakupan rule, dan uji ablasi strata." },
  ];

  function menu() {
    const sekarang = location.pathname.replace(/\/$/, "") || "/";
    const aktif = HALAMAN.find((h) => h.alamat === sekarang) || HALAMAN[0];
    const panel = el("div", { class: "jelajah-panel", id: "jelajah-panel", hidden: true },
      el("div", { class: "jelajah-kisi" }, HALAMAN.map((h, i) => el("a", {
        class: "jelajah-kartu", href: h.alamat, "aria-current": h === aktif ? "page" : null, style: `--urut:${i}`,
      }, el("span", { class: "jelajah-ikon" }, ikon(h.ikon)),
      el("span", { class: "jelajah-teks" }, el("b", null, h.judul), el("span", null, h.ket)),
      h === aktif ? el("span", { class: "jelajah-di-sini" }, "di sini") : ikon("kanan")))));
    const tombol = el("button", { class: "jelajah-tombol", type: "button", "aria-expanded": "false", "aria-controls": "jelajah-panel" },
      el("span", { class: "jelajah-ikon-kecil" }, ikon(aktif.ikon)), el("span", { class: "jelajah-nama" }, aktif.judul), ikon("bawah"));
    const wadah = el("div", { class: "jelajah" }, tombol, panel);
    let tunda = null;
    const buka = (v) => {
      clearTimeout(tunda);
      panel.hidden = !v;
      tombol.setAttribute("aria-expanded", String(v));
      wadah.classList.toggle("terbuka", v);
    };
    tombol.addEventListener("click", () => buka(panel.hidden));
    const bisaHover = window.matchMedia("(hover: hover) and (pointer: fine)");
    wadah.addEventListener("mouseenter", () => { if (bisaHover.matches) buka(true); });
    wadah.addEventListener("mouseleave", () => { if (bisaHover.matches) tunda = setTimeout(() => buka(false), 220); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !panel.hidden) { buka(false); tombol.focus(); } });
    document.addEventListener("click", (e) => { if (!wadah.contains(e.target)) buka(false); });
    return wadah;
  }

  function pasangNavigasi() {
    const wadah = document.getElementById("navigasi");
    if (wadah && !wadah.dataset.terpasang) {
      const m = menu();
      m.id = "navigasi";
      m.dataset.terpasang = "1";
      wadah.replaceWith(m);
    }
  }

  /* --------------------------------------------------------- kendali segmen */

  function segmen(daftar, pilihan = {}) {
    const nama = `seg-${Math.random().toString(36).slice(2, 8)}`;
    const tombol = []; const panel = []; const terisi = [];
    const penanda = el("span", { class: "segmen-penanda", "aria-hidden": "true" });
    const pilih = (i, fokus) => {
      tombol.forEach((t, j) => { t.setAttribute("aria-selected", j === i); t.tabIndex = j === i ? 0 : -1; });
      panel.forEach((p, j) => { p.hidden = j !== i; });
      if (!terisi[i]) { terisi[i] = true; const isi = daftar[i][1]; panel[i].append(typeof isi === "function" ? isi() : isi); }
      requestAnimationFrame(() => {
        const t = tombol[i];
        penanda.style.width = `${t.offsetWidth}px`;
        penanda.style.transform = `translateX(${t.offsetLeft}px)`;
      });
      if (fokus) tombol[i].focus();
      if (pilihan.berubah) pilihan.berubah(i);
    };
    daftar.forEach(([judul], i) => {
      tombol.push(el("button", {
        type: "button", role: "tab", id: `${nama}-t${i}`, "aria-controls": `${nama}-p${i}`,
        onclick: () => pilih(i),
        onkeydown: (e) => {
          if (e.key === "ArrowRight") pilih((i + 1) % daftar.length, true);
          if (e.key === "ArrowLeft") pilih((i - 1 + daftar.length) % daftar.length, true);
        },
      }, judul));
      panel.push(el("div", { role: "tabpanel", id: `${nama}-p${i}`, "aria-labelledby": `${nama}-t${i}`, class: "segmen-panel" }));
    });
    const wadah = el("div", { class: `segmen ${pilihan.lekat ? "segmen-lekat" : ""}` },
      el("div", { class: "segmen-bungkus" }, el("div", { class: "segmen-daftar", role: "tablist", "aria-label": pilihan.label || "Bagian" }, penanda, tombol)),
      panel);
    if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => {
      const i = tombol.findIndex((t) => t.getAttribute("aria-selected") === "true");
      if (i >= 0) { penanda.style.width = `${tombol[i].offsetWidth}px`; penanda.style.transform = `translateX(${tombol[i].offsetLeft}px)`; }
    }).observe(wadah);
    pilih(pilihan.awal || 0);
    return wadah;
  }

  /* ---------------------------------------------------------- lampu tindakan */

  const TINGKAT = [
    { kunci: "belum", judul: "Belum", ket: "data kurang" },
    { kunci: "pantau", judul: "Pantau", ket: "dugaan saja" },
    { kunci: "kendalikan", judul: "Kendalikan", ket: "ada anjuran" },
    { kunci: "segera", judul: "Segera", ket: "serangan berat" },
  ];

  function panelTingkat(tingkat, alert) {
    if (!tingkat) return null;
    const indeks = Math.max(0, TINGKAT.findIndex((t) => t.kunci === tingkat.tingkat));
    const alasan = () => sembulan("Mengapa tingkat ini", el("div", { class: "tumpuk" },
      el("p", null, tingkat.keterangan), el("ul", { class: "daftar-titik" }, tingkat.alasan.map((a) => el("li", null, a))),
      el("p", { class: "kecil" }, "Tingkat dihitung dari hasil rule L3 (status, tingkat serangan, risiko), rule L4 (anjuran), dan alert L5.")),
    { label: "Lampu tindakan" });
    return el("div", { class: `lampu lampu-${tingkat.tingkat}` },
      el("div", { class: "lampu-kepala" }, el("span", { class: "lampu-label" }, "Lampu tindakan"),
        el("button", { class: "tautan-kecil", type: "button", onclick: alasan }, "Mengapa?")),
      el("div", { class: "lampu-judul" }, tingkat.judul),
      el("ol", { class: "lampu-tangga", "aria-label": `Tingkat ${indeks + 1} dari 4` }, TINGKAT.map((t, i) => el("li", {
        class: `${i <= indeks ? "nyala" : ""} ${i === indeks ? "ini" : ""}`, style: `--i:${i}`, "aria-current": i === indeks ? "step" : null,
      }, el("span", { class: "lampu-bola" }), el("b", null, t.judul), el("small", null, t.ket)))),
      el("p", { class: "lampu-ket" }, tingkat.keterangan),
      alert && alert.length ? el("div", { class: "lampu-perhatian" },
        el("div", { class: "lampu-perhatian-judul" }, `Perhatian (${alert.length})`),
        el("ul", null, alert.map((a) => el("li", null, el("b", null, besar(a.label)), a.keterangan ? el("span", null, a.keterangan) : null)))) : null);
  }

  /* --------------------------------------------------------------- kartu rule */

  function kartuRule(r) {
    return el("article", { class: "kartu-indeks" },
      el("header", { class: "indeks-kepala" },
        el("span", { class: "indeks-strata" }, r.strata),
        el("div", null, el("div", { class: "indeks-id" }, r.id, r.putaran ? el("small", null, ` putaran ${r.putaran}`) : null),
          el("div", { class: "indeks-nama" }, r.nama || r.teks)),
        r.status_sumber && r.status_sumber !== "bersumber" ? cap(r.status_sumber, "stabilo") : cap("bersumber", "biru")),
      el("div", { class: "indeks-logika" },
        el("div", { class: "indeks-jika" }, el("span", null, "jika"), el("code", null, r.jika)),
        el("div", { class: "indeks-panah", "aria-hidden": "true" }, "→"),
        el("div", { class: "indeks-maka" }, el("span", null, "maka"), el("code", null, r.maka))),
      r.cocok && r.cocok.length ? el("div", { class: "indeks-cocok" }, el("span", { class: "indeks-sub" }, "Dicocokkan dengan"),
        el("div", null, r.cocok.map((c) => el("span", { class: c.asal === "fakta kasus" ? "tag-fakta" : "tag-turunan" }, c.teks)),
          r.premis_kb ? el("span", { class: "kecil" }, ` + ${r.premis_kb} fakta basis pengetahuan`) : null)) : null,
      r.menghasilkan ? el("div", { class: "indeks-cocok" }, el("span", { class: "indeks-sub" }, "Menghasilkan"), el("div", null, el("span", { class: "tag-hasil" }, r.menghasilkan))) : null,
      r.penjelasan ? el("p", { class: "indeks-penjelasan" }, r.penjelasan) : null,
      el("p", { class: "indeks-sumber" }, el("span", { class: "indeks-sub" }, "Sumber "), r.sumber || "–"),
      r.catatan ? el("p", { class: "indeks-catatan" }, r.catatan) : null);
  }

  const JUDUL_KATEGORI = {
    dugaan: "Dugaan penyakit", patogen: "Dugaan patogen", status: "Status", tingkat: "Tingkat serangan",
    reaksi: "Reaksi varietas", risiko: "Risiko", rekomendasi: "Anjuran", alert: "Perhatian",
  };

  function kartuKesimpulan(kartu) {
    if (!kartu || !kartu.length) return sepi("Belum ada kesimpulan.");
    return el("div", { class: "simpulan-daftar" }, kartu.map((k, i) => el("details", { class: `simpulan simpulan-${k.kategori}`, open: i === 0 ? true : null },
      el("summary", null,
        el("span", { class: "simpulan-kategori" }, JUDUL_KATEGORI[k.kategori] || k.kategori),
        el("span", { class: "simpulan-label" }, besar(k.label)),
        el("span", { class: "simpulan-rule" }, k.rules.map((r) => rule(r.id))),
        el("span", { class: "simpulan-buka", "aria-hidden": "true" }, ikon("bawah"))),
      el("div", { class: "simpulan-isi" }, k.keterangan ? el("p", { class: "kecil" }, k.keterangan) : null, k.rules.map(kartuRule)))));
  }

  /* ------------------------------------------------------------ kartu banding */

  function diferensial(baris, pilihan = {}) {
    if (!baris || !baris.length) return sepi("Tidak ada penyakit di basis pengetahuan.");
    const didukung = baris.filter((b) => b.diduga || b.skor_rule > 0 || b.menjelaskan[0] > 0);
    const awal = pilihan.semua || !didukung.length ? baris : didukung;
    const wadah = el("div", { class: "banding" });
    const isi = el("ol", { class: "banding-daftar" });
    const gambar = (daftar) => isi.replaceChildren(...daftar.map((b, i) => el("li", { class: `banding-kartu ${b.diduga ? "diduga" : ""}`, style: `--i:${i}` },
      el("span", { class: "banding-urut" }, b.peringkat),
      cincin(b.skor_rule, { jenis: b.diduga ? "penuh" : "", label: `Syarat rule terdekat ${persen.format(b.skor_rule)}` }),
      el("div", { class: "banding-teks" },
        el("div", { class: "banding-nama" }, besar(b.label),
          b.diduga ? el("span", { class: "stempel stempel-kecil" }, "diduga") : null,
          b.dibatalkan ? el("span", { class: "stempel stempel-kecil stempel-merah" }, "dibatalkan") : null),
        el("div", { class: "kecil" }, b.patogen.map((p, j) => [j ? ", " : "", el("i", null, p.label)]), b.golongan.length ? `, ${b.golongan.join(", ")}` : ""),
        el("div", { class: "banding-fakta" },
          el("span", null, el("b", null, b.menjelaskan[1] ? `${b.menjelaskan[0]}/${b.menjelaskan[1]}` : "–"), " gejala tercatat dijelaskan"),
          el("span", null, el("b", null, `${b.gejala_khas[0]}/${b.gejala_khas[1]}`), " gejala khas terlihat"),
          b.rule_terdekat ? el("span", null, "rule terdekat ", rule(b.rule_terdekat)) : null),
        b.gejala_cocok.length ? el("div", { class: "banding-gejala" }, b.gejala_cocok.map((g) => el("span", { class: "tag-fakta" }, g))) : null))));
    gambar(awal);
    wadah.append(isi);
    if (awal.length < baris.length) {
      const t = el("button", { class: "tombol tombol-garis tombol-kecil", type: "button" }, `Tampilkan semua ${baris.length} penyakit`);
      t.addEventListener("click", () => { gambar(baris); t.remove(); });
      wadah.append(t);
    }
    wadah.append(el("p", { class: "catatan-kecil" },
      "Cincin menunjukkan bagian syarat rule dugaan (L2) terdekat yang sudah terpenuhi. Urutan: yang diduga rule lebih dulu, lalu cincin terpenuhi, " +
      "lalu banyaknya gejala tercatat yang dijelaskan. Tidak ada probabilitas yang dikarang; semua dihitung dari rules.ttl dan kb.ttl."));
    return wadah;
  }

  /* ------------------------------------------------------------ mengapa tidak */

  function kenapaTidak(daftar) {
    if (!daftar || !daftar.length) return sepi("Semua penyakit diduga.");
    return el("div", { class: "kenapa-kisi" }, daftar.map((p) => el("article", { class: "kenapa-kartu" },
      el("header", null, cincin(p.skor, { label: `Syarat terdekat ${persen.format(p.skor)}` }),
        el("div", null, el("h3", null, besar(p.label)), el("span", { class: "kecil" }, p.rules.length ? `${p.rules.length} rule dugaan` : "tanpa rule dugaan"))),
      p.rules.length ? p.rules.map((r) => el("div", { class: "kenapa-rule" },
        el("div", { class: "kenapa-kepala" }, rule(r.id), el("span", null, r.nama)),
        el("div", { class: "kenapa-syarat" }, r.syarat.map((s) => el("span", {
          class: `syarat syarat-${s.jenis === "menolak" ? (s.ada ? "batal" : "tolak") : s.ada ? "ada" : "kurang"}`,
          title: s.jenis === "semua" ? "wajib" : s.jenis === "salah_satu" ? "salah satu cukup" : "membatalkan bila ada",
        }, s.jenis === "menolak" ? "bukan " : "", s.label, s.jenis === "salah_satu" ? " ⁽¹⁾" : ""))),
        el("p", { class: "kenapa-sebab" }, besar(r.sebab)))) : sepi("Basis pengetahuan belum punya rule dugaan untuk penyakit ini."))));
  }

  /* ------------------------------------------------------------- linimasa rule */

  function jejakRule(baris) {
    if (!baris || !baris.length) return sepi("Tidak ada rule yang terpicu.");
    const kelompok = new Map();
    for (const b of baris) (kelompok.get(b.strata) || kelompok.set(b.strata, []).get(b.strata)).push(b);
    return el("ol", { class: "linimasa" }, [...kelompok].map(([strata, isi]) => el("li", { class: "linimasa-strata" },
      el("div", { class: "linimasa-tanda" }, strata),
      el("div", { class: "linimasa-isi" }, el("div", { class: "linimasa-judul" }, NAMA_STRATA[strata] || strata, el("small", null, ` ${isi.length} penembakan`)),
        el("ul", null, isi.map((b) => el("li", null, el("span", { class: "linimasa-putaran" }, `p${b.putaran}`), rule(b.rule),
          el("span", { class: "linimasa-nama" }, b.nama), el("span", { class: "linimasa-panah", "aria-hidden": "true" }, "⟶"),
          el("span", { class: "tag-turunan" }, b.fakta))))))));
  }

  /* -------------------------------------------------------------- graf alasan */

  const NAMA_STRATA = { L1: "Abstraksi", L2: "Dugaan", L3: "Status", L4: "Rekomendasi", L5: "Alert" };
  const LEBAR = { fakta: 196, rule: 172, turunan: 188, kesimpulan: 188 };
  const SELA = 26;
  const SELA_JALUR = 34;
  const JARAK_BARIS = 12;
  const TINGGI_KEPALA = 44;

  function grafAlasan(data, opsi = {}) {
    const simpul = (data && data.simpul) || [];
    const sisi = (data && data.sisi) || [];
    if (!simpul.length) return sepi("Belum ada fakta turunan, jadi belum ada rantai alasan.");

    const masuk = new Map(); const keluar = new Map();
    for (const s of sisi) {
      (masuk.get(s.ke) || masuk.set(s.ke, []).get(s.ke)).push(s.dari);
      (keluar.get(s.dari) || keluar.set(s.dari, []).get(s.dari)).push(s.ke);
    }
    const peta = new Map(simpul.map((s) => [s.id, s]));

    // Jalur: 0 untuk fakta lapangan, lalu satu jalur per strata yang muncul. Tiap jalur punya dua
    // kolom: rule, lalu fakta yang dihasilkannya.
    const strataAda = [...new Set(simpul.filter((s) => s.jenis === "rule").map((s) => s.strata))].sort();
    const jalurStrata = new Map(strataAda.map((s, i) => [s, i + 1]));
    const strataSimpul = new Map();
    for (const s of simpul) {
      if (s.jenis === "rule") strataSimpul.set(s.id, s.strata);
      else if (s.jenis !== "fakta") {
        const pembuat = (masuk.get(s.id) || []).map((r) => peta.get(r)).filter((r) => r && r.jenis === "rule");
        strataSimpul.set(s.id, pembuat.map((r) => r.strata).sort().pop() || strataAda[0]);
      }
    }
    const kolomDari = (s) => s.jenis === "fakta" ? 0 : (jalurStrata.get(strataSimpul.get(s.id)) - 1) * 2 + (s.jenis === "rule" ? 1 : 2);

    const kanvas = el("div", { class: "rantai-kanvas" });
    const lapisan = svg("svg", { class: "rantai-sisi", "aria-hidden": "true" });
    const latar = el("div", { class: "rantai-latar", "aria-hidden": "true" });
    kanvas.append(latar, lapisan);

    const kotak = new Map();
    for (const s of simpul) {
      let isi;
      if (s.jenis === "rule") {
        isi = [el("span", { class: "rs-id" }, s.rule), el("span", { class: "rs-nama" }, s.teks), el("span", { class: "rs-lihat" }, "rincian")];
      } else if (s.jenis === "kesimpulan") {
        isi = [el("span", { class: "rs-kategori" }, JUDUL_KATEGORI[s.kategori] || s.kategori), el("span", null, s.teks.replace(/^[^:]+:\s*/, ""))];
      } else {
        isi = el("span", null, s.teks);
      }
      const atribut = {
        class: `rs rs-${s.jenis}${s.status_sumber && s.status_sumber !== "bersumber" ? " rs-tafsiran" : ""}`,
        style: `width:${LEBAR[s.jenis] || 188}px`, "data-strata": strataSimpul.get(s.id) || "L0",
        title: s.jenis === "rule" ? `${s.rule} ${s.teks}. Klik untuk rincian.` : s.teks,
      };
      const k = s.jenis === "rule"
        ? el("button", { ...atribut, type: "button", onclick: () => sembulan(`${s.rule} ${s.teks}`, kartuRule({ ...s, id: s.rule, nama: s.teks }), { label: `Rule ${s.strata}, ${NAMA_STRATA[s.strata] || ""}` }) }, isi)
        : el("div", { ...atribut, tabindex: "0" }, isi);
      kotak.set(s.id, k);
      kanvas.append(k);
    }

    const gulung = el("div", { class: "rantai-gulung", tabindex: "0", role: "group", "aria-label": opsi.label || "Rantai alasan" }, kanvas);

    // Putar ulang penalaran: langkah 0 = fakta saja, langkah k = sampai strata ke-k.
    const langkahMaks = strataAda.length;
    const geser = el("input", { type: "range", min: "0", max: String(langkahMaks), value: String(langkahMaks), step: "1", "aria-label": "Langkah penalaran" });
    const keterangan = el("span", { class: "putar-ket", "aria-live": "polite" });
    const tombolPutar = el("button", { class: "putar-tombol", type: "button", "aria-label": "Putar ulang penalaran" }, ikon("putar"));
    const titik = el("div", { class: "putar-titik", "aria-hidden": "true" },
      ["Fakta", ...strataAda].map((s, i) => el("button", { type: "button", tabindex: "-1", onclick: () => terapkan(i) }, s)));
    let pemutar = null;

    function terapkan(n) {
      geser.value = String(n);
      const batas = new Set(strataAda.slice(0, n));
      const tampak = (s) => s.jenis === "fakta" || batas.has(strataSimpul.get(s.id));
      for (const s of simpul) kotak.get(s.id).classList.toggle("tersembunyi", !tampak(s));
      for (const p of lapisan.querySelectorAll("path, circle")) {
        p.classList.toggle("tersembunyi", !(tampak(peta.get(p.dataset.dari)) && tampak(peta.get(p.dataset.ke))));
      }
      [...titik.children].forEach((t, i) => t.classList.toggle("lewat", i <= n));
      const rTerpicu = simpul.filter((s) => s.jenis === "rule" && strataSimpul.get(s.id) === strataAda[n - 1]).length;
      keterangan.textContent = n === 0 ? "Langkah 0: hanya fakta yang dicatat pengguna."
        : `Langkah ${n} dari ${langkahMaks}: strata ${strataAda[n - 1]} (${(NAMA_STRATA[strataAda[n - 1]] || "").toLowerCase()}), ${rTerpicu} penembakan rule.`;
      geser.style.setProperty("--isi", `${langkahMaks ? (n / langkahMaks) * 100 : 100}%`);
    }
    function henti() {
      clearInterval(pemutar); pemutar = null;
      tombolPutar.replaceChildren(ikon("putar"));
      tombolPutar.setAttribute("aria-label", "Putar ulang penalaran");
    }
    tombolPutar.addEventListener("click", () => {
      if (pemutar) { henti(); return; }
      let n = Number(geser.value) >= langkahMaks ? 0 : Number(geser.value);
      terapkan(n);
      tombolPutar.replaceChildren(ikon("jeda"));
      tombolPutar.setAttribute("aria-label", "Jeda");
      pemutar = setInterval(() => { n += 1; terapkan(n); if (n >= langkahMaks) henti(); }, 1300);
    });
    geser.addEventListener("input", () => { henti(); terapkan(Number(geser.value)); });

    const pemutarUI = el("div", { class: "putar" }, tombolPutar,
      el("div", { class: "putar-jalur" }, geser, titik), keterangan);

    const legenda = el("div", { class: "rantai-legenda" },
      el("span", null, el("i", { class: "lg lg-fakta" }), "fakta dari pengguna"),
      el("span", null, el("i", { class: "lg lg-rule" }), "rule (klik untuk rincian)"),
      el("span", null, el("i", { class: "lg lg-turunan" }), "fakta turunan"),
      el("span", null, el("i", { class: "lg lg-kesimpulan" }), "kesimpulan"));

    const tombolLayar = el("button", { class: "tombol tombol-garis tombol-kecil", type: "button" }, ikon("perluas"), "Layar penuh");
    const wadah = el("figure", { class: "rantai" },
      el("div", { class: "rantai-alat" }, pemutarUI, tombolLayar), gulung, legenda);
    tombolLayar.addEventListener("click", () => {
      const anak = grafAlasan(data, opsi);
      sembulan("Rantai alasan", anak, { lebar: true, label: "Layar penuh" });
    });

    /* Sorot rantai simpul yang disentuh. */
    const kerabat = (id) => {
      const hasil = new Set([id]);
      const jalan = (p, mulai) => { const a = [mulai]; while (a.length) { const x = a.pop(); for (const y of p.get(x) || []) if (!hasil.has(y)) { hasil.add(y); a.push(y); } } };
      jalan(masuk, id); jalan(keluar, id);
      return hasil;
    };
    for (const [id, k] of kotak) {
      const sorot = () => {
        const set = kerabat(id);
        wadah.classList.add("menyorot");
        for (const [i, kk] of kotak) kk.classList.toggle("tersorot", set.has(i));
        for (const p of lapisan.querySelectorAll("path")) p.classList.toggle("tersorot", set.has(p.dataset.dari) && set.has(p.dataset.ke));
      };
      const lepas = () => {
        wadah.classList.remove("menyorot");
        for (const kk of kotak.values()) kk.classList.remove("tersorot");
        for (const p of lapisan.querySelectorAll("path")) p.classList.remove("tersorot");
      };
      k.addEventListener("mouseenter", sorot); k.addEventListener("focus", sorot);
      k.addEventListener("mouseleave", lepas); k.addEventListener("blur", lepas);
    }

    let sudah = false;
    function tata() {
      if (!kanvas.isConnected || !gulung.clientWidth) return;
      sudah = true;
      const jumlahKolom = strataAda.length * 2 + 1;
      const perKolom = Array.from({ length: jumlahKolom }, () => []);
      simpul.forEach((s, i) => perKolom[kolomDari(s)].push({ s, urut: i }));
      const tinggi = new Map(simpul.map((s) => [s.id, kotak.get(s.id).offsetHeight]));
      const lebarKolom = (k) => k === 0 ? LEBAR.fakta : k % 2 ? LEBAR.rule : LEBAR.turunan;
      const xKolom = []; let x = 0;
      for (let k = 0; k < jumlahKolom; k++) { xKolom.push(x); x += lebarKolom(k) + (k % 2 === 0 ? SELA_JALUR : SELA); }
      const lebarTotal = x - SELA_JALUR;

      // Urutan dalam kolom menurut rata-rata urutan tujuannya, dari kanan ke kiri.
      const indeks = new Map();
      for (let k = jumlahKolom - 1; k >= 0; k--) {
        const d = perKolom[k];
        d.forEach((v) => {
          const tuju = (keluar.get(v.s.id) || []).map((t) => indeks.get(t)).filter((n) => n !== undefined);
          v.kunci = tuju.length ? tuju.reduce((a, b) => a + b, 0) / tuju.length : v.urut;
        });
        d.sort((a, b) => a.kunci - b.kunci || a.urut - b.urut);
        d.forEach((v, i) => indeks.set(v.s.id, i));
      }
      const posisi = new Map();
      const tumpuk = (daftar, inginkan) => {
        const blok = []; let y = 0;
        for (const d of daftar) {
          const h = tinggi.get(d.s.id);
          const mau = inginkan ? (inginkan(d) ?? y) : y;
          blok.push({ anggota: [d], mau: [mau], tinggi: h, atas: mau });
          y = mau + h + JARAK_BARIS;
          while (blok.length > 1) {
            const b = blok[blok.length - 1]; const a = blok[blok.length - 2];
            if (a.atas + a.tinggi + JARAK_BARIS <= b.atas) break;
            const g = { anggota: [...a.anggota, ...b.anggota], mau: [...a.mau, ...b.mau], tinggi: a.tinggi + JARAK_BARIS + b.tinggi };
            let off = 0; let jml = 0;
            g.anggota.forEach((m, i) => { jml += g.mau[i] - off; off += tinggi.get(m.s.id) + JARAK_BARIS; });
            g.atas = Math.max(0, jml / g.anggota.length);
            blok.splice(-2, 2, g);
          }
        }
        for (const b of blok) { let yy = b.atas; for (const m of b.anggota) { posisi.set(m.s.id, yy); yy += tinggi.get(m.s.id) + JARAK_BARIS; } }
      };
      perKolom.forEach((d) => tumpuk(d));
      const tengah = (id) => posisi.get(id) + tinggi.get(id) / 2;
      const tarik = (d, p) => {
        const t = (p.get(d.s.id) || []).filter((n) => posisi.has(n));
        return t.length ? t.reduce((a, n) => a + tengah(n), 0) / t.length - tinggi.get(d.s.id) / 2 : undefined;
      };
      for (let u = 0; u < 3; u++) {
        for (let k = jumlahKolom - 2; k >= 0; k--) tumpuk(perKolom[k], (d) => tarik(d, keluar));
        for (let k = 1; k < jumlahKolom; k++) tumpuk(perKolom[k], (d) => tarik(d, masuk));
      }
      const puncak = Math.min(...posisi.values());
      let bawah = 0;
      for (const s of simpul) {
        const k = kotak.get(s.id);
        const kol = kolomDari(s);
        const y = posisi.get(s.id) - puncak + TINGGI_KEPALA;
        k.style.left = `${xKolom[kol] + (lebarKolom(kol) - (LEBAR[s.jenis] || 188)) / 2}px`;
        k.style.top = `${y}px`;
        bawah = Math.max(bawah, y + tinggi.get(s.id));
      }
      const tinggiTotal = bawah + 16;
      kanvas.style.width = `${lebarTotal}px`;
      kanvas.style.height = `${tinggiTotal}px`;

      // Latar jalur dengan kepala strata.
      latar.replaceChildren(
        el("div", { class: "jalur jalur-fakta", style: `left:${xKolom[0] - 10}px;width:${LEBAR.fakta + 20}px` }, el("span", null, "Fakta lapangan")),
        ...strataAda.map((st, i) => {
          const kiri = xKolom[i * 2 + 1] - 12;
          const kanan = xKolom[i * 2 + 2] + LEBAR.turunan + 12;
          return el("div", { class: "jalur", "data-strata": st, style: `left:${kiri}px;width:${kanan - kiri}px` },
            el("span", null, el("b", null, st), ` ${NAMA_STRATA[st] || ""}`));
        }));

      lapisan.setAttribute("width", lebarTotal);
      lapisan.setAttribute("height", tinggiTotal);
      lapisan.style.width = `${lebarTotal}px`;
      lapisan.style.height = `${tinggiTotal}px`;
      lapisan.setAttribute("viewBox", `0 0 ${lebarTotal} ${tinggiTotal}`);
      lapisan.replaceChildren();
      for (const s of sisi) {
        const a = kotak.get(s.dari); const b = kotak.get(s.ke);
        if (!a || !b) continue;
        const x1 = a.offsetLeft + a.offsetWidth; const y1 = a.offsetTop + a.offsetHeight / 2;
        const x2 = b.offsetLeft; const y2 = b.offsetTop + b.offsetHeight / 2;
        // Siku dengan sudut membulat: datar, turun/naik di tengah sela, datar lagi.
        const xm = x2 > x1 ? x2 - Math.min(14, (x2 - x1) / 2) : x1 + 14;
        const r = Math.min(8, Math.abs(y2 - y1) / 2, Math.abs(xm - x1));
        const arah = y2 > y1 ? 1 : -1;
        const d = Math.abs(y2 - y1) < 1
          ? `M${x1} ${y1} H${x2}`
          : `M${x1} ${y1} H${xm - r} Q${xm} ${y1} ${xm} ${y1 + arah * r} V${y2 - arah * r} Q${xm} ${y2} ${xm + r} ${y2} H${x2}`;
        lapisan.append(svg("path", { d, "data-dari": s.dari, "data-ke": s.ke }), svg("circle", { cx: x2, cy: y2, r: 2.6, class: "rantai-ujung", "data-dari": s.dari, "data-ke": s.ke }));
      }
      terapkan(Number(geser.value));
    }
    if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => { if (!sudah || gulung.clientWidth) tata(); }).observe(gulung);
    requestAnimationFrame(tata);
    return wadah;
  }

  /* ---------------------------------------------------------- penjelasan utuh */

  function penjelasan(p, tambahan = []) {
    if (!p) return sepi("Penjelasan belum tersedia.");
    return segmen([
      ["Rantai alasan", () => el("div", { class: "tumpuk" },
        el("p", { class: "pengantar" }, `${p.jumlah_rule_terpicu} rule terpicu dan menurunkan ${p.jumlah_fakta_turunan} fakta baru. ` +
          "Geser atau putar untuk melihat penalaran bertambah per strata; klik rule untuk rinciannya."),
        grafAlasan(p.graf), el("h3", { class: "sub-judul" }, "Kesimpulan dan rule yang menyimpulkannya"), kartuKesimpulan(p.kartu))],
      ["Mengapa tidak", () => el("div", { class: "tumpuk" },
        el("p", { class: "pengantar" }, "Untuk tiap penyakit yang tidak diduga: syarat yang sudah ada (✓), yang belum (garis putus), dan yang membatalkan (merah). ⁽¹⁾ berarti salah satu cukup."),
        kenapaTidak(p.kenapa_tidak))],
      ["Banding lengkap", () => diferensial(p.diferensial, { semua: true })],
      ["Linimasa rule", () => jejakRule(p.jejak)],
      ...tambahan,
    ], { label: "Penjelasan" });
  }

  window.Telusur = {
    el, svg, ikon, rule, istilah, cap, sepi, besar, ambil, kode, tabel, bagian, angka, persen,
    hitungNaik, cincin, sembulan, segmen, menu, pasangNavigasi,
    grafAlasan, kartuKesimpulan, kartuRule, diferensial, kenapaTidak, jejakRule, panelTingkat, penjelasan,
    NAMA_STRATA,
  };

  pasangNavigasi();
})();
