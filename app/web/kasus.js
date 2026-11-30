/* Meja periksa kasus: pilih skenario uji dari korsel, lalu baca lembar kasus dan putar ulang penalarannya. */
(function () {
  "use strict";
  const T = window.Telusur;
  const { el, rule, besar, ikon } = T;
  const konten = document.getElementById("konten");

  let skenario = [];
  let saring = "";
  let aktif = null;
  const hasil = el("div", { class: "tumpuk", style: "gap:2.25rem" });
  const jalur = el("div", { class: "korsel-jalur", role: "list" });
  const chip = el("div", { class: "saring-chip", role: "group", "aria-label": "Saring menurut penyakit yang diharapkan" });

  const penyakitDari = (s) => (s.penyakit_harapan.length ? s.penyakit_harapan : [s.tanpa_dugaan ? "tanpa dugaan" : "dugaan tidak dinilai"]);

  function gambarChip() {
    const daftar = [...new Set(skenario.flatMap(penyakitDari))].sort();
    chip.replaceChildren(...["", ...daftar].map((p) => el("button", {
      class: "chip-pilih", type: "button", "aria-pressed": String(saring === p),
      onclick: () => { saring = p; gambarChip(); gambarKorsel(); },
    }, p ? besar(p) : `Semua (${skenario.length})`)));
  }

  function gambarKorsel() {
    const daftar = skenario.filter((s) => !saring || penyakitDari(s).includes(saring));
    jalur.replaceChildren(...daftar.map((s) => el("button", {
      class: "kartu-skenario", type: "button", role: "listitem", "aria-pressed": String(s.id === aktif), "data-id": s.id,
      onclick: () => buka(s.id),
    }, el("b", null, s.id), el("span", null, s.deskripsi), el("small", null, penyakitDari(s).map(besar).join(" + ")))));
    const pilih = jalur.querySelector('[aria-pressed="true"]');
    if (pilih) requestAnimationFrame(() => jalur.scrollTo({ left: pilih.offsetLeft - jalur.offsetLeft - 8, behavior: "smooth" }));
  }

  function hero() {
    const geser = (arah) => jalur.scrollBy({ left: arah * jalur.clientWidth * 0.8, behavior: "smooth" });
    return el("header", { class: "hero" },
      el("div", { class: "hero-label" }, "Meja periksa"),
      el("h1", null, "Ambil satu kasus, ", el("em", null, "putar ulang"), " penalarannya."),
      el("p", { class: "hero-lead" }, "Tiga puluh tiga skenario uji disusun dari pustaka. Pilih satu, bandingkan dugaan sistem dengan yang diharapkan, lalu ikuti rule demi rule."),
      el("div", { class: "hero-alat" }, chip,
        el("button", { class: "tombol tombol-terang tombol-kecil", type: "button", onclick: () => buka(skenario[Math.floor(Math.random() * skenario.length)].id) }, ikon("dadu"), "Kasus acak")),
      el("div", { class: "korsel" },
        el("button", { class: "korsel-panah", type: "button", "aria-label": "Geser ke kiri", onclick: () => geser(-1) }, ikon("kiri")),
        jalur,
        el("button", { class: "korsel-panah", type: "button", "aria-label": "Geser ke kanan", onclick: () => geser(1) }, ikon("kanan"))));
  }

  function harapanUji(cek) {
    const butir = [
      ...cek.harapan_ada.map((h) => ({ ok: h.terpenuhi, teks: `harus ada ${h.teks}` })),
      ...cek.harapan_tidak_ada.map((h) => ({ ok: h.terpenuhi, teks: `tidak boleh ada ${h.teks}` })),
      ...cek.harapan_rule.map((h) => ({ ok: h.terpenuhi, teks: `rule ${h.id} terpicu` })),
    ];
    T.sembulan(`${butir.filter((b) => b.ok).length} dari ${butir.length} harapan terpenuhi`,
      el("ul", { class: "harapan-daftar" }, butir.map((b) => el("li", null,
        el("span", { class: `tanda ${b.ok ? "ok" : "gagal"}`, "aria-label": b.ok ? "terpenuhi" : "tidak terpenuhi" }, b.ok ? "✓" : "✗"), b.teks))),
      { label: "Harapan uji skenario" });
  }

  function anjuran(a) {
    const kartu = (a.kartu || []).filter((k) => k.kategori === "rekomendasi");
    if (!kartu.length) return null;
    return T.bagian("Anjuran pengendalian", el("ol", { class: "anjuran-langkah" }, kartu.map((k) => el("li", null,
      el("b", null, besar(k.label)), k.keterangan ? el("span", null, k.keterangan) : null,
      el("span", { class: "kecil" }, k.rules.map((r, i) => [i ? "; " : "", rule(r.id), ` ${r.sumber}`]))))));
  }

  function lembar(a) {
    const s = a.skenario;
    const dinilai = s.penyakit_harapan.length > 0 || s.tanpa_dugaan;
    const sesuai = s.penyakit_harapan.length
      ? s.penyakit_harapan.every((p) => a.dugaan_sistem.includes(p)) && a.dugaan_sistem.every((p) => s.penyakit_harapan.includes(p))
      : !a.dugaan_sistem.length;
    return el("div", { class: "lembar-kasus" },
      el("article", { class: "lembar-kertas" },
        el("div", { class: "lembar-stempel" },
          dinilai ? el("span", { class: `stempel ${sesuai ? "" : "stempel-merah"}` }, sesuai ? "Dugaan sesuai" : "Meleset") : null,
          el("span", { class: `stempel stempel-kecil ${a.cek.lulus ? "" : "stempel-merah"}` }, a.cek.lulus ? "lulus uji" : "gagal uji")),
        el("div", { class: "kode-kasus" }, `Skenario ${s.id}`),
        el("h2", null, s.deskripsi),
        el("p", { class: "putusan" }, s.penyakit_harapan.length ? ["Diharapkan ", el("b", null, s.penyakit_harapan.join(" dan ")), ", sistem menduga ",
          el("b", null, a.dugaan_sistem.join(" dan ") || "tidak ada"), "."]
          : [s.tanpa_dugaan ? "Skenario ini menuntut tidak ada dugaan. " : "Skenario ini tidak menilai dugaan penyakit; yang diuji anjuran, status, atau alertnya. ",
            "Sistem menduga ", el("b", null, a.dugaan_sistem.join(", ") || "tidak ada"), "."],
        el("span", { class: "kecil" }, ` Dihitung dalam ${a.cek.durasi_ms} md.`)),
        el("h3", null, "Yang dicatat di lapangan"),
        el("div", null, a.fakta.map((f) => el("span", { class: "tag-fakta" }, f.teks))),
        el("div", null, el("button", { class: "tombol tombol-garis tombol-kecil", type: "button", onclick: () => harapanUji(a.cek) }, "Lihat harapan uji"))),
      T.panelTingkat(a.tingkat, (a.ringkasan || {}).alert));
  }

  function gambar(a) {
    hasil.replaceChildren(
      lembar(a),
      T.bagian("Banding penyakit", T.diferensial(a.diferensial)),
      anjuran(a),
      T.bagian("Penjelasan", T.penjelasan(a, [
        ["ABox", () => el("div", { class: "tumpuk" },
          el("h3", { class: "sub-judul" }, "ABox kasus (masukan)"), T.kode(a.turtle),
          el("h3", { class: "sub-judul" }, "Fakta yang diturunkan rule"), T.kode(a.turtle_turunan))],
        ["SPARQL", () => el("div", { class: "tumpuk" },
          el("p", { class: "pengantar" }, "Hasil kasus ini bisa ditanyakan dari graf yang sama di bengkel kueri, dengan kasus ini ikut dimuat."),
          el("p", null, el("a", { class: "tombol tombol-utama", href: `/sparql?skenario=${encodeURIComponent(a.skenario.id)}` }, `Buka bengkel kueri dengan ${a.skenario.id}`)))],
      ])),
    );
  }

  async function buka(id) {
    aktif = id;
    history.replaceState(null, "", `/kasus?id=${encodeURIComponent(id)}`);
    const s = skenario.find((x) => x.id === id);
    if (saring && s && !penyakitDari(s).includes(saring)) { saring = ""; gambarChip(); }
    gambarKorsel();
    hasil.style.opacity = "0.45";
    try {
      gambar(await T.ambil(`/api/kasus/${encodeURIComponent(id)}`));
    } catch (g) {
      hasil.replaceChildren(el("p", { class: "galat" }, g.message));
    } finally {
      hasil.style.opacity = "";
    }
  }

  (async function mulai() {
    try {
      skenario = await T.ambil("/api/kasus");
    } catch (g) {
      konten.replaceChildren(el("p", { class: "galat" }, g.message));
      return;
    }
    gambarChip();
    konten.replaceChildren(hero(), hasil);
    const id = new URLSearchParams(location.search).get("id");
    buka(skenario.some((s) => s.id === id) ? id : (skenario.find((s) => s.id === "S14") || skenario[0]).id);
  })();
})();
