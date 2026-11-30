"""API untuk alur konsultasi, sekaligus penyaji antarmuka web di app/web/.

    python app/server.py            # http://127.0.0.1:8000, dokumentasi di /docs
    ngrok http 8000                 # opsional: buka dari perangkat lain lewat tautan sementara

    GET  /                               antarmuka web
    GET  /api/status                     keadaan sistem: basis data, parser, model
    POST /api/sesi                       buat sesi baru
    GET  /api/sesi/{id}                  seluruh sesi: semua giliran dan memori
    POST /api/sesi/{id}/pesan            kirim teks dan/atau gambar; jalankan satu giliran
    GET  /api/sesi/{id}/gambar/{nama}    gambar yang diunggah pada sesi itu

Jawaban POST /pesan adalah satu giliran lengkap dengan delapan langkahnya
(masukan, parser, agen_db, kueri, inferensi, keputusan, jawaban, memori),
masing-masing dengan data buktinya.

Server hanya mendengarkan di 127.0.0.1; ngrok menyambung ke alamat itu dari komputer
yang sama. Port bisa diganti lewat variabel PORT. Sesi disimpan di memori proses dan
dicadangkan ke data/sesi/<id>/sesi.json.
"""

import os
import sys
import threading
from contextlib import asynccontextmanager
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
if str(AKAR) not in sys.path:
    sys.path.insert(0, str(AKAR))

from fastapi import FastAPI, File, Form, HTTPException, UploadFile  # noqa: E402
from fastapi.responses import FileResponse, Response  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from app import alur, telusur  # noqa: E402
from app.agen_db import MODEL, BasisData  # noqa: E402
from engine import graphdb, reasoner  # noqa: E402

FOLDER_WEB = Path(__file__).resolve().parent / "web"
BATAS_TEKS = 4000
BATAS_GAMBAR = 4
BATAS_UKURAN = 5 * 1024 * 1024
EKSTENSI = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "image/gif": ".gif"}

app = FastAPI(title="Sistem pakar penyakit daun padi", version="0.1")


class CatatanKlien(BaseModel):
    peristiwa: str = Field(max_length=40)
    rincian: str = Field(default="", max_length=400)
    agen: str = Field(default="", max_length=200)


_sesi = {}
_kunci_sesi = {}
_kunci_giliran = {}  # id sesi -> kunci giliran terakhir, supaya kiriman ulang tidak menjalankan giliran dua kali
_kunci_umum = threading.Lock()
_db = None


def basis_data():
    global _db
    with _kunci_umum:
        if _db is None:
            _db = BasisData()
        return _db


def _panaskan():
    """Muat basis pengetahuan dan rules di latar belakang, supaya giliran pertama tidak menunggu."""
    try:
        basis_data()
        reasoner._kb_tertutup()
        reasoner.muat_rules()
        telusur.basis_pengetahuan()
        telusur.evaluasi()  # sekitar setengah menit; halaman evaluasi lalu terbuka seketika
    except Exception:  # pemanasan gagal bukan alasan server tidak hidup
        pass


@asynccontextmanager
async def _siklus(_app):
    threading.Thread(target=_panaskan, daemon=True).start()
    yield


app.router.lifespan_context = _siklus


@app.middleware("http")
async def _tanpa_cache_web(request, call_next):
    # Berkas antarmuka selalu divalidasi ulang (304 bila tidak berubah), supaya CSS dan JS baru langsung terpakai.
    jawab = await call_next(request)
    if request.url.path.startswith("/web/"):
        jawab.headers["Cache-Control"] = "no-cache"
    return jawab


def _ambil(id_sesi):
    sesi = _sesi.get(id_sesi)
    if sesi is None:
        raise HTTPException(status_code=404, detail=f"Sesi {id_sesi} tidak ditemukan.")
    return sesi


@app.get("/api/status")
def status():
    db = basis_data()
    skema = db.skema()
    try:
        graphdb_hidup = graphdb.hidup()
    except graphdb.GalatGraphDB:
        graphdb_hidup = False
    llm = alur.llm_tersedia()
    return {
        "basis_data": {
            "sumber": db.sumber,
            "graphdb_hidup": graphdb_hidup,
            "graphdb_url": graphdb.URL,
            "repositori": graphdb.REPO,
            "kelas": len(skema["kelas"]),
            "properti": len(skema["properti"]),
            "individu": skema["jumlah_individu"],
        },
        "parser": {
            "mode": "LLM" if llm else "kata kunci",
            "model": (alur.model_llm() or MODEL) if llm else None,
            "penyedia": alur.penyedia_llm() if llm else None,
            "llm_tersedia": llm,
        },
        "rules": len(reasoner.metadata_rules()),
        "sesi_aktif": len(_sesi),
    }


@app.post("/api/catatan-klien", status_code=204)
def catatan_klien(catatan: CatatanKlien):
    """Galat di sisi peramban, ditulis ke log server supaya bisa didiagnosis tanpa memegang perangkatnya."""
    def rapi(teks):
        return " ".join(teks.split())
    print(f"KLIEN {rapi(catatan.peristiwa)} | {rapi(catatan.rincian)} | {rapi(catatan.agen)}", flush=True)
    return Response(status_code=204)


@app.post("/api/sesi")
def buat_sesi():
    sesi = alur.Sesi(db=basis_data())
    _sesi[sesi.id] = sesi
    _kunci_sesi[sesi.id] = threading.Lock()
    return sesi.ke_dict()


@app.get("/api/sesi/{id_sesi}")
def lihat_sesi(id_sesi: str):
    return _ambil(id_sesi).ke_dict()


@app.post("/api/sesi/{id_sesi}/pesan")
def kirim_pesan(id_sesi: str, teks: str = Form(""), kunci: str = Form(""),
                gambar: list[UploadFile] = File(default=[])):
    sesi = _ambil(id_sesi)
    if not teks.strip() and not gambar:
        raise HTTPException(status_code=400, detail="Kirim teks, gambar, atau keduanya.")
    if len(teks) > BATAS_TEKS:
        raise HTTPException(status_code=400, detail=f"Teks paling panjang {BATAS_TEKS} karakter.")
    if len(gambar) > BATAS_GAMBAR:
        raise HTTPException(status_code=400, detail=f"Paling banyak {BATAS_GAMBAR} gambar per giliran.")

    kunci = kunci.strip()[:64]
    with _kunci_sesi[id_sesi]:
        # Klien mengirim ulang bila sambungannya putus. Kunci yang sama berarti giliran yang sama:
        # hasil yang sudah ada dikembalikan, giliran tidak dijalankan lagi.
        if kunci and sesi.giliran and _kunci_giliran.get(id_sesi) == kunci:
            return sesi.giliran[-1]
        nomor = len(sesi.giliran) + 1
        folder = alur.FOLDER_SESI / sesi.id / "gambar"
        daftar = []
        for urutan, berkas in enumerate(gambar, 1):
            if berkas.content_type not in EKSTENSI:
                raise HTTPException(status_code=400, detail=f"Tipe gambar tidak didukung: {berkas.content_type}.")
            data = berkas.file.read()
            if len(data) > BATAS_UKURAN:
                raise HTTPException(status_code=400, detail="Ukuran tiap gambar paling besar 5 MB.")
            # Nama berkas dibuat server; nama dari pengguna hanya dicatat sebagai keterangan.
            nama = f"g{nomor}-{urutan}{EKSTENSI[berkas.content_type]}"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / nama).write_bytes(data)
            daftar.append({
                "nama": nama, "nama_asli": berkas.filename, "tipe": berkas.content_type, "data": data,
                "url": f"/api/sesi/{sesi.id}/gambar/{nama}",
            })
        giliran = sesi.proses(teks, daftar)
        if kunci:
            _kunci_giliran[id_sesi] = kunci
        return giliran


@app.get("/api/sesi/{id_sesi}/gambar/{nama}")
def lihat_gambar(id_sesi: str, nama: str):
    _ambil(id_sesi)
    folder = (alur.FOLDER_SESI / id_sesi / "gambar").resolve()
    jalur = (folder / nama).resolve()
    if jalur.parent != folder or not jalur.is_file():
        raise HTTPException(status_code=404, detail="Gambar tidak ditemukan.")
    return FileResponse(jalur)


class Kueri(BaseModel):
    sparql: str = Field(max_length=20000)
    skenario: str | None = Field(default=None, max_length=10)


@app.get("/api/kb")
def kb():
    """Basis pengetahuan: rule beserta syarat dan sumbernya, penyakit beserta relasinya, daftar sumber."""
    return telusur.basis_pengetahuan()


@app.get("/api/kasus")
def daftar_kasus():
    return [{"id": s["id"], "deskripsi": s["deskripsi"], "penyakit_harapan": s["penyakit_harapan"],
             "tanpa_dugaan": s["tanpa_dugaan"]}
            for s in telusur.daftar_skenario()]


@app.get("/api/kasus/{id_skenario}")
def analisis_kasus(id_skenario: str):
    hasil = telusur.analisis_skenario(id_skenario)
    if hasil is None:
        raise HTTPException(status_code=404, detail=f"Skenario {id_skenario} tidak ada.")
    return hasil


@app.get("/api/evaluasi")
def evaluasi():
    return telusur.evaluasi()


@app.get("/api/sparql/contoh")
def contoh_sparql():
    return telusur.contoh_kueri()


@app.post("/api/sparql")
def sparql(kueri: Kueri):
    try:
        return telusur.jalankan_sparql(kueri.sparql, kueri.skenario or None)
    except telusur.GalatKueri as galat:
        raise HTTPException(status_code=400, detail=str(galat)) from galat


HALAMAN = {"kb": "kb.html", "kasus": "kasus.html", "sparql": "sparql.html", "evaluasi": "evaluasi.html"}


@app.get("/", include_in_schema=False)
def beranda():
    # no-cache: perubahan berkas antarmuka langsung terlihat tanpa memuat ulang paksa.
    return FileResponse(FOLDER_WEB / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/{halaman}", include_in_schema=False)
def halaman_lain(halaman: str):
    if halaman not in HALAMAN:
        raise HTTPException(status_code=404, detail="Halaman tidak ada.")
    return FileResponse(FOLDER_WEB / HALAMAN[halaman], headers={"Cache-Control": "no-cache"})


app.mount("/web", StaticFiles(directory=FOLDER_WEB), name="web")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", "8000")))
