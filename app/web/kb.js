/* Herbarium pengetahuan: angka yang naik, tangga strata sebagai saringan, kartu rule yang membuka
   jendela rincian, lembar herbarium tiap penyakit, dan rak sumber pustaka. */
(function () {
  "use strict";
  const T = window.Telusur;
  const { el, cap, sepi, besar, ikon } = T;
  const konten = document.getElementById("konten");

  let kb = null;
  const saring = { strata: new Set(), status: new Set(), cari: "" };

  /* --------------------------------------------------------------- rule */

  function rincianRule(r) {
    const daftar = (judul, butir) => butir.length ? [el("dt", null, judul), el("dd", null, butir.map((b) => el("span", { class: "chip" }, b.label)))] : null;
    T.sembulan(r.nama, el("div", { class: "tumpuk" },
      T.kartuRule({ ...r, putaran: null }),
      el("dl", { class: "kv-sembulan" },
        daftar("Wajib semua", r.syarat.semua),
        daftar("Salah satu", r.syarat.salah_satu),
        daftar("Membatalkan", r.syarat.menolak),
        daftar("Menyimpulkan", r.syarat.simpulan),
        el("dt", null, "Lingkup"), el("dd", null, r.lingkup),
        r.mekanisme ? [el("dt", null, "Mekanisme SPARQL"), el("dd", null, r.mekanisme)] : null,
        r.contoh ? [el("dt", null, "Contoh"), el("dd", null, r.contoh)] : null,
        el("dt", null, "Catatan pakar"), el("dd", null, r.catatan_pakar || el("span", { class: "sepi" }, "belum divalidasi pakar")),
        el("dt", null, "Diuji di skenario"), el("dd", null, r.diharapkan_di.length
          ? r.diharapkan_di.map((s) => el("a", { class: "chip", href: `/kasus?id=${s}` }, s)) : el("span", { class: "sepi" }, "–")))),
    { label: `${r.id}, strata ${r.strata} ${r.jenis.toLowerCase()}` });
  }

  function bagianRule() {
    const strata = kb.ringkas.per_strata;
    const status = [...new Set(kb.rules.map((r) => r.status_sumber))].sort();
    const kisi = el("div", { class: "kartu-kisi" });
    const hitung = el("p", { class: "kecil", "aria-live": "polite" });

    const gambar = () => {
      const q = saring.cari.trim().toLowerCase();
      const baris = kb.rules.filter((r) => (!saring.strata.size || saring.strata.has(r.strata))
        && (!saring.status.size || saring.status.has(r.status_sumber))
        && (!q || `${r.id} ${r.nama} ${r.jika} ${r.maka} ${r.sumber}`.toLowerCase().includes(q)));
      hitung.textContent = `${baris.length} dari ${kb.rules.length} rule${saring.strata.size || saring.status.size || q ? " sesuai saringan" : ""}`;
      kisi.replaceChildren(...(baris.length ? baris.map((r, i) => el("button", { class: "kartu-rule-kecil", type: "button", style: `--i:${i}`, onclick: () => rincianRule(r) },
        el("header", null, el("span", { class: "lencana-strata" }, r.id), r.status_sumber === "bersumber" ? cap("bersumber", "biru") : cap(r.status_sumber, "stabilo")),
        el("h3", null, r.nama),
        el("footer", null, el("span", null, r.jenis), el("span", null, r.kode_sumber.join(", ") || "–"),
          el("span", null, r.diharapkan_di.length ? `${r.diharapkan_di.length} skenario` : "belum diuji")))) : [sepi("Tidak ada rule yang cocok dengan saringan ini.")]));
    };

    const tangga = el("div", { class: "tangga", role: "group", "aria-label": "Saring menurut strata" }, strata.map((s, i) => {
      const b = el("button", { class: "anak-tangga", type: "button", "aria-pressed": "false", style: `--n:${i}` },
        el("b", null, s.strata), el("span", null, s.nama), el("small", null, `${s.jumlah} rule`));
      b.addEventListener("click", () => {
        saring.strata.has(s.strata) ? saring.strata.delete(s.strata) : saring.strata.add(s.strata);
        b.setAttribute("aria-pressed", String(saring.strata.has(s.strata)));
        gambar();
      });
      return b;
    }));
    const chipStatus = el("div", { class: "saring-chip" }, status.map((v) => {
      const b = el("button", { class: "chip-pilih", type: "button", "aria-pressed": "false" }, `${v} (${kb.rules.filter((r) => r.status_sumber === v).length})`);
      b.addEventListener("click", () => {
        saring.status.has(v) ? saring.status.delete(v) : saring.status.add(v);
        b.setAttribute("aria-pressed", String(saring.status.has(v)));
        gambar();
      });
      return b;
    }));
    gambar();
    return el("div", { class: "tumpuk" },
      el("div", { class: "panel tumpuk" },
        el("div", { class: "saring-baris" },
          el("div", null, el("span", { class: "label-kecil" }, "Naiki tangga strata untuk menyaring"), tangga),
          el("div", { style: "flex:1;min-width:min(100%,18rem);max-width:26rem" },
            el("span", { class: "label-kecil" }, "Status sumber"), chipStatus,
            el("label", { class: "kotak-cari", style: "margin-top:0.5rem" }, ikon("cari"),
              el("input", { type: "search", placeholder: "Cari ID, nama, syarat, atau sumber", "aria-label": "Cari rule",
                oninput: (e) => { saring.cari = e.target.value; gambar(); } }))))),
      hitung, kisi);
  }

  /* ------------------------------------------------------------- penyakit */

  function rincianPenyakit(p) {
    const kv = (judul, isi) => isi && (!Array.isArray(isi) || isi.length) ? [el("dt", null, judul), el("dd", null, isi)] : null;
    T.sembulan(besar(p.label), el("dl", { class: "kv-sembulan" },
      kv("Patogen", p.patogen.map((x, i) => [i ? ", " : "", el("i", null, x.label)])),
      kv("Golongan", p.golongan.join(", ")),
      kv("Disebut juga", p.alt_label.join(", ")),
      kv("Gejala khas", p.gejala.map((g) => el("span", { class: "tag-fakta" }, g.label))),
      kv("Pemicu", p.pemicu.map((x) => el("span", { class: "chip" }, x))),
      kv("Pengendalian", p.tindakan.map((x) => el("span", { class: "chip" }, x))),
      kv("Varietas tahan", p.varietas_tahan.join(", ")),
      kv("Rule", p.rules.map((r) => el("span", { class: "rule" }, r)).flatMap((x, i) => (i ? [" ", x] : [x]))),
      kv("Sumber", p.sumber)), { label: "Lembar herbarium" });
  }

  function bagianPenyakit() {
    return el("div", { class: "kartu-kisi", style: "grid-template-columns:repeat(auto-fill,minmax(min(100%,16rem),1fr))" },
      kb.penyakit.map((p, i) => el("button", { class: "herbarium", type: "button", style: `--i:${i}`, onclick: () => rincianPenyakit(p) },
        el("div", { class: "herbarium-sampul" }, el("h3", null, besar(p.label)), el("i", null, p.patogen.map((x) => x.label).join(", "))),
        el("div", { class: "herbarium-isi" },
          el("div", { class: "herbarium-angka" },
            el("span", null, el("b", null, p.gejala.length), " gejala"),
            el("span", null, el("b", null, p.tindakan.length), " tindakan"),
            el("span", null, el("b", null, p.rules.length), " rule")),
          el("span", { class: "kecil" }, p.golongan.join(", ")),
          el("div", { class: "herbarium-intip" }, p.gejala.map((g) => el("span", { class: "tag-fakta" }, g.label)))))));
  }

  /* --------------------------------------------------------------- sumber */

  function bagianSumber() {
    const maks = Math.max(...kb.sumber.map((s) => s.rules.length + s.baris_kb), 1);
    return el("div", { class: "sumber-daftar" }, kb.sumber.map((s) => el("article", { class: "sumber-butir" },
      el("span", { class: "sumber-kode" }, s.kode),
      el("div", null,
        el("h3", null, s.url ? el("a", { href: s.url, target: "_blank", rel: "noopener noreferrer" }, s.judul) : s.judul),
        el("div", { class: "kecil" }, s.guna),
        el("div", { class: "sumber-pakai" },
          el("span", { class: "meter", "aria-hidden": "true" }, el("span", { style: `width:${((s.rules.length + s.baris_kb) / maks) * 100}%` })),
          el("span", null, `${s.rules.length} rule, ${s.baris_kb} baris basis pengetahuan`)),
        s.rules.length ? el("div", { style: "margin-top:0.375rem" }, s.rules.map((r) => el("span", { class: "chip" }, r))) : null))));
  }

  /* ----------------------------------------------------------------- hero */

  function hero() {
    const r = kb.ringkas;
    const stat = (nilai, teks) => el("div", { class: "stat" }, T.hitungNaik(nilai), el("span", null, teks));
    return el("header", { class: "hero" },
      el("div", { class: "hero-label" }, "Herbarium pengetahuan"),
      el("h1", null, "Setiap kesimpulan punya ", el("em", null, "akar"), " yang bisa dibuka."),
      el("p", { class: "hero-lead" }, `Rule, penyakit, dan sumber pustaka disimpan sebagai satu graf RDF. Reasoner OWL 2 RL menurunkan ${new Intl.NumberFormat("id-ID").format(r.triple_turunan)} triple tambahan dari ${new Intl.NumberFormat("id-ID").format(r.triple)} triple yang ditulis.`),
      el("div", { class: "statistik" },
        stat(r.penyakit, "penyakit"), stat(r.gejala, "gejala"), stat(r.rule, "rule IF-THEN"),
        stat(r.sumber, "sumber pustaka"), stat(r.triple, "triple ditulis"), stat(r.triple_turunan, "triple diturunkan")));
  }

  (async function mulai() {
    try {
      kb = await T.ambil("/api/kb");
    } catch (g) {
      konten.replaceChildren(el("p", { class: "galat" }, g.message));
      return;
    }
    konten.replaceChildren(hero(), T.segmen([
      ["Rule", bagianRule],
      ["Penyakit", bagianPenyakit],
      ["Sumber pustaka", bagianSumber],
    ], { label: "Isi herbarium", lekat: true }));
  })();
})();
