/* Bengkel kueri: penyunting bernomor baris, palet kueri (Ctrl+K), pita contoh cepat, saklar kasus,
   dan hasil sebagai tabel atau JSON. */
(function () {
  "use strict";
  const T = window.Telusur;
  const { el, sepi, ikon } = T;
  const konten = document.getElementById("konten");

  const editor = el("textarea", { class: "editor", spellcheck: "false", "aria-label": "Kueri SPARQL", wrap: "off" });
  const nomor = el("div", { class: "penyunting-nomor", "aria-hidden": "true" });
  const hasil = el("div", { class: "tumpuk", "aria-live": "polite" });
  const sertakan = el("input", { type: "checkbox" });
  const pilihKasus = el("select", { class: "pilih-kecil", "aria-label": "Skenario yang disertakan" });
  const tombol = el("button", { class: "tombol tombol-utama", type: "button" }, ikon("putar"), "Jalankan", el("span", { class: "kbd" }, "Ctrl ↵"));
  const pita = el("div", { class: "pita-contoh", role: "group", "aria-label": "Contoh cepat" });
  let contoh = [];
  let tampilan = "tabel";
  let terakhir = null;

  const kodeSingkat = (c) => (c.nama.match(/^cq(\d+)/) ? `CQ${c.nama.match(/^cq(\d+)/)[1]}` : `X${c.nama.match(/^x(\d+)/)[1]}`);

  function perbaruiNomor() {
    const n = editor.value.split("\n").length;
    nomor.textContent = Array.from({ length: n }, (_, i) => i + 1).join("\n");
    nomor.scrollTop = editor.scrollTop;
  }

  function gambarHasil() {
    const r = terakhir;
    if (!r) return;
    if (r.jenis === "ASK") {
      hasil.replaceChildren(el("div", { class: "panel hasil-ask" },
        el("span", { class: `stempel ${r.boolean ? "" : "stempel-merah"}` }, r.boolean ? "Ya" : "Tidak"),
        el("span", null, r.boolean ? "Pernyataan ini benar di graf." : "Pernyataan ini tidak berlaku di graf.")),
      el("p", { class: "kecil" }, `${r.durasi_ms} md`));
      return;
    }
    const ganti = (v) => { tampilan = v; gambarHasil(); };
    hasil.replaceChildren(
      el("div", { class: "hasil-kepala" },
        el("p", { class: "kecil" }, `${r.baris.length}${r.dipotong ? "+" : ""} baris dalam ${r.durasi_ms} md, atas ${new Intl.NumberFormat("id-ID").format(r.jumlah_triple)} triple` +
          (sertakan.checked ? `, termasuk skenario ${pilihKasus.value}` : "")),
        el("div", { class: "saring-chip" },
          el("button", { class: "chip-pilih", type: "button", "aria-pressed": String(tampilan === "tabel"), onclick: () => ganti("tabel") }, "Tabel"),
          el("button", { class: "chip-pilih", type: "button", "aria-pressed": String(tampilan === "json"), onclick: () => ganti("json") }, "JSON"))),
      !r.baris.length ? sepi("Kueri tidak mengembalikan baris.")
        : tampilan === "tabel" ? T.tabel(r.kolom.map((k) => ({ judul: k, isi: (b) => b[k] })), r.baris, { nama: "Hasil kueri" })
          : el("pre", { class: "kode", tabindex: "0" }, JSON.stringify(r.baris, null, 2)));
  }

  async function jalankan() {
    tombol.disabled = true;
    hasil.replaceChildren(el("p", { class: "memuat" }, "Menjalankan kueri…"));
    try {
      terakhir = await T.ambil("/api/sparql", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sparql: editor.value, skenario: sertakan.checked ? pilihKasus.value : null }),
      });
      gambarHasil();
    } catch (g) {
      hasil.replaceChildren(el("p", { class: "catatan catatan-merah" }, g.message));
    } finally {
      tombol.disabled = false;
    }
  }

  function pakai(i) {
    editor.value = contoh[i].sparql;
    perbaruiNomor();
    [...pita.children].forEach((t, j) => t.setAttribute("aria-pressed", String(j === i)));
    const t = pita.children[i];
    if (t) t.scrollIntoView({ block: "nearest", inline: "center", behavior: "smooth" });
    if (contoh[i].nama === "x07_dugaan_kasus") { sertakan.checked = true; pilihKasus.disabled = false; }
    jalankan();
  }

  function palet() {
    const cari = el("input", { type: "search", placeholder: "Cari contoh kueri…", "aria-label": "Cari contoh kueri", autofocus: true });
    const daftar = el("div", { class: "palet-daftar" });
    const gambar = () => {
      const q = cari.value.toLowerCase();
      daftar.replaceChildren(...contoh.map((c, i) => [c, i]).filter(([c]) => !q || `${kodeSingkat(c)} ${c.judul}`.toLowerCase().includes(q))
        .map(([c, i]) => el("button", { type: "button", onclick: () => { d.close(); pakai(i); } }, el("b", null, kodeSingkat(c)), el("span", null, c.judul.replace(/^CQ\d+:\s*/, "")))));
    };
    cari.addEventListener("input", gambar);
    cari.addEventListener("keydown", (e) => { if (e.key === "Enter") { const b = daftar.querySelector("button"); if (b) b.click(); } });
    gambar();
    const d = T.sembulan("Pustaka kueri", el("div", null, el("label", { class: "kotak-cari palet-cari" }, ikon("cari"), cari), daftar), { label: `${contoh.length} contoh` });
    requestAnimationFrame(() => cari.focus());
  }

  editor.addEventListener("input", perbaruiNomor);
  editor.addEventListener("scroll", () => { nomor.scrollTop = editor.scrollTop; });
  editor.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); jalankan(); }
    if (e.key === "Tab" && !e.shiftKey) { e.preventDefault(); editor.setRangeText("  ", editor.selectionStart, editor.selectionEnd, "end"); perbaruiNomor(); }
  });
  document.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); palet(); } });
  tombol.addEventListener("click", jalankan);
  sertakan.addEventListener("change", () => { pilihKasus.disabled = !sertakan.checked; });

  (async function mulai() {
    let kasus;
    try {
      [contoh, kasus] = await Promise.all([T.ambil("/api/sparql/contoh"), T.ambil("/api/kasus")]);
    } catch (g) {
      konten.replaceChildren(el("p", { class: "galat" }, g.message));
      return;
    }
    const awal = new URLSearchParams(location.search).get("skenario");
    pilihKasus.replaceChildren(...kasus.map((k) => el("option", { value: k.id, selected: k.id === awal ? true : null }, `${k.id}, ${k.deskripsi}`)));
    sertakan.checked = Boolean(awal);
    pilihKasus.disabled = !sertakan.checked;
    pita.replaceChildren(...contoh.map((c, i) => el("button", { type: "button", "aria-pressed": "false", title: c.judul, onclick: () => pakai(i) }, kodeSingkat(c))));

    konten.replaceChildren(
      el("header", { class: "hero" },
        el("div", { class: "hero-label" }, "Bengkel kueri"),
        el("h1", null, "Tanyai graf ", el("em", null, "secara langsung"), "."),
        el("p", { class: "hero-lead" }, "Ontologi, basis pengetahuan, rule beserta sumbernya, dan hasil inferensi OWL 2 RL adalah satu graf RDF. Tulis SELECT atau ASK, atau ambil dari pustaka kueri."),
        el("div", { class: "hero-alat" },
          el("button", { class: "tombol tombol-terang tombol-kecil", type: "button", onclick: palet }, ikon("cari"), "Pustaka kueri", el("span", { class: "kbd" }, "Ctrl K")))),
      el("div", { class: "bengkel" },
        pita,
        el("div", { class: "bilah-alat" },
          el("div", null,
            el("label", { class: "saklar" }, sertakan, el("span", { class: "saklar-rel" }), "Muat ABox dan inferensi skenario"),
            pilihKasus),
          tombol),
        el("div", { class: "penyunting" }, nomor, editor),
        el("p", { class: "kecil" }, "Hanya SELECT dan ASK. Prefix padi:, rdfs:, owl:, dan dcterms: ditambahkan otomatis bila kueri tidak menuliskan prefix padi:."),
        hasil));
    const i = contoh.findIndex((c) => c.nama === (awal ? "x07_dugaan_kasus" : "x01_inventaris"));
    pakai(i < 0 ? 0 : i);
  })();
})();
