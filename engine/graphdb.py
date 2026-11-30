"""Hubungkan proyek ke GraphDB: nyalakan, buat repositori, muat TTL, periksa akses.

    python engine/graphdb.py siapkan    # nyalakan kontainer, buat repositori "padi", muat data, uji kueri
    python engine/graphdb.py status     # server hidup? repositori ada? berapa isinya?
    python engine/graphdb.py kueri queries/cq01_penyakit_per_golongan.rq
    python engine/graphdb.py matikan    # hentikan kontainer (data tetap ada)

GraphDB berjalan sebagai kontainer Docker yang didefinisikan di docker-compose.yml.
Datanya tinggal di graphdb/home/ di dalam folder proyek. Satu-satunya syarat di
luar proyek adalah Docker Desktop sedang berjalan.

Alamat dan nama repositori bisa diganti lewat variabel lingkungan:
    PADI_GRAPHDB_URL   (bawaan http://127.0.0.1:7200)
    PADI_GRAPHDB_REPO  (bawaan padi)

Repositori dibuat dengan ruleset owl2-rl-optimized, sehingga subkelas,
properti kebalikan, dan property chain diturunkan GraphDB sendiri saat data
dimuat. TBox dan basis pengetahuan dimuat ke dua named graph terpisah, jadi
`siapkan` aman diulang: isi lama graph itu diganti, bukan ditumpuk.
"""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
# 127.0.0.1, bukan localhost: di Windows localhost mencoba IPv6 dulu, padahal port hanya
# dibuka di IPv4, sehingga tiap permintaan tertunda.
URL = os.environ.get("PADI_GRAPHDB_URL", "http://127.0.0.1:7200").rstrip("/")
REPO = os.environ.get("PADI_GRAPHDB_REPO", "padi")

GRAF = {
    "http://example.org/padi/graf/tbox": AKAR / "ontology" / "padi.ttl",
    "http://example.org/padi/graf/kb": AKAR / "data" / "kb.ttl",
    "http://example.org/padi/graf/rules": AKAR / "data" / "rules.ttl",
}

# Mengikuti templat bawaan GraphDB 11.5 (app/configs/templates/graphdb.ttl).
KONFIG_REPO = f"""
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#>.
@prefix rep: <http://www.openrdf.org/config/repository#>.
@prefix sr: <http://www.openrdf.org/config/repository/sail#>.
@prefix sail: <http://www.openrdf.org/config/sail#>.
@prefix graphdb: <http://www.ontotext.com/config/graphdb#>.

[] a rep:Repository ;
    rep:repositoryID "{REPO}" ;
    rdfs:label "Sistem pakar penyakit daun padi" ;
    rep:repositoryImpl [
        rep:repositoryType "graphdb:SailRepository" ;
        sr:sailImpl [
            sail:sailType "graphdb:Sail" ;
            graphdb:read-only "false" ;
            graphdb:ruleset "owl2-rl-optimized" ;
            graphdb:disable-sameAs "true" ;
            graphdb:check-for-inconsistencies "false" ;
            graphdb:entity-id-size "32" ;
            graphdb:enable-context-index "true" ;
            graphdb:enablePredicateList "true" ;
            graphdb:enable-fts-index "false" ;
            graphdb:query-timeout "0" ;
            graphdb:throw-QueryEvaluationException-on-timeout "false" ;
            graphdb:query-limit-results "0" ;
            graphdb:base-URL "http://example.org/padi#" ;
            graphdb:repository-type "file-repository" ;
            graphdb:storage-folder "storage" ;
            graphdb:entity-index-size "10000000" ;
            graphdb:in-memory-literal-properties "true" ;
            graphdb:enable-literal-index "true" ;
        ]
    ].
"""


class GalatGraphDB(RuntimeError):
    pass


def _minta(metode, jalur, data=None, kepala=None, batas_waktu=60):
    permintaan = urllib.request.Request(URL + jalur, data=data, method=metode, headers=kepala or {})
    try:
        with urllib.request.urlopen(permintaan, timeout=batas_waktu) as jawaban:
            return jawaban.status, jawaban.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as galat:
        return galat.code, galat.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, OSError) as galat:
        raise GalatGraphDB(
            f"GraphDB tidak bisa dihubungi di {URL} ({galat}).\n"
            "Jalankan: python engine/graphdb.py siapkan"
        ) from galat


def hidup():
    try:
        return _minta("GET", "/rest/repositories", kepala={"Accept": "application/json"}, batas_waktu=5)[0] == 200
    except GalatGraphDB:
        return False


def _compose(*argumen):
    try:
        hasil = subprocess.run(
            ["docker", "compose", "-f", str(AKAR / "docker-compose.yml"), *argumen],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
    except FileNotFoundError as galat:
        raise GalatGraphDB("Perintah docker tidak ditemukan. Pasang dan jalankan Docker Desktop.") from galat
    if hasil.returncode != 0:
        raise GalatGraphDB(
            "docker compose gagal. Pastikan Docker Desktop sedang berjalan.\n" + hasil.stderr.strip()[-600:]
        )
    return hasil.stdout


def nyalakan(tunggu_detik=180):
    """Nyalakan kontainer GraphDB bila belum hidup, lalu tunggu sampai siap."""
    if hidup():
        return False
    _compose("up", "-d")
    batas = time.time() + tunggu_detik
    while time.time() < batas:
        if hidup():
            return True
        time.sleep(2)
    raise GalatGraphDB(
        f"Kontainer sudah dinyalakan tetapi GraphDB belum menjawab setelah {tunggu_detik} detik.\n"
        "Lihat lognya: docker compose logs graphdb"
    )


def daftar_repositori():
    kode, isi = _minta("GET", "/rest/repositories", kepala={"Accept": "application/json"})
    if kode != 200:
        raise GalatGraphDB(f"Gagal membaca daftar repositori (HTTP {kode}): {isi[:300]}")
    return [r["id"] for r in json.loads(isi)]


def info_lisensi():
    kode, isi = _minta("GET", "/rest/graphdb-settings/license", kepala={"Accept": "application/json"})
    return kode, isi


def buat_repositori():
    batas = uuid.uuid4().hex
    badan = (
        f"--{batas}\r\n"
        'Content-Disposition: form-data; name="config"; filename="config.ttl"\r\n'
        "Content-Type: text/turtle\r\n\r\n"
        f"{KONFIG_REPO}\r\n"
        f"--{batas}--\r\n"
    ).encode("utf-8")
    kode, isi = _minta(
        "POST", "/rest/repositories", data=badan,
        kepala={"Content-Type": f"multipart/form-data; boundary={batas}"},
    )
    if kode not in (200, 201):
        raise GalatGraphDB(f"Repositori '{REPO}' gagal dibuat (HTTP {kode}): {isi[:500]}")


def muat_graf(iri_graf, berkas):
    """Ganti isi satu named graph dengan isi berkas Turtle (SPARQL Graph Store Protocol)."""
    jalur = f"/repositories/{REPO}/rdf-graphs/service?graph={urllib.parse.quote(iri_graf, safe='')}"
    kode, isi = _minta(
        "PUT", jalur, data=berkas.read_bytes(), kepala={"Content-Type": "text/turtle;charset=UTF-8"},
        batas_waktu=300,
    )
    if kode not in (200, 201, 204):
        raise GalatGraphDB(f"Gagal memuat {berkas.name} (HTTP {kode}): {isi[:500]}")


def aktifkan_autocomplete():
    """Nyalakan indeks autocomplete repositori, supaya editor SPARQL dan pencarian Workbench
    menyarankan nama istilah. Dilakukan dari sini karena tautan publik GraphDB hanya-baca."""
    kepala = {"X-GraphDB-Repository": REPO}
    kode, isi = _minta("POST", "/rest/autocomplete/enabled?enabled=true", data=b"", kepala=kepala)
    if kode != 200:
        raise GalatGraphDB(f"Autocomplete gagal dinyalakan (HTTP {kode}): {isi[:300]}")
    return _minta("GET", "/rest/autocomplete/status", kepala=kepala)[1].strip().strip('"')


def kueri(sparql, turunan=True):
    """Jalankan SELECT atau ASK. Kembalikan JSON hasil SPARQL.

    turunan=False membatasi ke fakta eksplisit, tanpa hasil inferensi GraphDB.
    """
    parameter = {"query": sparql, "infer": "true" if turunan else "false"}
    kode, isi = _minta(
        "POST", f"/repositories/{REPO}",
        data=urllib.parse.urlencode(parameter).encode("utf-8"),
        kepala={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/sparql-results+json"},
    )
    if kode != 200:
        raise GalatGraphDB(f"Kueri gagal (HTTP {kode}): {isi[:500]}")
    return json.loads(isi)


def graf_eksplisit():
    """Semua fakta eksplisit di repositori sebagai rdflib.Graph (tanpa hasil inferensi).

    Dipakai pemeriksa ABox bila kosakatanya ingin dibaca dari GraphDB, bukan dari berkas.
    """
    from rdflib import Graph

    kode, isi = _minta(
        "GET", f"/repositories/{REPO}/statements?infer=false", kepala={"Accept": "text/turtle"}, batas_waktu=120
    )
    if kode != 200:
        raise GalatGraphDB(f"Gagal membaca isi repositori '{REPO}' (HTTP {kode}): {isi[:300]}")
    graf = Graph()
    graf.parse(data=isi, format="turtle")
    return graf


def tanya(sparql_ask):
    return bool(kueri(sparql_ask).get("boolean"))


def baris(hasil):
    """Ubah JSON hasil SELECT menjadi daftar dict sederhana."""
    return [{k: v["value"] for k, v in b.items()} for b in hasil["results"]["bindings"]]


P = "PREFIX padi: <http://example.org/padi#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> "

# Pemeriksaan akses: dua fakta eksplisit dan tiga yang hanya ada kalau inferensi jalan.
UJI = [
    ("TBox termuat: padi:Pengamatan adalah kelas", "ASK { padi:Pengamatan a <http://www.w3.org/2002/07/owl#Class> }"),
    ("Basis pengetahuan termuat: hawar daun bakteri disebabkan Xoo",
     "ASK { padi:HawarDaunBakteri padi:disebabkanOleh padi:XanthomonasOryzaePvOryzae }"),
    ("Inferensi subkelas: hawar daun bakteri adalah Penyakit", "ASK { padi:HawarDaunBakteri a padi:Penyakit }"),
    ("Inferensi properti kebalikan: Xoo menyebabkan hawar daun bakteri",
     "ASK { padi:XanthomonasOryzaePvOryzae padi:menyebabkan padi:HawarDaunBakteri }"),
    ("Inferensi kebalikan gejala: kresek adalah gejala dari hawar daun bakteri",
     "ASK { padi:Kresek padi:gejalaDari padi:HawarDaunBakteri }"),
]


def perintah_status():
    print(f"Server     : {URL}")
    repositori = daftar_repositori()
    print("Terhubung  : ya")
    kode, isi = info_lisensi()
    try:
        lisensi = json.loads(isi)
        print(f"Edisi      : {lisensi.get('productType', '?')} {lisensi.get('version', '')}, "
              f"lisensi {'sah' if lisensi.get('valid') else 'TIDAK sah'}")
    except ValueError:
        print(f"Lisensi    : HTTP {kode} {isi[:200].strip() or '(kosong)'}")
    print(f"Repositori : {', '.join(repositori) or '(belum ada)'}")
    if REPO in repositori:
        jumlah = baris(kueri("SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }", turunan=False))[0]["n"]
        print(f"Isi '{REPO}': {jumlah} triple eksplisit")
    return 0


def perintah_siapkan():
    for berkas in GRAF.values():
        if not berkas.exists():
            raise GalatGraphDB(f"{berkas} belum ada. Jalankan dulu: python data/bangun_kb.py dan python data/bangun_rules.py")
    if nyalakan():
        print("Kontainer GraphDB dinyalakan.")
    if REPO in daftar_repositori():
        print(f"Repositori '{REPO}' sudah ada; isinya diperbarui.")
    else:
        buat_repositori()
        print(f"Repositori '{REPO}' dibuat (ruleset owl2-rl-optimized).")
    for iri, berkas in GRAF.items():
        muat_graf(iri, berkas)
        print(f"Dimuat     : {berkas.relative_to(AKAR).as_posix()} -> <{iri}>")

    eksplisit = baris(kueri("SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }", turunan=False))[0]["n"]
    semua = baris(kueri("SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }"))[0]["n"]
    print(f"Isi        : {eksplisit} triple eksplisit, {semua} termasuk hasil inferensi")
    print(f"Autocomplete: aktif, indeks {aktifkan_autocomplete().lower()}")

    gagal = 0
    for nama, ask in UJI:
        lolos = tanya(P + ask)
        gagal += not lolos
        print(f"  [{'ok' if lolos else 'GAGAL'}] {nama}")
    print(f"\nEndpoint SPARQL: {URL}/repositories/{REPO}")
    print(f"Workbench      : {URL}/sparql")
    return 1 if gagal else 0


def perintah_kueri(berkas):
    hasil = kueri(Path(berkas).read_text(encoding="utf-8"))
    if "boolean" in hasil:
        print(hasil["boolean"])
        return 0
    kolom = hasil["head"]["vars"]
    print("\t".join(kolom))
    for b in baris(hasil):
        print("\t".join(b.get(k, "") for k in kolom))
    return 0


def main(argumen):
    try:
        if argumen == ["status"]:
            return perintah_status()
        if argumen == ["siapkan"]:
            return perintah_siapkan()
        if argumen == ["matikan"]:
            _compose("stop")
            print("Kontainer GraphDB dihentikan. Datanya tetap ada di graphdb/home/.")
            return 0
        if len(argumen) == 2 and argumen[0] == "kueri":
            return perintah_kueri(argumen[1])
    except GalatGraphDB as galat:
        print(galat)
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
