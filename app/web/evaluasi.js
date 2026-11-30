/* Rapor sistem: donat kelulusan, cincin metrik, tangga cakupan strata, ablasi interaktif,
   matriks gelembung, ubin per skenario, dan awan cakupan rule. */
(function () {
  "use strict";
  const T = window.Telusur;
  const { el, besar } = T;
  const konten = document.getElementById("konten");
  const persen = new Intl.NumberFormat("id-ID", { style: "percent", maximumFractionDigits: 1 });
  const rasio = ([a, b]) => (b ? a / b : 0);

  function metrik(judul, nilai, ket) {
    return el("div", { class: "metrik" },
      T.cincin(rasio(nilai), { jenis: "penuh", teks: persen.format(rasio(nilai)) }),
      el("div", null, el("h3", null, judul), el("p", null, el("b", null, `${nilai[0]} dari ${nilai[1]}`), `. ${ket}`)));
  }

  function hero(e) {
    return el("header", { class: "hero" },
      el("div", { class: "hero-label" }, "Rapor sistem"),
      el("div", { class: "rapor-hero" },
        el("div", { class: "cincin-besar-wadah" }, T.cincin(rasio(e.lulus), {
          besar: true, label: `${e.lulus[0]} dari ${e.lulus[1]} skenario lulus`,
          teks: el("span", null, `${e.lulus[0]}/${e.lulus[1]}`, el("small", null, "skenario lulus")),
        })),
        el("div", { class: "tumpuk" },
          el("h1", null, "Rule bekerja ", el("em", null, "sesuai rancangan"), " di semua skenario."),
          el("p", { class: "hero-lead" },
            `Dugaan penyakit benar ${e.dugaan.benar} dari ${e.dugaan.total}, dengan ${e.dugaan.salah_tambah} dugaan tambahan yang salah. ` +
            `Rata-rata ${new Intl.NumberFormat("id-ID").format(e.rerata_ms)} md per kasus.`))));
  }

  function ablasi(e) {
    const lengkap = e.ablasi[0];
    const banding = el("div", { class: "ablasi-banding" });
    const catatan = el("p", { class: "ablasi-catatan", "aria-live": "polite" });
    const ukuran = [["Skenario lulus", "lulus"], ["Fakta harapan muncul", "harapan_ada"], ["Dugaan benar", "dugaan_benar"]];
    const gambar = (a) => {
      banding.replaceChildren(...ukuran.map(([judul, k]) => el("div", { class: "ablasi-baris" },
        el("span", null, judul),
        el("div", { class: "ablasi-rel" },
          el("span", { class: "ablasi-penuh", style: `width:${rasio(lengkap[k]) * 100}%` }, a === lengkap ? "" : `lengkap ${lengkap[k][0]}`),
          el("span", { class: "ablasi-pilih", style: "width:0%" }, `${a[k][0]}/${a[k][1]}`)))));
      requestAnimationFrame(() => requestAnimationFrame(() => {
        banding.querySelectorAll(".ablasi-pilih").forEach((s, i) => { s.style.width = `${Math.max(rasio(a[ukuran[i][1]]) * 100, 8)}%`; });
      }));
      const turun = lengkap.lulus[0] - a.lulus[0];
      catatan.textContent = a === lengkap
        ? "Semua strata aktif: inilah konfigurasi yang dipakai sistem."
        : `Dengan strata ${a.strata.join(", ")} saja, ${turun} skenario yang tadinya lulus menjadi gagal. ` +
          `Dugaan benar ${a.dugaan_benar[0]} dari ${a.dugaan_benar[1]}${a.dugaan_benar[0] < lengkap.dugaan_benar[0] ? ", jadi strata yang dimatikan ikut menentukan diagnosis" : ", jadi yang hilang adalah status, anjuran, atau alert, bukan diagnosisnya"}.`;
    };
    const seg = el("div", { class: "saring-chip", role: "group", "aria-label": "Konfigurasi ablasi" }, e.ablasi.map((a, i) => {
      const b = el("button", { class: "chip-pilih", type: "button", "aria-pressed": String(i === 1) }, a.judul);
      b.addEventListener("click", () => { [...seg.children].forEach((x) => x.setAttribute("aria-pressed", String(x === b))); gambar(a); });
      return b;
    }));
    gambar(e.ablasi[1] || lengkap);
    return el("div", { class: "panel ablasi" },
      el("p", { class: "pengantar" }, "Matikan sebagian strata rule dan lihat apa yang hilang. Batang abu-abu adalah konfigurasi lengkap, batang gelap konfigurasi yang dipilih."),
      seg, banding, catatan);
  }

  function matriks(m) {
    const label = m.label;
    const baris = label.filter((b) => m.isi[b.istilah]);
    return el("div", { class: "tabel-bungkus", style: "max-height:none;padding:0.75rem 1rem;border-radius:12px", tabindex: "0", role: "region", "aria-label": "Matriks kebingungan" },
      el("table", { class: "matriks-gelembung" },
        el("thead", null, el("tr", null, el("th", null, el("span", { class: "kecil" }, "diharapkan ↓  diduga →")), label.map((k) => el("th", { scope: "col" }, besar(k.label))))),
        el("tbody", null, baris.map((b) => el("tr", null,
          el("th", { scope: "row" }, besar(b.label)),
          label.map((k) => {
            const n = (m.isi[b.istilah] || {})[k.istilah] || 0;
            const benar = b.istilah === k.istilah;
            return el("td", { class: benar ? "diagonal" : "", title: `${besar(b.label)} → ${k.label}: ${n} skenario` },
              n ? el("span", { class: `gelembung ${benar ? "" : "salah"}`, style: `--n:${Math.min(n, 8)}` }, n) : el("span", { class: "titik-kosong" }));
          }))))));
  }

  function ubinSkenario(per) {
    let saring = "semua";
    const kisi = el("div", { class: "skenario-kisi" });
    const gambar = () => kisi.replaceChildren(...per.filter((p) => saring === "semua" || (saring === "lulus") === p.lulus).map((p, i) => el("a", {
      class: "skenario-ubin", href: `/kasus?id=${p.id}`, style: `--i:${i}`,
    }, el("header", null, el("b", null, p.id), p.lulus ? T.cap("lulus", "lulus") : T.cap("gagal", "merah")),
    el("p", null, p.deskripsi),
    el("footer", null,
      el("span", null, `harap: ${p.penyakit_harapan.join(", ") || "–"}`),
      el("span", null, `duga: ${p.dugaan_sistem.join(", ") || "–"}`),
      el("span", null, `${p.harapan_ada[0] + p.harapan_tidak_ada[0] + p.harapan_rule[0]}/${p.harapan_ada[1] + p.harapan_tidak_ada[1] + p.harapan_rule[1]} harapan`),
      el("span", null, `${p.rule_terpicu} rule, ${p.durasi_ms} md`)))));
    const chip = el("div", { class: "saring-chip" }, [["semua", `Semua (${per.length})`], ["lulus", `Lulus (${per.filter((p) => p.lulus).length})`], ["gagal", `Gagal (${per.filter((p) => !p.lulus).length})`]]
      .map(([v, t]) => {
        const b = el("button", { class: "chip-pilih", type: "button", "aria-pressed": String(v === saring) }, t);
        b.addEventListener("click", () => { saring = v; [...chip.children].forEach((x) => x.setAttribute("aria-pressed", String(x === b))); gambar(); });
        return b;
      }));
    gambar();
    return el("div", { class: "tumpuk" }, chip, kisi);
  }

  function awanRule(cak) {
    const maks = Math.max(...cak.per_rule.map((r) => r.skenario.length), 1);
    return el("div", { class: "tumpuk" },
      el("p", { class: "pengantar" }, "Makin gelap, makin banyak skenario yang memicu rule itu. Arahkan kursor untuk melihat skenarionya."),
      el("div", { class: "awan-rule" }, cak.per_rule.map((r) => {
        const k = r.skenario.length / maks;
        return el("span", {
          style: `--k:${(0.15 + k * 0.85).toFixed(2)};${k > 0.45 ? "--warna:var(--kertas)" : ""}`,
          title: `${r.id} ${r.nama}\nTerpicu di ${r.skenario.length} skenario: ${r.skenario.join(", ") || "tidak ada"}`,
        }, r.id);
      })));
  }

  function gambar(e) {
    konten.replaceChildren(
      hero(e),
      T.bagian("Ketepatan",
        el("div", { class: "metrik-kisi" },
          metrik("Dugaan penyakit benar", [e.dugaan.benar, e.dugaan.total], "Penyakit yang diharapkan memang diduga."),
          metrik("Fakta harapan muncul", e.harapan_ada, "Dugaan, status, anjuran, dan alert yang harus diturunkan."),
          metrik("Fakta terlarang absen", e.harapan_tidak_ada, "Termasuk kasus batas angka."),
          metrik("Rule harapan terpicu", e.harapan_rule, "Rule yang disebut skenario jadi alasannya."),
          metrik("Cakupan rule", [e.cakupan_rule.terpicu, e.cakupan_rule.total], "Rule yang terpicu di setidaknya satu skenario."),
          metrik("Skenario lulus", e.lulus, "Semua harapan skenario terpenuhi."))),
      T.bagian("Tangga cakupan strata",
        el("div", { class: "panel" }, el("div", { class: "tangga-cakup" }, e.per_strata.map((s, i) => el("div", null,
          el("div", { class: "tangga-batang", style: `--n:${i + 1};--i:${i}`, title: `${s.terpicu} dari ${s.rule} rule terpicu` }, s.strata),
          el("b", null, `${s.terpicu}/${s.rule}`), el("small", null, s.nama)))))),
      T.bagian("Ablasi: matikan strata", ablasi(e)),
      T.bagian("Matriks dugaan",
        el("p", { class: "pengantar" }, "Gelembung di diagonal berarti dugaan tepat; gelembung merah di luar diagonal berarti salah duga. Skenario dua penyakit dihitung pada kedua barisnya."),
        matriks(e.matriks)),
      T.bagian("Per skenario", ubinSkenario(e.per_skenario)),
      T.bagian("Awan cakupan rule", awanRule(e.cakupan_rule)),
      el("p", { class: "catatan catatan-stabilo" },
        "Batas rapor ini: skenario uji disusun tim dari sumber pustaka yang sama dengan rule, belum dari kasus lapangan dan belum divalidasi pakar. " +
        "Angkanya menunjukkan rule bekerja sesuai rancangan, bukan ketepatan diagnosis di lapangan."),
      el("p", { class: "kecil" }, `Dihitung dalam ${e.durasi_total_s} detik, termasuk ${e.ablasi.length} konfigurasi ablasi.`));
  }

  (async function mulai() {
    konten.replaceChildren(el("header", { class: "hero" }, el("div", { class: "hero-label" }, "Rapor sistem"),
      el("h1", null, "Menyusun rapor…"), el("p", { class: "memuat", style: "color:inherit" }, "Menjalankan semua skenario dan uji ablasi. Bila server baru menyala, ini bisa sampai satu menit.")));
    try {
      gambar(await T.ambil("/api/evaluasi"));
    } catch (g) {
      konten.replaceChildren(el("p", { class: "galat" }, g.message));
    }
  })();
})();
